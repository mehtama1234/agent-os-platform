import os


class TinkerLearner:
    def __init__(self, model):
        import tinker

        self.sdk = tinker
        self.client = tinker.ServiceClient().create_lora_training_client(
            base_model=model, rank=16
        )
        self.step = 0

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


def learner_for(model):
    backend = os.getenv("AGENT_TRAINER", "offline")
    if backend == "tinker":
        return TinkerLearner(model)
    if backend == "offline" and model == "mock-policy-v1":
        from .async_grpo_trainer import OfflineLearner

        return OfflineLearner()
    raise ValueError("Trainer and base model are incompatible")
