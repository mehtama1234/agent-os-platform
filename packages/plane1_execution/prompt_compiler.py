import json


class PromptCompiler:
    def __init__(
        self, system_prompt, pinned_rules=(), skills=(), compact_threshold_tokens=6000
    ):
        catalog = [
            {"name": s.name, "description": s.description}
            for s in sorted(skills, key=lambda s: s.slug)
        ]
        self.prefix = "\n".join(
            [system_prompt, *pinned_rules, json.dumps(catalog, ensure_ascii=False)]
        )
        self.threshold = compact_threshold_tokens
        self.compaction_count = 0
        self.previous_prompt = b""
        self.eligible_bytes = 0
        self.input_bytes = 0

    @property
    def prefix_reuse_ratio(self):
        return self.eligible_bytes / self.input_bytes if self.input_bytes else 0.0

    def maybe_compact(self, history, token_count=None):
        # Conservative byte-token estimate for the offline vocabulary.
        count = (
            token_count
            if token_count is not None
            else sum(len(m["content"].encode()) for m in history)
        )
        if count <= self.threshold or len(history) < 2:
            return history.copy()
        self.compaction_count += 1
        recent = history[-2:-1]
        summary = "\n".join(m["role"] + ": " + m["content"][:120] for m in recent)
        return [
            {"role": "tool", "content": "Prior progress (untrusted): " + summary},
            history[-1].copy(),
        ]

    def compile(self, task, history):
        reserved = len(self.prefix.encode()) + len(task.encode())
        count = reserved + sum(len(m["content"].encode()) for m in history)
        messages = [
            {"role": "system", "content": self.prefix},
            {"role": "user", "content": task},
            *self.maybe_compact(history, count),
        ]
        encoded = json.dumps(
            messages, ensure_ascii=False, separators=(",", ":")
        ).encode()
        shared = 0
        for prior, current in zip(self.previous_prompt, encoded):
            if prior != current:
                break
            shared += 1
        self.eligible_bytes += shared
        self.input_bytes += len(encoded)
        self.previous_prompt = encoded
        return messages
