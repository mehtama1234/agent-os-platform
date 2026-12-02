from math import comb


def pass_at_k(n, correct, k):
    if not 0 <= correct <= n or not 1 <= k <= n:
        raise ValueError("Invalid sample budget")
    return 1 - comb(n - correct, k) / comb(n, k)


def parallel_distill_refine(candidates, verify, distill, refine):
    evidence = [(candidate, verify(candidate)) for candidate in candidates]
    refined = refine(distill(evidence))
    return refined, verify(refined)


def tournament(candidates, choose):
    bracket = list(candidates)
    if not bracket:
        raise ValueError("Empty tournament")
    while len(bracket) > 1:
        winners = [choose(a, b) for a, b in zip(bracket[::2], bracket[1::2])]
        if len(bracket) % 2:
            winners.append(bracket[-1])
        bracket = winners
    return bracket[0]
