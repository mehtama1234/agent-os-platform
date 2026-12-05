"""CS329Z Lab 06: Agent Data Flywheel — Active Quality Selection vs. Raw Volume.

Zero-GPU deterministic simulation grounding Lectures 11-12 (What Data Do Agents Need?,
Data Selection & Quality — LIMA 2305.11206, SWE-smith 2504.21798):
1. Generates 5,000 synthetic trajectories containing trivial duplicates, unverified
   noisy/reward-hacked traces, medium verified traces, and rare edge-case recoveries.
2. Compares student policy evaluation after training on:
   - All 5,000 raw unfiltered trajectories
   - 500 uniformly random trajectories
   - 500 verifier-gated, deduplicated, stratum-balanced trajectories
"""

from __future__ import annotations

import json
import random
from typing import Any

SEED = 32906


def _train_and_eval_stratum_skill(
    selected: list[dict[str, Any]], n_strata: int
) -> tuple[float, float, float]:
    """Deterministic analytical model of fine-tuning skill across task strata."""
    unique_clean_per_stratum: list[set[int]] = [set() for _ in range(n_strata)]
    noisy_total = 0
    for row in selected:
        if row["verified_clean"]:
            unique_clean_per_stratum[row["stratum"]].add(row["cluster"])
        else:
            noisy_total += 1

    noise_rate = noisy_total / max(1, len(selected))
    stratum_scores = []
    rare_covered = 0
    for s in range(n_strata):
        c = len(unique_clean_per_stratum[s])
        # Saturating learning curve on unique verified patterns: 1 - exp(-c / 14)
        base_skill = 1.0 - (2.718281828 ** (-c / 14.0))
        # Noisy/reward-hacked traces corrupt imitation learning linearly with noise fraction
        effective = max(0.0, base_skill - 0.58 * noise_rate)
        stratum_scores.append(effective)
        if s >= 7 and c >= 25:  # strata 7..9 are rare edge-case strata
            rare_covered += 1

    overall_score = sum(stratum_scores) / n_strata
    rare_coverage = rare_covered / 3.0
    return overall_score, rare_coverage, noise_rate


def simulate() -> dict[str, Any]:
    rng = random.Random(SEED)

    n_pool = 5000
    n_strata = 10  # 0..2 common/duplicated, 3..6 medium, 7..9 rare edge-case recovery
    pool: list[dict[str, Any]] = []

    for i in range(n_pool):
        u = rng.random()
        if u < 0.48:
            # Heavy trivial duplicates in common strata 0..2 (only ~180 unique clusters)
            stratum = rng.randint(0, 2)
            verified_clean = True
            duplicate_cluster = stratum * 100 + rng.randint(0, 59)
        elif u < 0.78:
            # Noisy / unverified / reward-hacked trajectories (30% of raw pool)
            stratum = rng.randint(0, 6)
            verified_clean = False
            duplicate_cluster = 10000 + i
        elif u < 0.92:
            # Verified medium trajectories (strata 3..6)
            stratum = rng.randint(3, 6)
            verified_clean = True
            duplicate_cluster = 20000 + i
        else:
            # High-value rare edge-case recoveries (strata 7..9, only 8% of raw pool)
            stratum = rng.randint(7, 9)
            verified_clean = True
            duplicate_cluster = 30000 + i

        pool.append(
            {
                "id": i,
                "stratum": stratum,
                "verified_clean": verified_clean,
                "cluster": duplicate_cluster,
            }
        )

    # 1. Raw 5,000 dump
    raw_score, raw_rare_cov, raw_noise = _train_and_eval_stratum_skill(pool, n_strata)

    # 2. Random 500 unfiltered
    rand_500 = rng.sample(pool, 500)
    rand_score, rand_rare_cov, rand_noise = _train_and_eval_stratum_skill(
        rand_500, n_strata
    )

    # 3. Curated 500: verifier-gated + deduplicated + stratum-balanced active selection
    seen_clusters: set[int] = set()
    by_stratum: dict[int, list[dict[str, Any]]] = {s: [] for s in range(n_strata)}
    for row in pool:
        if not row["verified_clean"]:
            continue
        if row["cluster"] in seen_clusters:
            continue
        seen_clusters.add(row["cluster"])
        by_stratum[row["stratum"]].append(row)

    curated_500: list[dict[str, Any]] = []
    # Round-robin balanced sampling across all 10 strata up to 500 examples
    idx_map = {s: 0 for s in range(n_strata)}
    while len(curated_500) < 500:
        progressed = False
        for s in range(n_strata):
            if len(curated_500) >= 500:
                break
            rows = by_stratum[s]
            if idx_map[s] < len(rows):
                curated_500.append(rows[idx_map[s]])
                idx_map[s] += 1
                progressed = True
        if not progressed:
            break

    cur_score, cur_rare_cov, cur_noise = _train_and_eval_stratum_skill(
        curated_500, n_strata
    )

    metrics = {
        "pool_size": n_pool,
        "curated_size": len(curated_500),
        "data_reduction_factor_x": round(n_pool / max(1, len(curated_500)), 2),
        "raw_5000_eval_score": round(raw_score, 4),
        "random_500_eval_score": round(rand_score, 4),
        "curated_500_eval_score": round(cur_score, 4),
        "curated_vs_raw_gain_pts": round((cur_score - raw_score) * 100.0, 2),
        "rare_stratum_coverage_raw": round(raw_rare_cov, 4),
        "rare_stratum_coverage_curated": round(cur_rare_cov, 4),
        "noise_leakage_rate_raw": round(raw_noise, 4),
        "noise_leakage_rate_curated": round(cur_noise, 4),
    }

    return {
        "lab_id": "cs329z_lab06",
        "topic": "Agent Data Flywheel: Quality-Filtered Active Selection vs. Raw Volume (LIMA/SWE-smith)",
        "fundamental_limit": "sample_support",
        "metrics": metrics,
        "takeaway": (
            f"Verifier-gated, deduplicated, stratum-balanced selection reaches "
            f"{cur_score:.1%} eval score with {metrics['data_reduction_factor_x']:.0f}x fewer "
            f"trajectories than the raw 5,000 dump ({raw_score:.1%}, +{metrics['curated_vs_raw_gain_pts']:.1f} pts) "
            f"by eliminating {raw_noise:.1%} noisy imitation leakage."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
