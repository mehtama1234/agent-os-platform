import asyncio
import os


class TinkerLearner:
    def __init__(self, model):
        import tinker

        self.sdk = tinker
        self.reference_baseline_id = model
        self.service = tinker.ServiceClient()
        self.client = self.service.create_lora_training_client(
            base_model=model, rank=16
        )
        self.step = 0

    async def sampler_scorer(self, **selection):
        client = await self.service.create_sampling_client(**selection)

        async def score(ids):
            return await client.compute_logprobs(self.sdk.ModelInput.from_ints(ids))

        return score

    async def candidate_scorer(self, checkpoint):
        return await self.sampler_scorer(model_path=checkpoint["path"])

    async def reference_scorers(self, checkpoint):
        baseline = await self.sampler_scorer(base_model=self.reference_baseline_id)
        return baseline, await self.candidate_scorer(checkpoint)

    async def text_encoder(self):
        tokenizer = await asyncio.to_thread(self.client.get_tokenizer)
        return lambda text: tokenizer.encode(text, add_special_tokens=False)

    async def forward_backward(self, samples, algorithm):
        loss = "cross_entropy" if algorithm == "sft_masked" else "importance_sampling"
        data = []
        for seq, advantage in samples:
            weights = [m * advantage for m in seq.action_loss_mask[1:]]
            tensors = {"target_tokens": seq.token_ids[1:]}
            if loss == "cross_entropy":
                tensors["weights"] = weights
            else:
                tensors.update(logprobs=seq.sampling_logprobs[1:], advantages=weights)
            data.append(
                self.sdk.Datum(
                    model_input=self.sdk.ModelInput.from_ints(seq.token_ids[:-1]),
                    loss_fn_inputs=tensors,
                )
            )
        future = await self.client.forward_backward_async(data, loss_fn=loss)
        await future.result_async()

    async def optim_step(self):
        result = await self.client.optim_step_async(
            self.sdk.AdamParams(learning_rate=1e-4)
        )
        await result.result_async()
        self.step += 1
        future = await self.client.save_weights_for_sampler_async(
            name=f"step-{self.step}"
        )
        return {"path": (await future.result_async()).path}


class IncompatibleTrainingTarget(ValueError):
    pass


async def open_checkpoint(job):
    """Open saved weights for inference without allocating a training client."""
    from packages.core.policy import MockPolicy
    from packages.core.schemas import CaptureLineage
    from packages.plane1_execution.tool_dispatch import digest
    from .async_grpo_trainer import OfflineLearner

    checkpoint = job["checkpoint"]
    source = next(s for s in job["source_manifest"] if s["used_for_update"])
    origin = CaptureLineage.model_validate(source["lineage"])
    if origin.training_target == MockPolicy.lineage.training_target:
        material = {k: v for k, v in checkpoint.items() if k != "checkpoint_id"}
        if (
            digest(material) != checkpoint["checkpoint_id"]
            or len(checkpoint["logits"]) != 256
        ):
            raise ValueError("Offline checkpoint identity mismatch")
        reader = OfflineLearner()
        return await reader.text_encoder(), await reader.candidate_scorer(checkpoint)
    if (
        os.getenv("AGENT_TRAINER") != "tinker"
        or origin.base_checkpoint != os.getenv("TINKER_BASE_CHECKPOINT")
        or origin.tokenizer_revision != os.getenv("TINKER_TOKENIZER_REVISION")
        or checkpoint.get("path") != checkpoint["checkpoint_id"]
    ):
        raise IncompatibleTrainingTarget(
            "Serving deployment differs from the saved checkpoint"
        )
    import tinker

    sampler = await tinker.ServiceClient().create_sampling_client(
        model_path=checkpoint["path"]
    )
    if sampler.get_base_model() != origin.base_checkpoint:
        raise IncompatibleTrainingTarget("Sampler returned a different base model")
    tokenizer = await asyncio.to_thread(sampler.get_tokenizer)

    async def score(ids):
        return await sampler.compute_logprobs(tinker.ModelInput.from_ints(ids))

    return lambda text: tokenizer.encode(text, add_special_tokens=False), score


def learner_for(model, lineage):
    from packages.core.policy import MockPolicy

    backend = os.getenv("AGENT_TRAINER", "offline")
    if backend == "tinker":
        if lineage.provider == "mock" or (
            lineage.base_checkpoint != os.getenv("TINKER_BASE_CHECKPOINT")
            or lineage.tokenizer_revision != os.getenv("TINKER_TOKENIZER_REVISION")
        ):
            raise IncompatibleTrainingTarget(
                "Capture differs from the configured Tinker checkpoint or tokenizer revision"
            )
        return TinkerLearner(lineage.base_checkpoint)
    if (
        backend == "offline"
        and model == MockPolicy.model_id
        and lineage.training_target == MockPolicy.lineage.training_target
    ):
        from .async_grpo_trainer import OfflineLearner

        return OfflineLearner()
    raise IncompatibleTrainingTarget("Trainer and capture lineage are incompatible")
