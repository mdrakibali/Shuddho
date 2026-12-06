# CW-10: reviewed Python stdin/stdout functional cases

Date: 6 December 2026 (Asia/Dhaka). Branch: `feat/rukh-fly-verified-io-20261206`.

## Objective and dependency

Deliver one complete, explicitly selected functional test profile for private Fly work. The authenticated worker supervisor enumerates the reviewed cases, observes each isolated candidate process, and compares exact output bytes. Candidate code does not control the assertions or receipt. This is the smallest complete profile permitted by Package 03B, not qualification of arbitrary Python unittest or Node projects.

This slice builds on draft #1040's pinned read-only GitHub import, immutable private workspace, multi-file diff, separate review/application, existing sandbox budgets and fresh repair flow. It also includes the separately reviewed sandbox lifecycle follow-up. Those prerequisite changes remain distinct reviewable slices. No database table, migration, queue, provider, approval ledger, runtime budget increase or default capability activation is introduced.

## User contract

The UI offers **Python stdin/stdout cases** as an explicit alternative. Select a JSON case file from the same private workspace and review its full content, entrypoint, count and digest before admission. An omitted API profile retains the existing `python_unittest` behavior.

```json
{
  "version": 1,
  "profile": "python_stdio_v1",
  "entrypoint": "main.py",
  "cases": [
    {"id": "english", "stdin": "Hello\n", "expected_stdout": "Hello\n"},
    {"id": "বাংলা", "stdin": "বাংলা\n", "expected_stdout": "বাংলা\n"}
  ]
}
```

The entrypoint must be an existing `.py` file in that exact snapshot. There must be 1–8 uniquely identified cases, additionally bounded by the shared integer CPU allowance. Each stdin and expected stdout is at most 4,096 UTF-8 bytes; IDs are 1–64 Unicode characters without surrounding whitespace or controls. Empty expected stdout is an assertion of exactly zero bytes; zero cases is invalid. Exact keys, bounded JSON depth, duplicate-key rejection and normal private workspace path rules apply. There are no commands, expressions, packages, environment overrides or independent budgets in the case file.

A case passes only when its actual process exits zero and stdout exactly matches the declared UTF-8 bytes. No trimming, newline normalization or language conversion occurs. Bounded stderr remains untrusted diagnostics. Finite reviewed cases establish only those observed input/output assertions; they do not establish general program correctness.

## Identity, authority and replay

Admission pins the full private manifest, document/version identities, selected case path and bytes, canonical plan digest and executor contract in existing Sandbox records. Claim, control and completion repeat current owner, project, immutable source, grant and expiry checks. A changed profile, case file, workspace revision or request body cannot reuse the previous admission identity.

The additive protocol uses source-envelope version 3, receipt version 2 and `bwrap-python311-stdio-v1`. Existing version-2 unittest and direct Python contracts remain supported. New workers advertise the strict optional `repository_executor_contracts` list while retaining the singular legacy field. Server SQL filters unsupported executor contracts **before LIMIT**; an older worker cannot consume a new-profile attempt or starve eligible legacy work behind it.

Completion reconstructs the original case plan from locked, verified source and validates every original case exactly once. The server derives outcomes and counts, checks case/plan/snapshot/attempt identities and bounded observations, and requires:

```text
sum(case.elapsed_ms) <= completion.elapsed_ms <= stored wall limit
```

Only complete validated receipts receive `test_result_verified=true` and `test_evidence_trust=trusted_stdio_supervisor`. That evidence may contain passing or failing functional assertions. The UI displays **Passed** only for a consistent verified positive result. Legacy unittest reports remain **Completed — unverified**; framework output from arbitrary code cannot authenticate itself.

An exact retry after a committed successful completion returns the existing receipt. The normalized body digest, worker identity and attempt remain private in `request_spec` beside source-scrubbing metadata, outside owner DTOs. A different body, worker or attempt is rejected. Replay does not rerun candidate code, renew authority or reread private source. Cancellation, exhaustion and expiry cannot create a success through this replay path.

## Supervisor and isolation boundary

The pure parser and validator are shared by API and worker in `scripts/fly_stdio_profile.py`. The supervisor never imports or evaluates project code. It excludes the selected case file from the candidate mount, keeps the authoritative expectations and final receipt outside the child, and passes only that case's stdin. Expected values are not placed in argv, environment, inherited descriptors or the child launcher. Deliberately hard-coded answers in user source remain a limitation of any finite public case set.

Each case gets a fresh scratch directory and the same immutable candidate snapshot. Input is reopened read-only. stdout and stderr are nonseekable pipes drained by the trusted supervisor, so a child cannot erase an earlier observation with seek or truncate. `close_fds` remains enabled. The entire suite shares one admission, wall deadline, CPU allowance, output allowance and existing memory/disk policy; limits do not reset independently per case. Control and heartbeat checks occur during the run and before later cases. Post-exit inspection also catches a fast scratch overflow.

Private source, scratch and descriptors are cleaned before the worker publishes completion. Failed namespace or launcher setup is not a functional result. Exit 125 is reserved for `sandbox_runner_unavailable`; both legacy and stdio supervisors reject it before receipt publication. Candidate code choosing that exit can deny its own run but cannot create a verified failed suite or repair admission.

The prerequisite container slice supplies the named enforced AppArmor profile, private namespaces, immutable launcher, read-only runtime/root/device mounts, empty candidate `/proc`, inner syscall restrictions and exact image qualification. Local subprocess tests substitute namespace launch and **are not isolation evidence**. The required real container lane and authorized staging readbacks remain separate gates. The API continues to advertise an empty `qualified_test_profiles` list until operated qualification exists.

## Repair and rollback

Repair binds the exact failed execution and current immutable manifest, reconstructs the original case plan after source scrubbing, revalidates its saved profile/attempt/digests, and uses bounded redacted diagnostics as untrusted input. Automatic repair may not edit the selected oracle file. It produces a new inert implementation proposal through the existing model budget and two-attempt chain limit; the user must review and separately apply it. Deliberate human changes to expected outputs form a new manifest and new test identity.

The legacy repair branch must also match the stored legacy Session executor contract; a corrupted new-profile result cannot enter it by relabeling its receipt. No model/provider call was made during local tests; only that external boundary is replaced in API repair fixtures.

Deploy compatible API support before advertising a new worker contract. Rollback requires draining or cancelling new-profile work, preserving terminal history, and restoring the explicitly selected prior API/worker/model policy. No automatic contract downgrade is permitted. Existing local Writing fallbacks, ordinary tool-free chat, source/memory selection and consequential-action approvals are unchanged.

## Reproduction and local verification

Use the repository's existing locked Coworker environment. The development commands used `/workspace/scratch/c4f9dfa351bb/Shuddho/.venv/bin/python`, without changing dependencies or lockfiles.

```bash
python -m pytest tests/test_fly_stdio_profile.py tests/test_fly_repository_worker.py tests/test_sandbox_worker_lifecycle.py -q -rs --junitxml=/tmp/fly-stdio-worker.xml
python -m pytest tests/test_fly_stdio_repository.py tests/test_fly_repository_execution.py -q -rs --junitxml=/tmp/fly-stdio-api.xml
python -m scripts.mandatory_test_gate /tmp/fly-stdio-worker.xml --required-module tests.test_fly_stdio_profile
python -m scripts.mandatory_test_gate /tmp/fly-stdio-api.xml --required-module tests.test_fly_stdio_repository
npm run test --workspace @shuddho/web-editor
npm run build --workspace @shuddho/web-editor
```

The mandatory PostgreSQL module runs against a disposable PostgreSQL 18.6 database in UTC through the existing test URL. Local subprocess and model-boundary substitutions are explicitly labeled in tests. They are not hosted runs or quality/economics measurements.

| Scope | Observed local result |
| --- | --- |
| Initial worker/parser acceptance | 56 RED cases before implementation; later post-exit, nonseekable-output and JSON-depth defects reproduced separately |
| Worker/helper before final container integration | 126 passed, zero skips; includes both reserved-exit-125 cases after 2-case RED |
| Initial real API acceptance | 47 failed / 19 passed before implementation |
| Final API plus existing repair module | 90 passed, zero skips: 73 new-profile cases and 17 legacy cases |
| Broader backend compatibility | 333 passed, zero skips; affected repair module rerun after its final predicate |
| Disposable PostgreSQL lifecycle module | 68 passed, zero skips, PostgreSQL 18.6 / UTC |
| Frontend after independent review | 291 passed, zero skips; TypeScript/Vite production build passed |
| Malformed-result frontend correction | 5 RED cases, then 22 focused GREEN cases; null entries, missing snapshot identities and impossible empty-stream digests rejected |
| Independent worker/backend/frontend review | No unresolved blocker after reproduced corrections; not maintainer approval |

These scopes overlap and must not be summed. Backend source commit `a2b3bfccac87a4265bc0ef0b7a77c6a80af20a9a`, frontend correction `3c408a9d7c7001082484fe82f239a1e74b39b101`, and reserved setup-exit integration `2f9272dd3a0447c33668dbee8e7a56b9ce66e399` identify the locally reviewed stages. The final published head and actual container outputs supersede intermediate local evidence.

## Completion levels

| Level | Status |
| --- | --- |
| Implemented | Source path complete for the constrained profile; final lifecycle and container prerequisites integrated |
| Repository verification | Focused local checks passed; final-head required CI and independent maintainer review pending |
| Staging verification | Not operated; requires the authorized frozen API/worker candidate and synthetic owners |
| Release qualification | Not established; cross-package governance, operated workflows, quality and recovery evidence remain required |
| Activation | No capability/default flag, provider, hosted resource or production activation change |

Arbitrary unittest positive receipts remain unverified and Node/TypeScript execution remains unavailable. Browser and reviewed-skill boundaries retain their existing independent contracts. The package is not declared complete by this source slice.

## Final integrated source and required image fixtures

The final integrated code includes #1040 head `5190fc10e8da1832fb4acdaa08125e7d0cd1c1a9` and the #1051 lifecycle correction. Root independently passed **212 worker/helper/API checks**, zero skips, at merged confinement source `46af4e306cca130e25b8d5c4160312b973b9dc57`; all five module gates passed. The exact final expiry patch then passed **35 targeted claim/API checks** and **three real PostgreSQL expiry/cleanup checks** at `9c01b452e863b73cb9c60eadfd31107d0aed4710`, zero skips. The full lifecycle prerequisite passed 70 PostgreSQL cases. Later integration `305a5bd68cc180f639796bab644cc23694f641b6` changed only the two evidence documents, preserving those source blobs.

The required container module now exercises exact English/Bangla output and case identity, excluded oracle bytes, forged-report rejection, zero cases before launch, a shared output limit, in-flight cancellation and both reserved-125 paths through the real worker image. Original stdout/receipt/snapshot/plan digests, command/actual-launch counts, return codes and cleanup are captured separately in `/tmp/fly-stdio-container-evidence.json`. Both new source modules are mandatory zero-skip CI gates. All embedded candidates compile. The earlier #1040 artifact covers only its existing legacy/direct profile; the subsequent exact #1052 image result is recorded below. Each later source synchronization still requires its own published-head CI. No receipt for the new profile was fabricated locally.

## Lifecycle regression parent synchronization — 6 December 2026

Standard merge on local branch `merge/rukh-fly-stdio-lifecycle-regressions-20261206`: first parent is published #1052 `ee88a884146e13515457f5190b8d0ec0fd38e598` (tree `4a35175d73672612c638b4d3da6f33da19995b54`); second parent is published #1051 `977f38af6ae098d677a60126115b50a01ea9f1e0` (tree `9130024945c5ec87020976a377549f19823a5d8f`). Only `PROGRESS.md` conflicted, and both complete records were retained. The inherited worker/PostgreSQL test modules and lifecycle contract remain byte-identical to #1051. The stdio production implementation, supervisor, frontend, confinement, CI and actual image fixture remain byte-identical to #1052. No new runtime behavior or context correction is included.

The added coverage preserves 22 existing deadline/batch cases and the twelve-way repository/legacy cancellation-expiry matrix, including six legacy cases, no-attempt compatibility and persisted Session cleanup/cancellation assertions. Compatibility against the merged stdio source passed **85 worker tests in 8.53 seconds** and **76 PostgreSQL tests in 11.72 seconds**, with zero failures, errors or skips. Both required-module JUnit gates, test-module compilation and diff checks passed. The database used existing PostgreSQL 18.7 binaries, a disposable loopback cluster and verified UTC timezone; its process and data were removed after execution. Independent automated integration review found no blocker. These are affected-module checks, not a repeat of every prior profile/frontend suite.

The earlier exact #1052 head `ee88a884146e13515457f5190b8d0ec0fd38e598` passed the mandatory real-image step in [run 47566185917 / Coworker job 145818386964](https://github.com/rumman52/Shuddho/actions/runs/47566185917/job/145818386964). Its original artifact `15951414618` records one outer pytest case, zero failures/errors/skips, with eight inherited isolation checks and seven stdio scenarios. The reviewed archive SHA-256 is `286e0f590d1eefebba1aeb3a92476a6b8d15c585aa9a81c0b649c85ac1daef0e`; the original stdio JSON SHA-256 is `3bc2176dc60a53c6e584d37ceadb882e72840afb6b94e762f23e9b16fc96ce49`. That earlier image evidence remains attributed to `ee88a884`; the new merged head still requires its own exact-head CI. The larger earlier Coworker job was still running at this synchronization checkpoint.

Current compatibility evidence: `/workspace/scratch/476122c6c31d/verification/pr1052-parent-synchronization/worker.xml`, `postgres.xml`, matching logs and `mandatory-gates.json`. Reproduce with the existing coworker environment and a dedicated local PostgreSQL URL, using UTC:

```bash
python -m pytest tests/test_fly_repository_worker.py -q -rs --junitxml=/tmp/fly-stdio-parent-worker.xml
TZ=UTC python -m pytest tests/test_coworker_postgres.py -q -rs --junitxml=/tmp/fly-stdio-parent-postgres.xml
python -m scripts.mandatory_test_gate /tmp/fly-stdio-parent-worker.xml --required-module tests.test_fly_repository_worker
python -m scripts.mandatory_test_gate /tmp/fly-stdio-parent-postgres.xml --required-module tests.test_coworker_postgres
```

Independent maintainer review, authorized hosted candidate/API/persistent-worker/schema matching and operated qualification remain required. The API's advertised qualified profiles remain empty, and arbitrary unittest reports remain unverified. No provider call, deployment, hosted mutation, budget increase or activation is part of this merge.
