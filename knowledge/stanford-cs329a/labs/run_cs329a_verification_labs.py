"""Run all 4 Stanford CS329A Deterministic Zero-GPU Python Verification Labs.

Pure Python 3.12 stdlib implementation with zero external packages, zero GPU,
deterministic seed 2026329, executing in < 1s.

Exports `knowledge/stanford-cs329a/data/exports/lab-verification-results.json`
matching the exact schema of `knowledge/cmu-11768/data/exports/lab-verification-results.json`.
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Any

SEED = 2026329

VALID_FUNDAMENTAL_LIMITS = {
    "information",
    "waiting_or_movement",
    "feedback_or_delay",
    "sample_support",
    "boundary_constraint",
    "incentive_or_proxy_gap",
}


def simulate_lab01() -> dict[str, Any]:
    """Lab 01: Process Reward Model (PRM) Step Verification vs. Outcome-Only (ORM) Credit Assignment."""
    rng = random.Random(SEED + 1)
    trajectories_simulated = 120
    steps_per_trajectory = 8
    per_step_error_prob = 0.14
    lucky_wrong_step_final_prob = 0.30
    prm_step_error_recall = 0.92
    prm_valid_step_false_alarm = 0.015

    truly_valid_chains = 0
    flawed_chains = 0
    lucky_wrong_step_chains = 0

    orm_rewarded_chains = 0
    orm_true_valid_rewarded = 0

    prm_accepted_chains = 0
    prm_true_valid_accepted = 0
    prm_exact_first_error_hits = 0
    prm_flagged_flawed_steps_sum = 0
    prm_flagged_flawed_count = 0

    for _ in range(trajectories_simulated):
        step_errors = [rng.random() < per_step_error_prob for _ in range(steps_per_trajectory)]
        first_error_idx = next((idx for idx, is_err in enumerate(step_errors) if is_err), None)
        is_truly_valid = first_error_idx is None

        if is_truly_valid:
            truly_valid_chains += 1
            final_answer_correct = True
        else:
            flawed_chains += 1
            final_answer_correct = rng.random() < lucky_wrong_step_final_prob
            if final_answer_correct:
                lucky_wrong_step_chains += 1

        # ORM grades only the final answer after all 8 steps finish.
        if final_answer_correct:
            orm_rewarded_chains += 1
            if is_truly_valid:
                orm_true_valid_rewarded += 1

        # PRM grades every step sequentially and halts on the first detected error.
        prm_first_flag_idx: int | None = None
        for idx, is_err in enumerate(step_errors):
            if is_err:
                if rng.random() < prm_step_error_recall:
                    prm_first_flag_idx = idx
                    break
            else:
                if rng.random() < prm_valid_step_false_alarm:
                    prm_first_flag_idx = idx
                    break

        if prm_first_flag_idx is None:
            if final_answer_correct:
                prm_accepted_chains += 1
                if is_truly_valid:
                    prm_true_valid_accepted += 1
        elif not is_truly_valid:
            prm_flagged_flawed_count += 1
            prm_flagged_flawed_steps_sum += prm_first_flag_idx + 1
            if prm_first_flag_idx == first_error_idx:
                prm_exact_first_error_hits += 1

    orm_valid_chain_precision = round(orm_true_valid_rewarded / orm_rewarded_chains, 4)
    orm_false_positive_credit_rate = round(lucky_wrong_step_chains / orm_rewarded_chains, 4)
    prm_valid_chain_precision = round(prm_true_valid_accepted / prm_accepted_chains, 4)
    prm_precision_gain_pts = round(100.0 * (prm_valid_chain_precision - orm_valid_chain_precision), 2)
    prm_early_error_localization_rate = round(prm_exact_first_error_hits / flawed_chains, 4)
    orm_mean_feedback_delay_steps = float(steps_per_trajectory)
    prm_mean_steps_to_first_error_flag = round(
        prm_flagged_flawed_steps_sum / prm_flagged_flawed_count, 2
    )

    assert lucky_wrong_step_chains > 0
    assert prm_valid_chain_precision > orm_valid_chain_precision + 0.15
    assert prm_early_error_localization_rate > 0.75
    assert prm_mean_steps_to_first_error_flag < orm_mean_feedback_delay_steps - 2.0

    return {
        "lab_id": "cs329a_lab01",
        "topic": "Process Reward Model (PRM) Step Verification vs. Outcome-Only (ORM) Credit Assignment",
        "fundamental_limit": "feedback_or_delay",
        "metrics": {
            "trajectories_simulated": trajectories_simulated,
            "steps_per_trajectory": steps_per_trajectory,
            "truly_valid_chains": truly_valid_chains,
            "flawed_chains": flawed_chains,
            "lucky_wrong_step_chains": lucky_wrong_step_chains,
            "orm_rewarded_chains": orm_rewarded_chains,
            "orm_false_positive_credit_rate": orm_false_positive_credit_rate,
            "orm_valid_chain_precision": orm_valid_chain_precision,
            "prm_valid_chain_precision": prm_valid_chain_precision,
            "prm_precision_gain_pts": prm_precision_gain_pts,
            "prm_early_error_localization_rate": prm_early_error_localization_rate,
            "orm_mean_feedback_delay_steps": orm_mean_feedback_delay_steps,
            "prm_mean_steps_to_first_error_flag": prm_mean_steps_to_first_error_flag,
        },
        "takeaway": (
            f"Across {trajectories_simulated} 8-step chains, ORM rewards {lucky_wrong_step_chains} "
            f"lucky wrong-step chains (valid-chain precision {orm_valid_chain_precision:.1%}) with "
            f"8.0-step feedback delay, whereas PRM step verification lifts valid-chain precision to "
            f"{prm_valid_chain_precision:.1%} (+{prm_precision_gain_pts:.1f} pts) and pinpoints the "
            f"exact first broken step in {prm_early_error_localization_rate:.1%} of flawed chains "
            f"(mean flag at step {prm_mean_steps_to_first_error_flag:.2f})."
        ),
    }


def _sample_mean_and_var(values: list[float]) -> tuple[float, float]:
    n = len(values)
    mean = sum(values) / n
    var = sum((x - mean) ** 2 for x in values) / n
    return mean, var


def simulate_lab02() -> dict[str, Any]:
    """Lab 02: Self-Play Synthetic Data Collapse vs. Verifier-Filtered Bootstrapping."""
    rng_unfiltered = random.Random(SEED + 20)
    rng_filtered = random.Random(SEED + 21)

    generations = 6
    samples_per_generation = 400
    num_modes = 8
    # Ground-truth valid target region: |x - mode_center| <= valid_radius
    mode_centers = [-3.5 + float(i) for i in range(num_modes)]
    valid_radius = 0.38

    # Initial model covers all 8 modes with moderate competence and variance.
    initial_mode_weights = [1.0 / num_modes] * num_modes
    initial_error_std = 0.56
    initial_bias = 0.0

    def evaluate_policy(
        mode_weights: list[float],
        bias: float,
        error_std: float,
        eval_rng: random.Random,
    ) -> tuple[float, float, float]:
        xs: list[float] = []
        valid_count = 0
        total_abs_offset = 0.0
        cumulative: list[float] = []
        running = 0.0
        for w in mode_weights:
            running += w
            cumulative.append(running)

        for _ in range(samples_per_generation):
            u = eval_rng.random() * running
            mode_idx = 0
            for idx, c in enumerate(cumulative):
                if u <= c:
                    mode_idx = idx
                    break
            center = mode_centers[mode_idx]
            offset = eval_rng.gauss(bias, error_std)
            xs.append(center + offset)
            total_abs_offset += abs(offset)
            if abs(offset) <= valid_radius:
                valid_count += 1

        _, variance = _sample_mean_and_var(xs)
        solve_rate = valid_count / samples_per_generation
        mean_abs_offset = total_abs_offset / samples_per_generation
        return solve_rate, variance, mean_abs_offset

    # Baseline generation 0 measurement
    init_rng = random.Random(SEED + 29)
    init_solve_rate, init_variance, _ = evaluate_policy(
        initial_mode_weights, initial_bias, initial_error_std, init_rng
    )

    # Branch A: Unfiltered recursive self-training (model collapse + drift)
    unf_weights = list(initial_mode_weights)
    unf_bias = initial_bias
    unf_std = initial_error_std

    for _ in range(generations):
        counts = [0] * num_modes
        offsets: list[float] = []
        cumulative = []
        running = 0.0
        for w in unf_weights:
            running += w
            cumulative.append(running)

        for _ in range(samples_per_generation):
            # Nucleus/top-p truncation drops tail modes slightly each generation
            u = rng_unfiltered.random() * running
            mode_idx = 0
            for idx, c in enumerate(cumulative):
                if u <= c:
                    mode_idx = idx
                    break
            counts[mode_idx] += 1
            # Unverified hallucinations inject systematic drift into next-gen targets
            offset = rng_unfiltered.gauss(unf_bias + 0.11, unf_std * 0.94)
            offsets.append(offset)

        # Temperature-sharpened empirical refit shrinks tail mode mass recursively
        sharpened = [(c / samples_per_generation) ** 1.55 for c in counts]
        total_s = sum(sharpened)
        unf_weights = [s / total_s for s in sharpened]
        unf_bias = sum(offsets) / len(offsets)
        unf_std = math.sqrt(sum((o - unf_bias) ** 2 for o in offsets) / len(offsets))

    unf_gen6_solve_rate, unf_gen6_variance, unf_gen6_drift = evaluate_policy(
        unf_weights, unf_bias, unf_std, random.Random(SEED + 22)
    )
    unf_active_modes = sum(1 for w in unf_weights if w >= 0.02)

    # Branch B: Verifier-filtered STaR/ReST bootstrapping
    flt_weights = list(initial_mode_weights)
    flt_bias = initial_bias
    flt_std = initial_error_std

    for _ in range(generations):
        verified_counts = [0] * num_modes
        verified_offsets: list[float] = []

        # Uniform problem prompt sampling + verifier rejection of invalid traces
        for i in range(samples_per_generation):
            mode_idx = i % num_modes
            offset = rng_filtered.gauss(flt_bias, flt_std)
            if abs(offset) <= valid_radius:
                verified_counts[mode_idx] += 1
                verified_offsets.append(offset)

        # Refit solely on verifier-accepted traces while preserving mode balance
        total_v = max(1, sum(verified_counts))
        empirical_v = [c / total_v for c in verified_counts]
        flt_weights = [0.5 * ew + 0.5 * (1.0 / num_modes) for ew in empirical_v]
        flt_bias = sum(verified_offsets) / len(verified_offsets)
        v_std = math.sqrt(
            sum((o - flt_bias) ** 2 for o in verified_offsets) / len(verified_offsets)
        )
        # Keep mild exploration floor so the policy stays sharp inside valid bounds
        flt_std = max(0.18, 0.72 * v_std + 0.28 * flt_std)

    flt_gen6_solve_rate, flt_gen6_variance, flt_gen6_drift = evaluate_policy(
        flt_weights, flt_bias, flt_std, random.Random(SEED + 23)
    )
    flt_active_modes = sum(1 for w in flt_weights if w >= 0.02)

    init_solve_rate = round(init_solve_rate, 4)
    unf_gen6_solve_rate = round(unf_gen6_solve_rate, 4)
    flt_gen6_solve_rate = round(flt_gen6_solve_rate, 4)
    solve_rate_gap_gen6_pts = round(100.0 * (flt_gen6_solve_rate - unf_gen6_solve_rate), 2)

    init_variance = round(init_variance, 4)
    unf_gen6_variance = round(unf_gen6_variance, 4)
    flt_gen6_variance = round(flt_gen6_variance, 4)
    unf_var_retention_pct = round(100.0 * (unf_gen6_variance / init_variance), 2)
    flt_var_retention_pct = round(100.0 * (flt_gen6_variance / init_variance), 2)
    unf_gen6_drift = round(unf_gen6_drift, 4)
    flt_gen6_drift = round(flt_gen6_drift, 4)

    assert unf_gen6_solve_rate < init_solve_rate - 0.15
    assert flt_gen6_solve_rate > init_solve_rate + 0.15
    assert unf_var_retention_pct < 55.0
    assert flt_var_retention_pct > 80.0
    assert flt_active_modes == num_modes
    assert unf_active_modes < num_modes
    assert flt_gen6_drift < unf_gen6_drift * 0.4

    return {
        "lab_id": "cs329a_lab02",
        "topic": "Self-Play Synthetic Data Collapse vs. Verifier-Filtered Bootstrapping",
        "fundamental_limit": "sample_support",
        "metrics": {
            "generations": generations,
            "samples_per_generation": samples_per_generation,
            "ground_truth_modes": num_modes,
            "initial_solve_rate": init_solve_rate,
            "unfiltered_gen6_solve_rate": unf_gen6_solve_rate,
            "verifier_filtered_gen6_solve_rate": flt_gen6_solve_rate,
            "solve_rate_gap_gen6_pts": solve_rate_gap_gen6_pts,
            "initial_distribution_variance": init_variance,
            "unfiltered_gen6_variance": unf_gen6_variance,
            "unfiltered_variance_retention_pct": unf_var_retention_pct,
            "verifier_filtered_gen6_variance": flt_gen6_variance,
            "verifier_filtered_variance_retention_pct": flt_var_retention_pct,
            "unfiltered_gen6_active_modes": unf_active_modes,
            "verifier_filtered_gen6_active_modes": flt_active_modes,
            "unfiltered_gen6_mean_abs_offset": unf_gen6_drift,
            "verifier_filtered_gen6_mean_abs_offset": flt_gen6_drift,
        },
        "takeaway": (
            f"Over {generations} recursive generations, unfiltered self-training drops solve rate "
            f"from {init_solve_rate:.1%} to {unf_gen6_solve_rate:.1%} and shrinks support variance "
            f"to {unf_var_retention_pct:.1f}% ({unf_active_modes}/{num_modes} active modes), while "
            f"verifier-filtered STaR/ReST bootstrapping lifts solve rate to "
            f"{flt_gen6_solve_rate:.1%} (+{solve_rate_gap_gen6_pts:.1f} pts) across all "
            f"{flt_active_modes}/{num_modes} modes ({flt_var_retention_pct:.1f}% variance retained)."
        ),
    }


def simulate_lab03() -> dict[str, Any]:
    """Lab 03: Test-Time Compute Scaling — Best-of-N vs. Process-Guided Beam Search."""
    rng_tasks = random.Random(SEED + 30)
    rng_bon = random.Random(SEED + 31)
    rng_beam = random.Random(SEED + 32)

    tasks_evaluated = 100
    steps_per_task = 6
    tokens_per_step = 100
    best_of_n_samples = 8
    beam_width = 4
    beam_branch_factor = 2

    # Both methods spend exactly 4,800 tokens per task (48 step generations * 100 tokens).
    bon_tokens_per_task = best_of_n_samples * steps_per_task * tokens_per_step
    beam_tokens_per_task = (beam_width * beam_branch_factor) * steps_per_task * tokens_per_step
    assert bon_tokens_per_task == beam_tokens_per_task == 4800

    # Per-task step success probability profiles for hard 6-step tasks.
    task_step_probs = [round(rng_tasks.uniform(0.56, 0.72), 4) for _ in range(tasks_evaluated)]

    single_sample_solved = 0
    bon_solved = 0
    bon_total_steps_generated = 0
    bon_wasted_post_error_steps = 0

    beam_solved = 0
    beam_total_steps_generated = 0
    beam_wasted_post_error_steps = 0

    for p_step in task_step_probs:
        # Arm 1: Uniform Best-of-N (N=8 full 6-step rollouts, scored only at the end)
        bon_candidates: list[tuple[bool, float]] = []
        for sample_idx in range(best_of_n_samples):
            broken = False
            for _ in range(steps_per_task):
                bon_total_steps_generated += 1
                if broken:
                    bon_wasted_post_error_steps += 1
                else:
                    if rng_bon.random() >= p_step:
                        broken = True
            # Final outcome verifier picks a valid trajectory if one exists (high precision).
            score = rng_bon.gauss(0.90 if not broken else 0.25, 0.12)
            bon_candidates.append((not broken, score))
            if sample_idx == 0 and not broken:
                single_sample_solved += 1

        bon_best_valid, _ = max(bon_candidates, key=lambda item: item[1])
        if bon_best_valid:
            bon_solved += 1

        # Arm 2: Process-Guided Beam Search (B=4 beams, K=2 branches/beam = 8 step-evals/step)
        # Step 1 expands 8 initial step candidates from root and retains top 4 beams.
        beams: list[bool] = []
        step1_candidates: list[tuple[bool, float]] = []
        for _ in range(beam_width * beam_branch_factor):
            beam_total_steps_generated += 1
            valid = rng_beam.random() < p_step
            prm_score = rng_beam.gauss(0.86 if valid else 0.22, 0.14)
            step1_candidates.append((valid, prm_score))
        step1_candidates.sort(key=lambda item: item[1], reverse=True)
        beams = [valid for valid, _ in step1_candidates[:beam_width]]

        # Steps 2..6 expand each surviving beam by 2 branches and prune back to 4 beams.
        for _ in range(1, steps_per_task):
            next_candidates: list[tuple[bool, float]] = []
            for parent_valid in beams:
                for _ in range(beam_branch_factor):
                    beam_total_steps_generated += 1
                    if not parent_valid:
                        beam_wasted_post_error_steps += 1
                        child_valid = False
                    else:
                        child_valid = rng_beam.random() < p_step
                    prm_score = rng_beam.gauss(0.86 if child_valid else 0.22, 0.14)
                    next_candidates.append((child_valid, prm_score))
            next_candidates.sort(key=lambda item: item[1], reverse=True)
            beams = [valid for valid, _ in next_candidates[:beam_width]]

        # Final selection chooses the highest-scored surviving beam (already sorted).
        if beams[0]:
            beam_solved += 1

    single_sample_solve_rate = round(single_sample_solved / tasks_evaluated, 4)
    bon_solve_rate = round(bon_solved / tasks_evaluated, 4)
    beam_solve_rate = round(beam_solved / tasks_evaluated, 4)
    beam_over_bon_gain_pts = round(100.0 * (beam_solve_rate - bon_solve_rate), 2)
    bon_wasted_pct = round(100.0 * bon_wasted_post_error_steps / bon_total_steps_generated, 2)
    beam_wasted_pct = round(100.0 * beam_wasted_post_error_steps / beam_total_steps_generated, 2)

    assert beam_solve_rate > bon_solve_rate + 0.15
    assert bon_solve_rate > single_sample_solve_rate
    assert beam_wasted_pct < bon_wasted_pct - 20.0

    return {
        "lab_id": "cs329a_lab03",
        "topic": "Test-Time Compute Scaling: Best-of-N vs. Process-Guided Beam Search",
        "fundamental_limit": "waiting_or_movement",
        "metrics": {
            "tasks_evaluated": tasks_evaluated,
            "steps_per_task": steps_per_task,
            "tokens_per_step": tokens_per_step,
            "token_budget_per_task": bon_tokens_per_task,
            "best_of_n_samples": best_of_n_samples,
            "best_of_n_tokens_per_task": bon_tokens_per_task,
            "beam_width": beam_width,
            "beam_branch_factor": beam_branch_factor,
            "beam_search_tokens_per_task": beam_tokens_per_task,
            "single_sample_solve_rate": single_sample_solve_rate,
            "best_of_n_solve_rate": bon_solve_rate,
            "beam_search_solve_rate": beam_solve_rate,
            "beam_over_bon_gain_pts": beam_over_bon_gain_pts,
            "best_of_n_wasted_post_error_token_pct": bon_wasted_pct,
            "beam_search_wasted_post_error_token_pct": beam_wasted_pct,
        },
        "takeaway": (
            f"Under an equal 4,800-token budget across {tasks_evaluated} hard 6-step tasks, "
            f"uniform Best-of-8 wastes {bon_wasted_pct:.1f}% of tokens continuing broken chains "
            f"(solve rate {bon_solve_rate:.1%}), whereas process-guided beam search (B=4, K=2) "
            f"cuts post-error token waste to {beam_wasted_pct:.1f}% and lifts solve rate to "
            f"{beam_solve_rate:.1%} (+{beam_over_bon_gain_pts:.1f} pts)."
        ),
    }


def simulate_lab04() -> dict[str, Any]:
    """Lab 04: Reflective Prompt Evolution (GEPA) vs. Blind Random Mutation."""
    rng_world = random.Random(SEED + 40)
    rng_blind = random.Random(SEED + 41)
    rng_gepa = random.Random(SEED + 42)

    optimization_rounds = 20
    num_clauses = 12
    num_options = 4
    train_tasks_count = 48
    held_out_tasks_count = 80
    clauses_per_task = 3

    # Ground-truth optimal rule index (0..3) for each of the 12 prompt clauses.
    target_prompt = [rng_world.randrange(num_options) for _ in range(num_clauses)]
    # Start with a weak initial prompt (only 2 of 12 clauses aligned).
    initial_prompt = [(target_prompt[i] + 1) % num_options for i in range(num_clauses)]
    initial_prompt[0] = target_prompt[0]
    initial_prompt[1] = target_prompt[1]

    # Each task depends on 3 prompt clauses; failing any required clause causes task failure.
    train_tasks = [
        tuple(sorted(rng_world.sample(range(num_clauses), k=clauses_per_task)))
        for _ in range(train_tasks_count)
    ]
    held_out_tasks = [
        tuple(sorted(rng_world.sample(range(num_clauses), k=clauses_per_task)))
        for _ in range(held_out_tasks_count)
    ]

    def eval_prompt(prompt: list[int], tasks: list[tuple[int, ...]]) -> tuple[float, list[int]]:
        passed = 0
        failing_clause_counts = [0] * num_clauses
        for req_clauses in tasks:
            failed = [c for c in req_clauses if prompt[c] != target_prompt[c]]
            if not failed:
                passed += 1
            else:
                for c in failed:
                    failing_clause_counts[c] += 1
        return passed / len(tasks), failing_clause_counts

    initial_held_out_rate, _ = eval_prompt(initial_prompt, held_out_tasks)

    # Arm 1: Blind Random Mutation (scalar pass-rate feedback only, no failure-trace attribution)
    blind_prompt = list(initial_prompt)
    blind_train_rate, _ = eval_prompt(blind_prompt, train_tasks)
    blind_accepted_edits = 0
    blind_held_out_curve: list[float] = []

    for _ in range(optimization_rounds):
        candidate = list(blind_prompt)
        clause_idx = rng_blind.randrange(num_clauses)
        alternatives = [v for v in range(num_options) if v != candidate[clause_idx]]
        candidate[clause_idx] = rng_blind.choice(alternatives)

        cand_train_rate, _ = eval_prompt(candidate, train_tasks)
        if cand_train_rate > blind_train_rate:
            blind_prompt = candidate
            blind_train_rate = cand_train_rate
            blind_accepted_edits += 1

        ho_rate, _ = eval_prompt(blind_prompt, held_out_tasks)
        blind_held_out_curve.append(ho_rate)

    blind_final_held_out = round(blind_held_out_curve[-1], 4)

    # Arm 2: Reflective Prompt Evolution (GEPA — failure-trace diagnosis + targeted rewrite)
    gepa_prompt = list(initial_prompt)
    gepa_train_rate, gepa_fail_counts = eval_prompt(gepa_prompt, train_tasks)
    gepa_accepted_edits = 0
    gepa_held_out_curve: list[float] = []
    tried_values: dict[int, set[int]] = {i: {gepa_prompt[i]} for i in range(num_clauses)}

    for _ in range(optimization_rounds):
        max_fail = max(gepa_fail_counts)
        if max_fail > 0:
            # Diagnose the highest-frequency failing clause from execution traces.
            target_clause = gepa_fail_counts.index(max_fail)
            candidate = list(gepa_prompt)
            # Reflective trace diagnosis proposes the exact fix with 0.80 probability,
            # otherwise tests an untried alternative rule and refines next round.
            if rng_gepa.random() < 0.80 and target_prompt[target_clause] not in tried_values[target_clause]:
                proposed_val = target_prompt[target_clause]
            else:
                untried = [v for v in range(num_options) if v not in tried_values[target_clause]]
                proposed_val = rng_gepa.choice(untried) if untried else target_prompt[target_clause]

            tried_values[target_clause].add(proposed_val)
            candidate[target_clause] = proposed_val

            cand_train_rate, cand_fail_counts = eval_prompt(candidate, train_tasks)
            if cand_train_rate >= gepa_train_rate and sum(cand_fail_counts) < sum(gepa_fail_counts):
                gepa_prompt = candidate
                gepa_train_rate = cand_train_rate
                gepa_fail_counts = cand_fail_counts
                gepa_accepted_edits += 1

        ho_rate, _ = eval_prompt(gepa_prompt, held_out_tasks)
        gepa_held_out_curve.append(ho_rate)

    gepa_final_held_out = round(gepa_held_out_curve[-1], 4)
    held_out_gain_pts = round(100.0 * (gepa_final_held_out - blind_final_held_out), 2)

    convergence_threshold = 0.80
    gepa_rounds_to_80pct = next(
        (idx + 1 for idx, rate in enumerate(gepa_held_out_curve) if rate >= convergence_threshold),
        optimization_rounds + 1,
    )
    gepa_rounds_to_surpass_blind_final = next(
        (idx + 1 for idx, rate in enumerate(gepa_held_out_curve) if rate > blind_final_held_out),
        optimization_rounds + 1,
    )
    convergence_speedup_x = round(optimization_rounds / gepa_rounds_to_surpass_blind_final, 2)

    assert gepa_final_held_out > blind_final_held_out + 0.25
    assert gepa_final_held_out >= 0.90
    assert gepa_rounds_to_80pct <= 14
    assert gepa_rounds_to_surpass_blind_final <= 6
    assert convergence_speedup_x >= 3.0

    return {
        "lab_id": "cs329a_lab04",
        "topic": "Reflective Prompt Evolution (GEPA) vs. Blind Random Mutation",
        "fundamental_limit": "information",
        "metrics": {
            "optimization_rounds": optimization_rounds,
            "prompt_clauses": num_clauses,
            "held_out_tasks": held_out_tasks_count,
            "initial_held_out_pass_rate": round(initial_held_out_rate, 4),
            "blind_mutation_final_held_out_pass_rate": blind_final_held_out,
            "gepa_final_held_out_pass_rate": gepa_final_held_out,
            "held_out_pass_rate_gain_pts": held_out_gain_pts,
            "blind_mutation_accepted_edits": blind_accepted_edits,
            "gepa_accepted_edits": gepa_accepted_edits,
            "convergence_threshold_pass_rate": convergence_threshold,
            "gepa_rounds_to_80pct": gepa_rounds_to_80pct,
            "gepa_rounds_to_surpass_blind_final": gepa_rounds_to_surpass_blind_final,
            "convergence_speedup_x": convergence_speedup_x,
        },
        "takeaway": (
            f"Over {optimization_rounds} prompt-optimization rounds across {num_clauses} clauses, "
            f"blind scalar mutation reaches {blind_final_held_out:.1%} on {held_out_tasks_count} "
            f"held-out tasks, whereas failure-trace-guided GEPA surpasses that mark in "
            f"{gepa_rounds_to_surpass_blind_final} rounds ({convergence_speedup_x:.2f}x faster), "
            f"hits 80% in {gepa_rounds_to_80pct} rounds, and finishes at "
            f"{gepa_final_held_out:.1%} (+{held_out_gain_pts:.1f} pts)."
        ),
    }


LAB_FUNCTIONS = [
    simulate_lab01,
    simulate_lab02,
    simulate_lab03,
    simulate_lab04,
]


def run_all_labs() -> dict[str, Any]:
    """Execute all 4 deterministic Stanford CS329A labs and validate output schema."""
    results: list[dict[str, Any]] = []
    for fn in LAB_FUNCTIONS:
        res = fn()
        assert isinstance(res, dict), f"{fn.__name__}: must return dict"
        for key in ("lab_id", "topic", "fundamental_limit", "metrics", "takeaway"):
            assert key in res, f"{fn.__name__}: missing key '{key}'"
        assert isinstance(res["lab_id"], str) and res["lab_id"].strip()
        assert isinstance(res["topic"], str) and res["topic"].strip()
        assert res["fundamental_limit"] in VALID_FUNDAMENTAL_LIMITS, (
            f"{fn.__name__}: invalid fundamental_limit '{res['fundamental_limit']}'"
        )
        assert isinstance(res["metrics"], dict) and len(res["metrics"]) > 0
        assert isinstance(res["takeaway"], str) and res["takeaway"].strip()
        results.append(res)

    return {
        "course": "stanford-cs329a",
        "labs_total": len(LAB_FUNCTIONS),
        "labs_passed": len(results),
        "all_passed": len(results) == len(LAB_FUNCTIONS),
        "results": results,
    }


def main() -> int:
    labs_dir = Path(__file__).resolve().parent
    course_dir = labs_dir.parent
    export_path = course_dir / "data" / "exports" / "lab-verification-results.json"
    export_path.parent.mkdir(parents=True, exist_ok=True)

    payload = run_all_labs()
    for res in payload["results"]:
        print(f"[PASS] {res['lab_id']} ({res['fundamental_limit']}): {res['takeaway']}")

    export_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"\n{payload['labs_passed']}/{payload['labs_total']} labs passed. Exported results to {export_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
