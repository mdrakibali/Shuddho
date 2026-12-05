# CW-10 / Package 03 — sandbox image process identity

## Task contract

- Objective: restore namespace startup under the existing finite process quota while retaining every reviewed payload restriction.
- Parent: [PR #1040](https://github.com/rumman52/Shuddho/pull/1040), refreshed to `d5c1cd290a7b2bb302c6e994414e7f4c736dc9ea`. Preserve its diagnostic probes, earlier mandatory image gate and scratch-only write assertions.
- Main readback: `ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808`. This follow-up is stacked source work, not a main synchronization or merge.
- Branch: `fix/fly-worker-container-startup-20261206`, targeting `feat/fly-private-workspace-review` in a separate draft PR.
- Interfaces: existing Docker worker identity, `execute_claim`, controlled image fixture and mandatory JUnit gate. No API, schema or flag change.
- Files: `Dockerfile.sandbox-worker`, `tests/test_fly_repository_container.py`, this contract and `PROGRESS.md`.

## Reproduction and supported diagnosis

The image built at parent head `200ea39f668e5b720d7bdaa4720918f3cce6a7c5`, then the real fixture failed: [run 47559916882 / Coworker job 145798634478](https://github.com/rumman52/Shuddho/actions/runs/47559916882/job/145798634478). There was **1 failed case in 0.32 seconds**, before a result receipt. The fixed synthetic diagnostic recorded:

```json
{"uid":999,"gid":999,"apparmor_label":"docker-default (enforce)","bounded_runner_output":["","bwrap: Creating new namespace failed: Resource temporarily unavailable\n"],"private_cleanup_verified":true}
```

The same job uses `postgres:16-bookworm`. Its publisher sets PostgreSQL UID/GID 999 in the [official Dockerfile at d01214e73b32f5c9795c54fc70ee169fbb9ea03d](https://github.com/docker-library/postgres/blob/d01214e73b32f5c9795c54fc70ee169fbb9ea03d/16/bookworm/Dockerfile), blob `18f3c6a83b73434def54ccfa53cad795f91496f6`. The worker previously allocated a system user without a fixed UID; the real diagnostic establishes that this build also ran as 999. `Dockerfile.coworker` separately reserves UID/GID 10001.

Linux documents that [`RLIMIT_NPROC`](https://man7.org/linux/man-pages/man2/getrlimit.2.html) counts processes/threads for the real UID, and [`clone`](https://man7.org/linux/man-pages/man2/clone.2.html) can return `EAGAIN` when too many processes exist. The worker's finite namespace setup quota is 8. Shared-UID contention is therefore a supported startup-failure hypothesis. **The diagnosis is not closed until the same real image fixture passes with the new identity.** A different failure after startup must be investigated separately.

## Bounded change and acceptance

The image reserves non-root UID/GID **10002**, distinct from both known co-located service identities. It retains the non-login account, absent home directory and private worker file ownership. The real fixture rejects root or either known shared identity and records actual UID/GID in its successful evidence receipt.

Setup process quota remains **8**; the trusted inner launcher lowers the hard quota to **1** before project code. Namespace flags, dropped capabilities, AppArmor behavior, no-new-privileges, outer PID/memory/CPU caps, network isolation, read-only mounts, timeout/control handling and cleanup are unchanged. No privilege exception or larger production quota is introduced.

The real image case must still verify all six controlled isolation checks, positive/failing/zero-test results, timeout rejection, cleanup and legacy direct Python. The parent's root/work-directory write assertions remain intact. Arbitrary repository reports remain unverified; this does not implement a trusted test-result evaluator.

## Verification and limits

```bash
uv run --locked --extra coworker pytest tests/test_fly_repository_worker.py tests/test_sandbox_worker_lifecycle.py -q -rs --junitxml=/tmp/fly-worker-uid-limits.xml
uv run --locked --extra coworker python -m scripts.mandatory_test_gate /tmp/fly-worker-uid-limits.xml --required-module tests.test_fly_repository_worker
uv run --locked --extra coworker python -m scripts.mandatory_test_gate /tmp/fly-worker-uid-limits.xml --required-module tests.test_sandbox_worker_lifecycle
```

Local result: **57 passed, zero skips/failures/errors**; both mandatory module gates passed. The later parent refresh changed neither the production worker nor these two modules. Container fixture syntax and whitespace checks passed. Docker is unavailable locally; namespace-substituted subprocess cases are not container isolation evidence. The mandatory real image lane and zero-skip gate remain required on the published head.

| Level | Status | Evidence boundary |
| --- | --- | --- |
| Implemented | Bounded identity candidate | Explicit non-root identity; controls retained |
| Repository-verified | Pending exact-head image CI | Local 57 cases cover unchanged supervisor behavior |
| Staging-verified | Blocked | No operated candidate/API/worker qualification |
| Production-qualified | No | Release evidence and independent approval absent |
| Activated | No | No deployment or flag changes |

Multiple sandbox workers sharing a real UID on one host can still contend for that UID's process quota. This change addresses the observed cross-service collision candidate; it does not qualify arbitrary hosted concurrency or host policy. Operators must preserve appropriate identity separation and qualify the actual deployment topology. Package 02 staging prerequisites remain unresolved. Rollback is a reviewed image rebuild from prior source; keep affected capabilities off until qualification. No hosted write, paid call, provisioning, deployment, secret change or main merge is part of this task.

Next action: inspect exact-head image CI, retain the real receipt on success, or use the bounded diagnostic for the next concrete failure. Obtain independent review before integrating this draft into its parent.
