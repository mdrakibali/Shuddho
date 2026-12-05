# RUKH-03A: enforce repository worker deadlines after verification

- Objective and user-visible behavior: a Fly test run cannot receive code, renew its worker lease, or publish a result after its session or attempt authority expires while waiting for database rows or verifying private source objects.
- Dependency tasks and current evidence: reuse Package 03 PR #1040's private workspace, exact review/apply, manifest-bound diagnostic execution, and inert repair flow. Its existing four backend modules passed 114 tests with no skips on the exact base head. Baseline main remains `ae31abda84f08293773bb78d9dea4cfad8122def`.
- Base branch/SHA: `feat/fly-private-workspace-review` at `200ea39f668e5b720d7bdaa4720918f3cce6a7c5`; refreshed from reproduction head `e6122b95b4747a38549925a6ff5edab7d62294ca`. The refresh preserves the parent's controlled worker-container diagnostic change and both progress entries. This is a narrow stacked follow-up, not a replacement implementation.
- Work branch/PR: `fix/rukh-03-repository-deadlines-20261206`; draft PR pending.
- Existing interfaces to reuse: `SandboxRepository.claim_executions`, `worker_control`, `complete_execution`, `fail_execution`, existing session/attempt leases and terminal records.
- Exact files to create/modify: `services/coworker/sandbox.py`, `tests/test_fly_repository_worker.py`, this contract, and `PROGRESS.md`.
- New interface signatures / schema and compatibility: no public API, schema, registry, flag, dependency, or worker protocol changes. Existing Python worker compatibility remains required.
- Acceptance scenarios and assertions: expiry during actual row queries and storage reads rejects claims, stops heartbeats, and rejects completion; session expiry persists source scrubbing and cleanup requirements; a lost attempt lease cannot be renewed, publish results, or close a live session through a late failure; a batch omits an earlier claim that expires while later source files are verified; valid work before expiry remains accepted with the existing unverified result label.
- Reproduction / initial failure: the exact base captures a timestamp before row acquisition and live manifest byte verification. Five outside-repository probes reproduced source return after session expiry, renewal after session/lease expiry, and result acceptance after session/lease expiry. The committed tests are run RED before source edits.
- Expected failure outcomes: expired sessions remain expired with no accepted repository result; their source and claim are revoked. Expired attempts return the existing claim-invalid error without overwriting a live session or preventing normal lease recovery.
- Tests and required CI commands: focused new deadline cases, complete Fly coding/execution/worker/admission modules, shared sandbox control-plane and worker-lifecycle modules; existing exact-head CI including the mandatory Fly no-skip gate and isolated worker-image lane.
- Secrets / owner / grant / approval / egress boundaries: all owned source, manifest, digest, exact review, sandbox policy, output bounds, network isolation, and separate apply checks stay in force. Tests use local fixtures and make no provider calls.
- Budget / timeout / cancellation / revocation behavior: no new budget path or retries. A time sampled before potentially blocking work is not authority to extend session or attempt deadlines. Existing cancellation and old-attempt finality remain authoritative.
- Default-off gate and rollback: all existing Fly and sandbox flags remain unchanged and default off. Revert only this follow-up if required; do not activate capabilities through this change.
- External prerequisites: hosted exact-head CI for the real worker-image lane. This environment has no usable local Docker isolation lane.
- Out of scope: trusted outer test evaluation, Node/TypeScript qualification, hosted staging, production activation, GitHub writes from Fly, and the separately owned frontend stale-draft follow-up.

## Completion evidence

| Level | Status | Exact revision / evidence |
| --- | --- | --- |
| Implemented | Yes | Final-time claim filtering and worker deadline checks after row acquisition/source verification. |
| Repository-verified | Pending | Exact final-head checks required. |
| Staging-verified | No | No staging run or provider operation. |
| Production-qualified | No | No production qualification claim. |
| Activated | No | No flags or runtime settings changed. |

- Test pass/fail/skip counts: base focused suite 114 passed, 0 skipped. First committed deadline RED: 11 failed, 3 passed, 51 deselected, 0 skipped. The separate late-failure RED: 1 failed, 65 deselected, 0 skipped. Final focused GREEN: 15 passed, 51 deselected, 0 skipped. The independent public owner/worker HTTP journey passed once: real private storage/database and Python subprocess, controlled planner and substituted namespace launch; no isolation claim. The first shared six-module run had 216 passes and one Alembic fixture setup error (`sqlite3.OperationalError: database or disk is full`) before the test body. After redirecting this worktree's empty ignored test-artifacts directory to a unique temporary directory, the unchanged-source rerun passed **217 tests, 0 skipped, in 82.49 seconds**. All six required-module JUnit gates passed.
- Exact-head CI links: pending draft publication. Parent [#1040 run 47558432961](https://github.com/rumman52/Shuddho/actions/runs/47558432961) on `e6122b95b4747a38549925a6ff5edab7d62294ca` failed its actual worker-container fixture with `sandbox_repository_result_invalid`; later Fly gates and broad Coworker tests were skipped. The image failure is independently assigned and must be resolved before any full exact-head CI claim.
- Review findings and resolution: exact apply replay and supplied-source binding defects from main are already fixed by #1040 and are preserved. This slice addresses only the reproduced deadline sampling defect.
- Residual risks: Python unittest reports remain untrusted, `test_result_verified=false`, and `qualified_test_profiles=[]`; this slice does not claim strict test-result qualification or solve the existing session/execution cancellation lock-order risk.
- Next exact action: publish the verified source as a draft stacked on the refreshed parent head and inspect exact-head CI. Investigate the inherited session/execution cancellation lock-order issue in a separate PostgreSQL-backed slice.
