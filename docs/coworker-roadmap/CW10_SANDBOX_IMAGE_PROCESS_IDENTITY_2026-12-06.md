# CW-10 / Package 03 — sandbox image process identity

## Task contract

- Objective: reserve a stable non-root worker identity distinct from co-located services while retaining the reviewed parent's startup, payload and filesystem restrictions.
- Parent: [PR #1040](https://github.com/rumman52/Shuddho/pull/1040), current published head `5190fc10e8da1832fb4acdaa08125e7d0cd1c1a9`. The prior integration used `a5b7c2f85df7284aabdb88ca1c695828b5429abd` (tree-equivalent to local `388c62311c715d3283396a3399c2177b92963b0d`). Preserve the newer parent's fixed identity, enforced AppArmor profile, empty candidate procfs, immutable syscall filter, mandatory image gate, deferred setup process limit and read-only mounts.
- Main readback: `ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808`, included through the refreshed parent. This follow-up does not merge into main.
- Branch: `fix/fly-worker-container-startup-20261206`, targeting `feat/fly-private-workspace-review` in a separate draft PR.
- Interfaces: existing Docker worker identity, `execute_claim`, controlled image fixture and mandatory JUnit gate. No API, schema or flag change.
- Files: `Dockerfile.sandbox-worker`, `tests/test_fly_repository_container.py`, this contract and `PROGRESS.md`.

## Reproduction and supported diagnosis

The image built at parent head `200ea39f668e5b720d7bdaa4720918f3cce6a7c5`, then the real fixture failed: [run 47559916882 / Coworker job 145798634478](https://github.com/rumman52/Shuddho/actions/runs/47559916882/job/145798634478). There was **1 failed case in 0.32 seconds**, before a result receipt. The fixed synthetic diagnostic recorded:

```json
{"uid":999,"gid":999,"apparmor_label":"docker-default (enforce)","bounded_runner_output":["","bwrap: Creating new namespace failed: Resource temporarily unavailable\n"],"private_cleanup_verified":true}
```

The same job uses `postgres:16-bookworm`. Its publisher sets PostgreSQL UID/GID 999 in the [official Dockerfile at d01214e73b32f5c9795c54fc70ee169fbb9ea03d](https://github.com/docker-library/postgres/blob/d01214e73b32f5c9795c54fc70ee169fbb9ea03d/16/bookworm/Dockerfile), blob `18f3c6a83b73434def54ccfa53cad795f91496f6`. The worker previously allocated a system user without a fixed UID; the real diagnostic establishes that this build also ran as 999. `Dockerfile.coworker` separately reserves UID/GID 10001.

Linux documents that [`RLIMIT_NPROC`](https://man7.org/linux/man-pages/man2/getrlimit.2.html) counts processes/threads for the real UID, and [`clone`](https://man7.org/linux/man-pages/man2/clone.2.html) can return `EAGAIN` when too many processes exist. The failing `200ea39f` worker applied a namespace setup quota of 8. Shared-UID contention was therefore a supported startup-failure hypothesis. The refreshed parent independently reproduced that error with controlled same-UID siblings and deferred the reduction until its trusted inner launcher. The UID change remains an additional identity separation; a passing combined image must not be attributed to it alone. **The identical real image fixture must pass on the final combined head.**

## Bounded change and acceptance

The original identity-only candidate reserved non-root UID/GID **10002**. The current parent has since qualified dedicated UID/GID **65532**, so this integration retains **65532** consistently in the Dockerfile and controlled image assertions. Both identities avoid the known co-located services; retaining the parent's exact identity avoids regressing its qualified confinement contract. The non-login account, absent home directory and private worker file ownership remain. The real fixture requires the exact identity, enforced profile, no-new-privileges and zero capabilities; its successful evidence retains both the parent's flat identity fields and this PR's `worker_identity` object.

Trusted namespace setup now retains the inherited host process limit, as implemented by the refreshed parent. The immutable inner launcher sets both hard and soft `RLIMIT_NPROC` to **1** before repository or legacy Python code loads. Other CPU, address-space, file-size, descriptor and core limits still apply before setup, and the controlled outer container retains its PID cap of **64**. The parent also remounts `/` and `/dev` read-only while preserving monitored `/tmp` scratch and ordinary device I/O. This identity follow-up changes none of those controls, namespace flags, dropped capabilities, AppArmor behavior, no-new-privileges, network isolation, timeout handling or cleanup.

The real image case must still verify all eight controlled isolation checks, positive/failing/zero-test results, timeout rejection, cleanup and legacy direct Python. The parent's regular-file write denials at `/`, `/work`, `/usr`, `/dev` and `/dev/shm`, writable scratch and functional `/dev/null` assertions remain intact. Arbitrary repository reports remain unverified; this does not implement a trusted test-result evaluator.

## Verification and limits

```bash
uv run --locked --extra coworker pytest tests/test_fly_repository_worker.py tests/test_sandbox_worker_lifecycle.py -q -rs --junitxml=/tmp/fly-worker-uid-limits.xml
uv run --locked --extra coworker python -m scripts.mandatory_test_gate /tmp/fly-worker-uid-limits.xml --required-module tests.test_fly_repository_worker
uv run --locked --extra coworker python -m scripts.mandatory_test_gate /tmp/fly-worker-uid-limits.xml --required-module tests.test_sandbox_worker_lifecycle
```

Original identity-only candidate result: **57 passed, zero skips/failures/errors**; both mandatory module gates passed. The current synchronization preserves the refreshed parent's production worker and worker-test blobs, including its verified startup and filesystem corrections. The combined container fixture and its actual embedded program compile; all identity assertions and the parent's stronger write-denial assertions are preserved. Docker is unavailable locally; namespace-substituted subprocess cases are not container isolation evidence. The mandatory real image lane and zero-skip gate remain required on the final published head.

| Level | Status | Evidence boundary |
| --- | --- | --- |
| Implemented | Bounded identity candidate | Explicit non-root identity; controls retained |
| Repository-verified | Pending final combined-head image CI | Historical 57 identity-candidate cases and parent source verification remain separate from image qualification |
| Staging-verified | Blocked | No operated candidate/API/worker qualification |
| Production-qualified | No | Release evidence and independent approval absent |
| Activated | No | No deployment or flag changes |

The inherited host process limit and outer container limits still bound trusted setup. Identity separation does not qualify arbitrary hosted concurrency or host policy; operators must qualify the actual deployment topology. Package 02 staging prerequisites remain unresolved. Rollback is a reviewed image rebuild from prior source; keep affected capabilities off until qualification. No hosted write, paid call, provisioning, deployment, secret change or main merge is part of this task.

Next action: inspect exact-head image CI, retain the real receipt on success, or use the bounded diagnostic for the next concrete failure. Obtain independent review before integrating this draft into its parent.

## Current-parent review refresh — 6 December 2026

The synchronization above resolves Dockerfile, controlled-fixture and progress conflicts with current parent `5190fc10e8da1832fb4acdaa08125e7d0cd1c1a9`. Its Dockerfile, worker, worker regressions, workflow and profile remain exact parent blobs. The combined embedded program compiles; exact UID65532, enforced profile, no-new-privileges, zero capabilities and the nested identity record remain. Official AppArmor4.1 compile-only validation and whitespace checks pass. Parent CI run47565461338 passed all five implementation jobs; refreshed child-head image CI and independent review remain required. No local Docker or hosted activation is claimed.
