# CW-10 / Package 03 — private Fly workspace, tests and reviewed repair

Date: 6 December 2026 (Asia/Dhaka).

## Task contract

- **Objective:** complete one private Fly journey: import a commit-pinned repository snapshot, sync owned immutable files, generate a bounded multi-file proposal, inspect every server diff and its digest, separately approve and apply it, run Python unittest, and request a fresh inert repair after a recorded failure.
- **Base:** `main` at `6eed8b6206e48e69e6acb2df120baa18dea9e9c2`.
- **Review branch:** `feat/fly-private-workspace-review`; draft PR and final exact-head check links are recorded in the PR handoff.
- **Dependencies:** the existing project/GitHub read-only binding, Fly manifest/proposal/review records, immutable `DocumentVersion` storage, provider budget leases, sandbox sessions/executions and retention sweeper. Migration `0068` already expresses the required correlations; the source migration graph remains at `0073`.
- **First unfinished slice confirmed:** the baseline React Tests panel did not connect the existing proposal/workspace APIs to the owner journey; the declared repository-test request was not connected to owner-facing execution/repair routes. Existing source scaffolding was retained.
- **Scope:** 03A and the dependency-ready Python diagnostic/repair source portion of 03B/03C. Strict test-result qualification is incomplete: arbitrary Python can forge an in-process unittest receipt. Node built-in tests and TypeScript require separate profile implementation/qualification. Operated CW-09–11 checks require Package 02's matching frozen infrastructure.
- **Out of scope:** GitHub publication from Fly, arbitrary shell commands, project dependency installation, production activation, paid provisioning and changes to old Temporal histories.

## Changed interfaces and compatibility

The existing workspace, proposal list/detail/generation/review/apply routes retain their request contracts. Apply adds an immutable `application` receipt with `proposal_id`, `review_sha256`, `applied_revision` and `applied_manifest_sha256`. The top-level response remains the current workspace, so a later sync does not overwrite the receipt for an earlier successful application.

New authenticated owner/project routes reuse the existing sandbox ledger:

| Method and suffix under `/api/v1/projects/{project_id}/fly` | Behavior |
| --- | --- |
| `GET /tests` | Latest bounded execution history, available after feature rollback |
| `POST /tests` | Admit the exact expected revision and optional applied proposal with an idempotency key |
| `GET /tests/{execution_id}` | Read an owner/project-scoped execution and its evidence |
| `DELETE /tests/{execution_id}` | Cancel through existing cleanup and lease revocation |
| `POST /tests/{execution_id}/repair` | Reserve a bounded repair attempt and generate a fresh unreviewed proposal |

Repository workers advertise `bwrap-python311-unittest-v2`. The claim's `repository_executor_contract` and worker identity's `attempt` are additive optional fields for old clients; the exact contract and attempt are mandatory for repository work. Old workers can still claim direct Python work, while older repository implementations cannot claim the new profile.

Execution results retain the tested project/revision/digest/proposal, selected runners, finish state, exit status, bounded diagnostic hashes and a version-1 `repository_test` report. Python unittest is the sole implemented repository diagnostic profile. The API advertises `qualified_test_profiles=[]` and stores server-owned `test_result_verified=false` and `test_evidence_trust=untrusted_framework_report`. Process exit zero is represented as generic execution `succeeded`; the UI labels a structurally consistent positive report **Completed — unverified**, never Passed. Zero reported tests, all-skipped tests, missing evidence and contradictory reports display Unavailable.

## Implementation and boundaries

### Workspace, review and application

The normal Fly UI exposes explicit server load and sync, exact proposal diffs/digests, separate approval and application, test states, cancellation and repair. Drafts are isolated by owner/project. Stale responses cannot silently replace newer editor content; request identities survive lost responses. Existing Bangla/English rendering and the read-only importer remain intact.

Server use revalidates owner/project links, repository binding, canonical manifest identity, immutable versions, state, expiry, size and private bytes. Application checks approval and source expiry again after object verification, enforces resulting workspace bounds, and uses consistent account → project → manifest → proposal lock order. Approval changes no workspace bytes. Identical application retries retain their original receipt; changed review digests are rejected.

Object cleanup includes attempted PUTs whose responses were lost, reconciles durable references before deleting after uncertain commits, and conservatively retains objects when reconciliation is unavailable. The existing sweeper recognizes live patch objects and expires unreviewed proposals. Account erasure and project deletion retire Fly rows in foreign-key-safe order; project deletion preserves existing document versions.

### Repository tests

Admission binds the exact live workspace and verifies supplied bytes. Claim, control and completion recheck source ownership, link, expiry, digest and stored bytes. Source revocation cancels the work and revokes its lease. Repository claim attempts fence stale completions even when the same worker ID restarts.

The worker accepts inert bounded snapshot JSON and owns the Python harness. Its real namespace command mounts `/repo` read-only, provides separate writable scratch, clears the environment and excludes Node, host paths and the Docker socket. Existing time, CPU, memory, disk, output, cancellation and process cleanup controls remain in force. A bounded structured result file is separate from stdout/stderr. Cleanup completes before publication.

Independent review reproduced a stronger problem than weak assertions: a module containing no tests can write a forged positive result file and exit zero before unittest discovery. Because arbitrary project Python shares the framework interpreter, a nonce, private global, file descriptor or static definition count cannot authenticate completed test cases. The API and UI therefore preserve the unverified boundary for every positive report, including ordinary successful fixture runs. Results also retain `output_trust=untrusted`.

**The strict 03B positive-test/zero-discovery qualification requirement remains incomplete.** A future qualified profile needs a trusted outer evaluator that owns supported case enumeration, assertions and outcomes while treating isolated project execution as untrusted values. This PR does not claim to have implemented that profile. Failed reports can still inform a bounded inert repair because the diagnostics are explicitly untrusted and application requires fresh human review.

Trusted Bubblewrap setup retains the inherited host process limit: lowering `RLIMIT_NPROC` before the new user namespace would also count unrelated processes sharing the host UID. An application-owned read-only launcher lowers both hard and soft inner process limits to one before loading project or legacy Python code. CPU, address space, file size, descriptor and core limits still apply before setup; the real-image fixture retains its container PID limit of 64 and checks both startup and denied `fork()`.

### Repair

Repair requires an unexpired failed execution with positive Python test evidence, matching diagnostic hashes, verified cleanup and the exact current manifest. Diagnostics are redacted before UTF-8 byte clipping and passed as untrusted data through the existing model budget lease. Admission and post-model finalization recheck the binding and result eligibility.

All admitted attempts, including failed or concurrent generation, count toward the existing two-attempt maximum. The chain survives apply/rerun and UI reload. Every repair is a new unreviewed proposal; generation and approval remain inert until a separate exact application request.

## Acceptance and verification

Required regression scenarios cover multi-file create/update/delete, approval without mutation, duplicate apply, changed replay digest, later workspace revisions, lost responses, foreign project/version, changed or expired source, deleted/unlinked source, partial writes, uncertain commits, cleanup and disabled flags. Repository coverage adds old/new worker eligibility, tampering at admission/claim/control/completion, zero tests, missing receipts, failure, timeout, cancellation, stale attempt, cleanup and direct Python compatibility. Repair coverage adds redaction, expiry during model await, concurrent caps, fresh approval, exact rerun and stale-base denial.

The original six-module command was run before implementation: **212 passed, zero skips**. The original web-editor suite passed **263 tests**. These are baseline evidence, not verification of the changed tree.

Local implementation checks observed before the final branch review:

| Check | Observed result |
| --- | --- |
| Backend lifecycle/retention RED | 25 intended failures with 48 passing cases |
| First backend lifecycle/retention GREEN | 73 passed, zero skips |
| Additional denial/reconciliation/expiry cases | 9 passed, zero skips |
| Receipt, project-delete and expiry-during-read regressions | Each reproduced before its fix; final 3 passed |
| Existing legacy code proposal contract | 44 passed, zero skips |
| New owner test/repair integration | 17 passed, zero skips |
| New worker suite | 47 passed, zero skips |
| Existing sandbox control and worker lifecycle | 88 passed, zero skips |
| Web editor | 277 passed, zero skips; TypeScript and Vite production build passed |

The combined owner-test/worker/GitHub/browser run passed **141 tests, zero skips**. The expanded Fly/retention/legacy-proposal persistence run passed **165 tests, zero skips**. Review then found and reproduced editor aliasing, an overlapping save race, replay lock inversion, in-flight commit cleanup, process-limit startup failure and forged positive reports. The first five receive focused fixes/regressions; the last receives an explicit unverified product/API boundary and remains an incomplete qualification requirement. Shared admission capacity is serialized using the existing owner row, with reviewed dispatch preserving the existing run-before-account order. Final exact-head CI and follow-up review are recorded in the PR. Do not add overlapping test counts to invent a total.

CI extends the existing mandatory Fly gate with the execution, worker and shared admission-lock modules. After building the real worker image it runs `tests/test_fly_repository_container.py` with `SHUDDHO_REQUIRE_FLY_WORKER_ISOLATION=true`, followed by the zero-skip mandatory JUnit gate. This lane checks real read-only mounts, credential and host-path absence, private loopback, writable scratch, child-process denial, controlled positive/failing/zero-test cases, timeout, cleanup and legacy direct Python. JUnit and fixture hashes are retained as Actions artifacts. These controlled isolation cases do not authenticate arbitrary project test reports. Existing browser and PostgreSQL jobs remain required.

Local Docker and Podman are unavailable. The actual local bubblewrap probe fails with `bwrap: loopback: Failed to create NETLINK_ROUTE socket: Operation not permitted`. Local subprocess fixtures substitute namespace launch and therefore provide no isolation qualification. The container lane's actual result must be inspected on the exact PR head before making any container claim.

Follow-up source checks passed **282 web-editor tests and the production build**, **60 shared admission/worker tests**, and **7 uncertain-commit cleanup cases**, all with zero skips. The lock tests inspect actual ORM admission boundaries and stored capacity behavior; they do not reproduce PostgreSQL lock scheduling. The inherited Session → Execution cancellation/expiry order versus Execution → Session worker order remains a separate control-plane concurrency limitation, so operated cancellation/expiry qualification is still required.

### Shared host UID startup regression

At diagnostic head `200ea39f668e5b720d7bdaa4720918f3cce6a7c5`, [the real-image job in run 47559916882](https://github.com/rumman52/Shuddho/actions/runs/47559916882/job/145798634478) failed before the runner with `bwrap: Creating new namespace failed: Resource temporarily unavailable`. The bounded fixture recorded UID/GID 999, `docker-default (enforce)` and verified private cleanup. The job also ran a PostgreSQL container. This is consistent with shared host-UID process accounting; the exact hosted UID process count was not captured. [Docker's official NPROC documentation](https://docs.docker.com/reference/cli/docker/container/run/#for-nproc-usage) describes this cross-container limit.

A bounded local probe with 12 same-UID sibling threads reproduced the identical Bubblewrap error with the old pre-namespace `(8, 8)` limit; retaining the inherited limit let the same user/PID/IPC/UTS namespace command exit zero. This probe did not qualify network isolation. The production fix defers only the process-limit reduction until the existing immutable launcher. It changes no container privileges, network or mount policy, other resource limits, flags or mandatory checks.

The strengthened real-process regression holds 12 idle same-UID sibling processes, requires an actual trusted setup fork, and then loads both repository and legacy Python through the exact launcher. Both source paths observe `(1, 1)` immediately and cannot fork; the repository case also cannot raise its hard limit. Test-first RED: **2 failed, zero skips**. GREEN: **2 passed, zero skips**. The compatibility run of `tests/test_fly_repository_worker.py`, `tests/test_sandbox_worker_lifecycle.py` and `tests/test_sandbox_control_plane.py` passed **140 tests, zero skips**. All controlled siblings and private files were reaped. These checks qualify source behavior and process supervision; Docker is unavailable locally and the full network namespace probe remains denied by the local host. Full isolated-image qualification still requires fresh CI on the final published head.

### Read-only root and device mounts review follow-up

Review of diagnostic commit `d5c1cd290a7b2bb302c6e994414e7f4c736dc9ea` reproduced that Bubblewrap's default root and device tmpfs mounts allowed regular files at `/`, `/work`, `/usr`, `/dev` and `/dev/shm`. These writes bypassed the worker's monitored scratch directory, and the new mandatory root/work assertions would fail after namespace startup was corrected. The reproduction used real filesystem namespaces and inert shell builtins; it omitted the locally blocked network namespace and does not qualify network or full container isolation.

The bounded correction starts from integrated parent `45352ce771bb945e64580736fe325cc6ae5d63a4` on branch `fix/review-fly-readonly-root-20261206`. After creating all paths and binding source, launcher, repository and scratch, the worker remounts `/dev` and `/` read-only. The separate `/tmp` bind remains writable and monitored; ordinary device writes such as `/dev/null` remain functional. No namespace flag, capability, process/resource limit, worker protocol or feature flag changes. The mandatory real image test checks all five denied regular-file paths and both intended write paths.

The original filesystem probe reproduced all five unintended writes. With the correction, both legacy and repository command layouts reject all five while preserving `/tmp` and `/dev/null`. The actual embedded container program compiles. Worker, lifecycle and control-plane regressions passed **140 tests, zero skips, in 39.77 seconds**; all three required-module JUnit gates, syntax and diff checks passed. These checks overlap prior startup coverage. Exact-head hosted image CI remains required.

### Controlled local journey receipt

The [recorded receipt](evidence/fly-local-journey-2026-12-06.json) uses real local storage/database services and the production supervisor with a real Python subprocess. Namespace launch is substituted; the planner and read-only GitHub source are controlled fixtures. There is no hosted isolation or live model claim. The sequence recorded failure, generated an unreviewed repair, verified approval did not change workspace bytes, applied revision 2 and reran. The rerun exited zero and reported one positive test; its stored `test_result_verified` remains false.

| Receipt field | Value |
| --- | --- |
| Proposal/review SHA-256 | `975f3f5148e18f8757cc31e58c3b07d1be63b760e09d34f6a399b8c64417af61` |
| Applied manifest SHA-256 | `6ca0a8c3cac551d4eeafd2630dc991903d5f3a9d5c49fe5d4b0034faa3eb7ee4` |
| Profile / executor | `python_unittest` / `bwrap-python311-unittest-v2` |
| Rerun snapshot SHA-256 | `a637389b219595344de4ece98b35f86abb1c07f8721ec7eb8e00b193408bcee9` |
| Rerun stdout SHA-256 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| Rerun stderr SHA-256 | `781a41c7a21ba9075793a5d89b72a0ad3cf12295a9da365779c22aad79ff5608` |

## Operated prerequisites and rollout

Read-only connected inventory on 6 December 2026 returned:

| Surface | Observed identity/state |
| --- | --- |
| Supabase `shuddho-staging` | PostgreSQL 17.11, schema `shuddho_coworker`, Alembic `0070` |
| Application accounts / Auth users / registered workers | 0 / 0 / 0 |
| Stored objects / public buckets | 0 / 0 |
| Render staging API | Live deployment `dep-dbsbon4r5hns73b3dv9g`, source `0e0b662fad0a02817a79a4514abba8f94e0ad022`, deployed 14 November |
| Returned Render service inventory | Web services only; no persistent staging worker returned |

These identities do not match this candidate or the source schema graph. Hosted owner UI flow, real browser evidence, brokered egress/credential isolation, generated-code execution, trusted skill version/revocation, mixed-worker drain and rollback remain `BLOCKED_OPERATOR`. The next operated step requires Package 02's reviewed runtime identity, matching candidate API and workers, completed schema prerequisite, authorized synthetic owners, protected credentials and approved test policies/budget. No live DDL, deployment, provisioning or provider calls were performed for this task.

The following existing flags remain default-off: `SHUDDHO_FLY_GITHUB_ENABLED`, `SHUDDHO_FLY_CODE_GENERATION_ENABLED`, `SHUDDHO_FLY_REPOSITORY_EXECUTION_ENABLED` and `SHUDDHO_FLY_AUTOMATED_REPAIR_ENABLED`. Turning off execution/repair prevents new work; owner receipt reads and cancellation remain available. Do not hand these flags to Package 05 as activated or hosted-qualified capabilities.

## Completion levels

| Level | Status | Evidence boundary |
| --- | --- | --- |
| Implemented | Private workspace and diagnostic/repair workflow implemented | Strict trusted test-result profile remains incomplete |
| Repository-verified | Pending final exact-head CI/review | Local passing checks are recorded above; inspect PR checks |
| Staging-verified | Blocked | Candidate/schema/worker/owner prerequisites absent |
| Production-qualified | No | Operated release evidence absent |
| Activated | No | Defaults unchanged; no rollout performed |

Next exact action: finish independent source review, publish one draft PR, and inspect the real container and existing required checks on its final head. Keep this outside Package 05's activated pilot scope. Implement a separately reviewed trusted test-result profile, then use Package 02's frozen candidate for the operated checks. Qualify Node/TypeScript separately. Empty source files are currently rejected by snapshot execution/upload preparation; this includes empty `__init__.py` files and is a remaining repository-profile limitation.
