# CW-10 sandbox lifecycle concurrency follow-up

- **Objective:** cancellation, expiry and erasure must not deadlock sandbox workers; a delayed claim, heartbeat or result must use current authority after database waits.
- **Dependency:** the existing private Fly workspace source in draft #1040. Base `65386d5af842f076c37e58219264c711a40cc76a`, tree `a83f31c1004b6539b41cf506d64ec752fdb97726`, matches published `e6122b95b4747a38549925a6ff5edab7d62294ca`.
- **Branch:** `fix/rukh-03-sandbox-lifecycle-20261206`.
- **Reuse:** existing `SandboxSession`, `SandboxExecution`, worker claims, exact review/source validation, Account erasure and mandatory PostgreSQL tests. No schema, capability, budget or approval change.
- **Files:** `services/coworker/sandbox.py`, `services/coworker/retention.py`, `services/coworker/agent_repository.py` (lock-order comment only), `tests/test_coworker_postgres.py`, `tests/test_fly_repository_worker.py` (regression consolidation), this contract and `PROGRESS.md`.

## Reproduction and acceptance

Production repository entrypoints on a disposable PostgreSQL 18.6 cluster reproduced six Session/Execution deadlocks, including cancellation as the transaction victim. Four controlled-clock cases accepted expired Session/lease authority after a real row-lock wait. Two controls confirmed committed cancellation is not overwritten. The temporary reproduction suites reported **10 failed, 2 passed, zero skips** across two runs. No model, provider or sandbox process was invoked.

The initial port to the mandatory PostgreSQL module reported **18 failed, 38 deselected, zero skips**. These include cancellation/expiry against control, completion and failure; current authority after Session or Project waits; claim publication; and an erasure request that waits while holding Account.

The bounded implementation now:

1. Uses Session then Execution for blocking sandbox row locks, including explicit claim lock targets and fresh execution reads.
2. Preserves attempt, ownership, exact-source and exact-review fences, and the existing rejection after committed cancellation.
3. Reads current time after contested authority locks and before claim publication, lease renewal or result finality, including earlier candidates in a batch. A completion that crosses its deadline during a private object write publishes no artifact metadata or storage charge and removes the unpublished object.
4. Makes account erasure reject busy worker rows without waiting while Account is held, before revocation or deletion begins.
5. Preserves compatible Account/Project ordering, including the implicit Account foreign-key lock when a worker inserts its audit event. Busy reviewed Run rows remain prepared without consuming an attempt and can be claimed later.
6. Preserves terminal legacy Session state during late failure and retains a prior worker's cleanup requirement when a fresh sibling expires in the same claim batch.

Independent review also reproduced the pre-existing Project deletion / AuditEvent Account-FK deadlock. Acquiring owner Account KEY SHARE before repository Project validation removes that cycle without serializing workers against one another. Mixed claim batches must not subsequently block on an Agent Run while retaining Account.

The additional permanent cancellation-victim, project-deletion, legacy final-authority and terminal-failure regressions reported **9 failed, 56 deselected, zero skips** against the unchanged baseline package. Review probes also reproduced expiry of an earlier source while a later batch candidate waited, cleanup-state downgrade, and the mixed planner/claim cycle. The permanent mandatory module now contains 30 new lifecycle cases, including both schedules in which cancellation itself previously lost the deadlock. A worker that commits before cancellation obtains its lock may finish; a committed cancellation still prevents a late successful result.

## Verification commands

Use a dedicated PostgreSQL database through `SHUDDHO_TEST_POSTGRES_URL`, with server/session timezone UTC as in CI:

```bash
uv run --locked --extra coworker pytest tests/test_coworker_postgres.py -q -rs --junitxml=/tmp/sandbox-lifecycle-postgres.xml
uv run --locked --extra coworker python -m scripts.mandatory_test_gate /tmp/sandbox-lifecycle-postgres.xml --required-module tests.test_coworker_postgres
uv run --locked --extra coworker pytest tests/test_sandbox_control_plane.py tests/test_sandbox_worker_lifecycle.py tests/test_sandbox_admission_locking.py tests/test_fly_repository_worker.py tests/test_coworker_retention.py tests/test_agent_code_proposal_persistence.py -q -rs --junitxml=/tmp/sandbox-lifecycle-focused.xml
```

Local commands used the existing locked environment's Python at `/workspace/scratch/c4f9dfa351bb/Shuddho/.venv/bin/python`. The temporary `/tmp/rukh_run_postgres.py` wrapper started PostgreSQL 18.6, ran pytest and stopped PostgreSQL in one execution namespace; no shared or hosted database was used. `TZ=UTC` and `/tmp/rukh_pg_utc_pytest.py` verified `SHOW TimeZone = UTC` before the final mandatory run. The source checkout was `/tmp/Shuddho-sandbox-lifecycle`.

## Boundaries

Worker/container process code is a separate slice. Repository unittest reports remain unverified and no test profile becomes qualified. No arbitrary-test evaluator, provider action, hosted execution, deployment or activation is introduced. Existing default-off gates and rollback behavior remain.

## Completion evidence

| Level | Status | Evidence |
| --- | --- | --- |
| Implemented | Complete for this scope | Existing lifecycle locks, clocks and erasure fence repaired |
| Repository verification | Focused local checks passed; final-head CI pending | Current regression consolidation: 85 worker cases and 76 PostgreSQL cases, zero skips, both module gates passed. Earlier 70/279/140-case scopes are historical and overlap. |
| Staging-verified | No | Not operated |
| Production-qualified | No | Not operated |
| Activated | No | No flag or capability change |

Final local evidence:

- `/tmp/rukh-sandbox-postgres-utc-final.xml` and `.log`: **68 passed, zero skips**, PostgreSQL 18.6, UTC; 13.17 seconds.
- `/tmp/rukh-sandbox-focused-final.xml` and `.log`: **279 passed, zero skips**; 139.78 seconds. Modules collected 82 control-plane, 6 worker-lifecycle, 9 admission-locking, 51 Fly-worker, 49 retention and 82 Agent-persistence tests.
- Independent reviewer `/root/writing_next_slice/sandbox_lifecycle_review`: no blocking findings; **10 passed, 58 deselected, zero skips** against real PostgreSQL 18.6 UTC. Result `/tmp/rukh-sandbox-independent.xml`.
- `git diff --check` passed. Reviewed source blobs: sandbox `6dadc17fd12f1053b2027ad3087b550c5fb74eaa`, retention `bbad16af18faea86d7f28baccfbc260f344373d8`, Agent comment `520a73c02b462f37e57e1353406aa2ed4be952d1`, PostgreSQL tests `be56fd9de5777a82fdfa310a6886bef7ef4a9971`.

An earlier full run reported 67 passed and one unrelated approval timestamp formatting failure: the same instant appeared as `+00:00` and `+06:00`. The isolated test also failed against unchanged baseline source (`/tmp/rukh-sandbox-baseline-timezone.xml`). The disposable server inherited Asia/Dhaka; the UTC rerun passed all 68. No approval-formatting source or test was changed.

These local runs overlap and are not one combined qualification total. Exact published-head hosted CI and maintainer review remain publication gates. No local database test proves container isolation, hosted restart recovery or operated staging qualification.

## Final selection-boundary correction and prerequisite integration

Review of overlapping existing PR #1044 reproduced one remaining persistence case: an expired session selected earlier in a claim batch released no source, but the early guard left its parent `prepared` or `running`. Two mandatory PostgreSQL scenarios (undispatched and reclaimed) failed before the correction. The existing stop helper now persists `expired`, `cancel_requested=true` and `session_expired` before consuming an attempt, preserving conservative cleanup and already terminal/cancelled state. No lock-order or authority relaxation was added.

Source fix `79a82577679a5be69312a154f5581adf0793bddf` passed the full **70-case PostgreSQL 18.6 UTC module** and **140 focused control-plane/Fly-worker cases**, each with zero skips; all relevant module gates passed. Independent bounded review found no blocker. Reports: `/tmp/rukh-claim-selection-expiry-postgres.xml`, `/tmp/rukh-claim-selection-expiry-focused.xml`, with the original two-case RED at `/tmp/rukh-claim-selection-expiry-red.xml`. The new regression reads persisted rows directly, without a get/list call that could conceal missing expiry finalization.

Final local integration `f82310cafa4096f9c37c5b9b74771adf8a061acc` preserves current #1040 source at published `5190fc10e8da1832fb4acdaa08125e7d0cd1c1a9`. That prerequisite's actual [container job](https://github.com/rumman52/Shuddho/actions/runs/47565461338/job/145816135206) passed one outer test and eight controlled inner isolation cases with zero skips; artifact `15951403817` was downloaded and inspected. It is independent image-boundary evidence, not a lifecycle staging/recovery claim. Current-head full CI and maintainer approval for this follow-up remain required.

## Existing regression consolidation — 6 December 2026 (Asia/Dhaka)

This test-only continuation starts from published #1051 `1a2ed32a864418807a0d8c8370153822370b0853`, already based on #1040 `5190fc10e8da1832fb4acdaa08125e7d0cd1c1a9`. Local branch: `test/rukh-fly-lifecycle-regressions-20261206`. Preserve this implementation instead of merging competing #1044/#1048 production changes. Only the two existing test modules, this contract and `PROGRESS.md` change; production, worker/container, isolation and CI files are byte-identical to the base.

Worker-test provenance is #1044 `56e57e2624b0f8403c3db60a5e8415ba94613a47`, `tests/test_fly_repository_worker.py` blob `8340ee5e3f6eb874fd336d992fd3cabc8268a83c`: eight existing functions cover 22 parameterized row/source deadline, delayed-valid, final-batch source-expiry/read-budget, later-sibling revocation and live-batch cases. The source, authority, lease, receipt and durable-state assertions are preserved. Only cleanup expectations are adapted to this implementation's existing semantics.

The PostgreSQL race coverage comes from #1048 `8540da083ce6d08f99c41e1c9e9443fe59ccb969`, `tests/test_coworker_postgres.py` blob `4f1d4e61a28b44a63090314d9db48809708c6fbd`. Extend the current matrix to repository tests and legacy Python, cancellation and expiry, and control/completion/failure: twelve cases in one matrix, adding six legacy cases without duplicating the six repository cases. Reassert persisted Session state, cancellation and cleanup alongside the existing execution-state, source-scrub, lease/claim and empty-result checks. Legacy control/failure omit the repository-only attempt argument; legacy completion uses its existing typed observation.

Inherited-case execution distinguished contract changes from authority failures. The original fifteen boundary cases on unchanged #1051 produced **13 passed / 2 failed / zero skips**; both failures expected no cleanup for an undispatched expired claim, whereas the existing contract conservatively requires cleanup. The seven additional unchanged batch cases produced **4 passed / 3 failed / zero skips**, again at cleanup assertions. An initial blanket adaptation then produced **83 passed / 2 failed / zero skips** in the complete worker module: the earlier, fully verified candidate requires cleanup when rejected at final batch publication, while the later candidate rejected during its own first source verification remains `not_required`. The final test asserts that exact ordered `required` / `not_required` pair, preserving every source/state/lease/read-budget assertion. No set of alternative acceptable outcomes or production change was introduced.

Final verification on Python 3.12.16: **85 worker tests passed in 8.46 seconds** and **76 PostgreSQL tests passed in 12.23 seconds**, each with zero failures, errors or skips; both required-module JUnit gates passed. PostgreSQL was an existing local 18.7 binary, a disposable loopback cluster, and verified UTC timezone. Its process stopped and data directory was removed after the run. An earlier 76-case run before the legacy argument fidelity adjustment also passed and is retained separately. Both changed test modules compile, and `git diff --check` passes. Independent automated final review found no blocker after verifying the exact cleanup distinction and legacy argument fidelity; exact published-head CI and independent maintainer approval remain required.

Evidence is retained under `/workspace/scratch/476122c6c31d/verification/pr1051-regression-consolidation/`: `batch-inherited.xml`, `worker-before-expectation-refinement.xml`, `postgres-before-legacy-attempt.xml`, final `worker.xml` / `postgres.xml`, matching logs, `mandatory-gates.json` and the disposable-cluster runner/logs. The independently run fifteen-case packet remains under `/workspace/scratch/476122c6c31d/verification/pr1051-existing-deadline-compatibility/`, including exact source provenance. These overlapping runs are not an aggregate qualification total.

Reproduce the affected checks with the coworker environment and a dedicated local PostgreSQL URL configured as above:

```bash
python -m pytest tests/test_fly_repository_worker.py -q -rs --junitxml=/tmp/fly-lifecycle-worker.xml
TZ=UTC python -m pytest tests/test_coworker_postgres.py -q -rs --junitxml=/tmp/fly-lifecycle-postgres.xml
python -m scripts.mandatory_test_gate /tmp/fly-lifecycle-worker.xml --required-module tests.test_fly_repository_worker
python -m scripts.mandatory_test_gate /tmp/fly-lifecycle-postgres.xml --required-module tests.test_coworker_postgres
```

This continuation does not execute or qualify the worker container, hosted recovery, a trusted test profile or staging. Existing selected-candidate, matching API/persistent-worker/schema and operator-scope prerequisites remain; no deployment, provider call, runtime flag or activation changes.
