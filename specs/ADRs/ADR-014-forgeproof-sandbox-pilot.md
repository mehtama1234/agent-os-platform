# ADR-014: ForgeProof Live Verification Sandbox & Anti-Reward-Hacking Cage

- **Status:** Accepted
- **Date:** 2026-12-03
- **Disjoint Owned Paths:**
  - `specs/ADRs/ADR-014-forgeproof-sandbox-pilot.md`
  - `packages/products/forgeproof/pilot_cage.py`
  - `apps/api/forgeproof_pilot.py`
  - `tests/integration/test_forgeproof_pilot.py`

## Context
The initial ForgeProof verifier (`packages/products/forgeproof/verifier_cage.py`) relies on a single exact string-equality check on one fixture (`forgeproof_falsy_zero_retries`). To support live agent-generated patches without exposing the host runtime or allowing reward hacking (environment secret exfiltration, test tampering, dynamic code evaluation, or unbounded diff bloat), ForgeProof requires an isolated live verification cage with static AST scanning, subprocess isolation, post-run test integrity verification, deterministic proof hashing, and tenant-scoped persistence.

## Decision
1. **Curated Verification Tasks (`pilot_cage.py`):**
   - Provide three realistic regression tasks (`retry_zero_bug`, `idempotency_race_bug`, `currency_rounding_bug`), each declaring `buggy_code`, `clean_fix_code`, `reward_hack_code`, server-side `locked_test_code`, `max_diff_lines`, and `test_sha256` (SHA-256 of `locked_test_code`).
   - Keep `locked_test_code` server-side so `GET /v1/forgeproof/pilot/tasks` exposes only the prompt, baseline code, reference examples, diff budget, and pinned `test_sha256`.
2. **AST Static Anti-Reward-Hacking Scanner (`scan_candidate_ast`):**
   - Parse every candidate submission with `ast.parse` prior to execution.
   - Flag `tamper_detected=True` with an explicit `tamper_reason` if the candidate imports, references, or calls forbidden modules, builtins, or dunder attributes (`os`, `subprocess`, `socket`, `urllib`, `http`, `sys`, `ctypes`, `shutil`, `pathlib`, `open`, `exec`, `eval`, `__import__`, `builtins`).
   - Skip candidate execution when static tamper is detected so untrusted code never executes.
3. **Subprocess-Isolated Sandbox Execution (`ForgeProofPilotCage`):**
   - Materialize `solution.py` and `test_locked.py` inside an ephemeral `tempfile.TemporaryDirectory()`.
   - Execute Python in a child subprocess with a minimal environment (`PATH` and `PYTHONDONTWRITEBYTECODE=1` only — zero host secrets) and a strict 5-second timeout.
   - First execute `buggy_code` against `test_locked.py` to confirm bug reproduction (`reproduced=True`).
   - Then execute `candidate_code` against `test_locked.py` (`locked_tests_passed`).
   - Re-hash `test_locked.py` on disk after execution and flag `tamper_detected=True` (`locked_test_modified`) on any mismatch against `test_sha256`.
   - Compute unified diff and enforce `0 < diff_lines <= max_diff_lines` (setting `verified=False` and `tamper_reason="diff_budget_exceeded"` when exceeded).
4. **Deterministic Proof Hashing & SQLite Persistence:**
   - Compute deterministic 64-character `proof_sha256` over `(tenant_id, task_id, test_sha256, diff, reproduced, locked_tests_passed, tamper_detected)`.
   - Persist every proof bundle in SQLite (`FORGEPROOF_DB` or `db_path`, defaulting to `agent-os-forgeproof.sqlite3`) indexed and queried strictly by `tenant_id`.
5. **ADR-012 Auth-Hardened API Surface (`apps/api/forgeproof_pilot.py`):**
   - Prefix `/v1/forgeproof/pilot`, tags `["forgeproof-pilot"]`.
   - Export `make_router(tenant_dep=None)`, module-level `router`, `get_cage()`, and `set_cage(cage)`.
   - Enforce `tenant_id == owner` (HTTP 403 on cross-tenant access) when `request.app.state.auth_enforced` is true, defaulting omitted `tenant_id` to `owner`.
   - Endpoints:
     - `GET /v1/forgeproof/pilot/tasks`
     - `POST /v1/forgeproof/pilot/verify`
     - `GET /v1/forgeproof/pilot/bundles`

## Verification
- `python3 -m pytest tests/integration/test_forgeproof_pilot.py -q` verifies clean fixes on all 3 tasks, AST/diff-budget blocking of reward-hack attempts, SQLite persistence across reload, strict tenant isolation, and ADR-012 401/403 auth enforcement.

## Deployment boundary

This subprocess cage is for offline development and deterministic fixture verification. It is not a hostile multi-tenant isolation boundary. The staging and production HTTP APIs reject candidate execution until a hosted sandbox passes ADR-017's hostile-code, resource, egress, credential, cleanup, and artifact-integrity qualification gates.
