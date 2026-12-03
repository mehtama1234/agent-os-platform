import asyncio
import random
from collections import Counter
from dataclasses import dataclass
from math import exp, log
from typing import Protocol

from packages.plane1_execution.tool_dispatch import digest
from .advantages import compute_group_advantages
from .sequence_stitcher import TokenSequence


def filter_fresh_groups(queued_versions, current_version, max_staleness=4):
    return [
        v for v in queued_versions if 0 <= current_version - v <= min(4, max_staleness)
    ]


@dataclass
class Group:
    version: int
    episodes: list[list[TokenSequence]]
    rewards: list[float]
    behavior_checkpoint: str | None = None
    source_ids: tuple[str, ...] = ()
    disposition: str = "queued"
    consumed_at_version: int | None = None
    trace: dict | None = None


class Learner(Protocol):
    async def forward_backward(self, samples, algorithm): ...
    async def optim_step(self): ...


class OfflineLearner:
    """Small trainable categorical reference model, scoped to one job and byte vocabulary."""

    sampler_provider = "mock"

    def __init__(self):
        self.logits = [0.0] * 256
        self.initial_logits = tuple(self.logits)
        self.reference_baseline_id = digest({"step": 0, "logits": self.initial_logits})
        self.gradient = Counter()
        self.steps = 0

    @staticmethod
    def scorer(weights):
        peak = max(weights)
        log_z = peak + log(sum(exp(weight - peak) for weight in weights))
        logprobs = [weight - log_z for weight in weights]

        async def score(ids):
            return [logprobs[token] for token in ids]

        return score

    async def candidate_scorer(self, checkpoint):
        return self.scorer(checkpoint["logits"])

    async def reference_scorers(self, checkpoint):
        return self.scorer(self.initial_logits), await self.candidate_scorer(checkpoint)

    async def text_encoder(self):
        return lambda text: list(text.encode("utf-8"))

    async def sample_group(self, checkpoint, prompt_ids, count, seed):
        weights = self.initial_logits if checkpoint is None else checkpoint["logits"]
        logprobs = await self.scorer(weights)(range(len(weights)))
        tokens = random.Random(seed).choices(
            range(len(weights)), weights=[exp(p) for p in logprobs], k=count
        )
        return [
            (token, logprobs[token], bytes([token]).decode("utf-8", errors="replace"))
            for token in tokens
        ]

    async def forward_backward(self, samples, algorithm):
        z = sum(exp(x) for x in self.logits)
        distribution = [exp(x) / z for x in self.logits]
        total_weight = 0.0
        for sequence, advantage in samples:
            for token, behavior, mask in zip(
                sequence.token_ids,
                sequence.sampling_logprobs,
                sequence.action_loss_mask,
                strict=True,
            ):
                if mask:
                    ratio = (
                        1
                        if algorithm == "sft_masked"
                        else exp(min(20.0, log(distribution[token]) - behavior))
                    )
                    weight = advantage * ratio
                    self.gradient[token] += weight
                    total_weight += weight
        for token, probability in enumerate(distribution):
            self.gradient[token] -= probability * total_weight

    async def optim_step(self):
        for token, gradient in self.gradient.items():
            self.logits[token] += 0.001 * gradient
        self.gradient.clear()
        self.steps += 1
        return {"step": self.steps, "logits": self.logits.copy()}


class AsyncGRPOTrainer:
    def __init__(self, learner, version=0, max_staleness=4, *, base_checkpoint=None):
        self.queue = asyncio.Queue()
        self.learner = learner
        self.version = version
        self.max_staleness = min(max_staleness, 4)
        self.dropped = 0
        self.zero_variance = 0
        self.checkpoints = (
            {version: base_checkpoint} if base_checkpoint is not None else {}
        )
        self.used_sources = set()

    def collect_fresh_batch(self, first=(), *, supervised=False):
        kept = []
        batch = list(first)
        while not self.queue.empty():
            batch.append(self.queue.get_nowait())
        for group in batch:
            group.consumed_at_version = self.version
            known_checkpoint = not self.checkpoints or (
                group.version in self.checkpoints
                and group.behavior_checkpoint == self.checkpoints[group.version]
            )
            fresh = 0 <= self.version - group.version <= self.max_staleness
            if supervised or (known_checkpoint and fresh):
                kept.append(group)
            else:
                group.disposition = "dropped"
                self.dropped += 1
        return kept

    async def step(self, algorithm="async_grpo", first=()):
        samples = []
        contributing = set()
        for group in self.collect_fresh_batch(
            first, supervised=algorithm == "sft_masked"
        ):
            weights = (
                [1.0] * len(group.rewards)
                if algorithm == "sft_masked"
                else compute_group_advantages(group.rewards)
            )
            if not any(weights):
                group.disposition = "zero_variance"
                self.zero_variance += 1
                continue
            group.disposition = "accepted"
            sources = group.source_ids or [None] * len(group.episodes)
            for episode, weight, source in zip(
                group.episodes, weights, sources, strict=True
            ):
                for sequence in episode:
                    if weight and any(sequence.action_loss_mask):
                        samples.append((sequence, weight))
                        if source is not None:
                            contributing.add(source)
        if not samples:
            return None
        await self.learner.forward_backward(samples, algorithm)
        checkpoint = await self.learner.optim_step()
        self.version += 1
        self.used_sources.update(contributing)
        if self.checkpoints:
            checkpoint_id = checkpoint.get("path") or digest(checkpoint)
            checkpoint["checkpoint_id"] = checkpoint_id
            self.checkpoints[self.version] = checkpoint_id
        return checkpoint

    async def fit(
        self,
        producers,
        algorithm="async_grpo",
        concurrency=4,
        on_group=None,
        check_active=None,
    ):
        """Each producer receives an atomic sampler snapshot and returns a complete task group."""
        pending = iter(enumerate(producers))
        active = {}
        checkpoint = None
        limit = 1 if algorithm == "sync_grpo" else concurrency
        if limit < 1:
            raise ValueError("Producer concurrency must be positive")
        async with asyncio.TaskGroup() as tasks:
            while True:
                if check_active is not None:
                    await check_active()
                while len(active) < limit and (item := next(pending, None)) is not None:
                    index, producer = item
                    active[tasks.create_task(producer(self.version, checkpoint))] = (
                        index
                    )
                if not active:
                    break
                done, _ = await asyncio.wait(
                    active, return_when=asyncio.FIRST_COMPLETED
                )
                for task in sorted(done, key=active.get):
                    del active[task]
                    group = task.result()
                    if check_active is not None:
                        await check_active()
                    candidate = await self.step(algorithm, [group])
                    if candidate is not None:
                        checkpoint = candidate
                    if on_group is not None:
                        await on_group(group)
        return checkpoint
