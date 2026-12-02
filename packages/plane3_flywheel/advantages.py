from statistics import mean


def compute_group_advantages(rewards, method="grpo"):
    if method == "reinforce":
        return list(rewards)
    if not rewards or method != "grpo":
        raise ValueError("Expected a nonempty GRPO group")
    baseline = mean(rewards)
    return [r - baseline for r in rewards]
