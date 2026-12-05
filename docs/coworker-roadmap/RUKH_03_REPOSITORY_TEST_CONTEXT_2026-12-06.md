# Package 03 repository test context

## Current context and stdin/stdout integration

The current standard merge starts from published #1050 `698199c7a687793979684ca95107c4a3a591602c` and integrates published #1052 `a1e13d3ef3becfc6313f1f68feb88c19c5e76e99`, including the tested #1051 lifecycle regressions. Local branch: `fix/rukh-fly-stdio-entry-context-20261206`; remote continuation: `fix/rukh-fly-runner-context-20261206`. Publication will retarget existing PR #1050 to #1052's `feat/rukh-fly-verified-io-20261206` branch. Only `PROGRESS.md` conflicted; both complete records were retained.

The inherited repository cwd correction applies to both test profiles: repository code starts at `/repo`, while direct Python retains `/work`. Relative to the parent stdio supervisor, the sole new line inserts `entrypoint.parent` ahead of the existing repository-root import path. This preserves nested sibling imports and root imports without redirecting relative data reads into the script directory. The exact selected entrypoint, argv, `runpy` invocation, oracle separation, comparisons, budgets and cleanup remain unchanged. No public signature, receipt, schema, policy, flag, provider or frontend behavior changes.

Changed paths relative to #1052 are the inherited worker/context tests, `scripts/fly_stdio_profile.py`, `tests/test_fly_stdio_profile.py`, the existing image fixture, this contract and `PROGRESS.md`. The source fixture now follows production `/repo` cwd while retaining a separate scratch `TMPDIR`. Its existing scratch-overrun candidate writes explicitly under `TMPDIR`; the original resource-limit and final synchronous-inspection assertions remain.

### Reproduction, scope and current verification

Before the bootstrap change, the two new supervisor cases reported **one failure and one pass**, zero skips. Ordinary Python executed the nested sibling import successfully; the unchanged bootstrap raised `ModuleNotFoundError: No module named 'helper'`. The repository-root import control passed. After the one-line correction, both cases passed with exact entrypoint/argv, repository data, oracle-exclusion and bilingual-output assertions. Raw root reproduction and readable RED/GREEN logs/JUnit are retained in `/workspace/scratch/476122c6c31d/verification/pr1050-stdio-context-integration/`. These subprocess fixtures substitute namespace launch and do not establish isolation.

The combined actual-image program retains eight isolation cases, both original unittest context cases with their snapshot digests, legacy `/work` behavior and all seven stdio scenarios. The existing positive stdio scenario now selects `src/main.py`, imports `src/helper.py` and reads `data/suffix.txt`. It still expects exactly `hello ✓\n` and `বাংলা ✓\n`, denies selected-oracle access and asserts exact `/repo/src/main.py` argv/file identity. Each scenario's observer and receipt assert that scenario's exact entrypoint. All four positive-case files participate in the existing snapshot construction. Its source-only reconstructed SHA-256 is `41ad82610a9e7c6de8eaffa3e9ca2ca487fd686e09dd7ccfc980b5dc38f8d1e4`; this is not an execution receipt.

Static comparisons preserve all parent worker test functions, including the 22 deadline/batch cases, and the original nine context cases. Lifecycle production and the twelve-way PostgreSQL matrix are byte-identical to the already-tested parent, so its 76-case PostgreSQL module is not rerun. CI, Dockerfile, AppArmor profile, API and frontend source remain byte-identical to #1052. The worker, supervisor, changed test modules, actual embedded image program and new candidate/helper sources compile. Independent automated source/test review found no blocker; this is not independent maintainer approval.

| Completion level | Current evidence |
| --- | --- |
| Implemented | Bounded context integration and one-line nested-entrypoint correction complete. |
| Repository verification | New focused GREEN: two passed, zero skips. The mandatory Fly/stdio scope passed 303 tests in 136.33 seconds with zero failures/errors/skips; all eight required-module gates passed. Combined published-head image and remaining required CI pending. |
| Staging / production qualification | Not operated or established by this slice. Existing frozen-candidate, matching API/persistent-worker source/build/schema/heartbeat and approved operator scope remain required. |
| Activation | No deployment, hosted mutation, runtime authority, budget increase or flag change. Qualified profiles remain empty; unittest reports remain unverified. |

The mandatory report includes 94 repository-worker cases (the inherited 85 plus nine context cases), 71 stdio-profile cases, 73 stdio-repository cases and the existing coding/execution/admission/control checks. The focused run overlaps this report and is not added as separate coverage. Evidence files in the directory above: `stdio-context-red.xml`, `stdio-context-green.xml`, `mandatory-fly-stdio.xml`, matching logs, `mandatory-gates.json` and `static-preservation.json`.

Reproduce using the existing Coworker environment; no dependency installation or PostgreSQL rerun is needed for this bounded slice:

```bash
python -m pytest tests/test_fly_stdio_profile.py -q -rs -k nested_stdio_entrypoint
python -m pytest \
  tests/test_coworker.py::test_provider_capacity_settings_fail_closed \
  tests/test_sandbox_control_plane.py::test_sandbox_worker_command_is_networkless_minimal_and_fail_closed \
  tests/test_fly_repository_coding.py tests/test_fly_repository_execution.py \
  tests/test_fly_repository_worker.py tests/test_sandbox_admission_locking.py \
  tests/test_fly_stdio_profile.py tests/test_fly_stdio_repository.py \
  -q -rs --junitxml=/tmp/fly-context-stdio-required.xml
for module in tests.test_coworker tests.test_sandbox_control_plane tests.test_fly_repository_coding tests.test_fly_repository_execution tests.test_fly_repository_worker tests.test_sandbox_admission_locking tests.test_fly_stdio_profile tests.test_fly_stdio_repository; do
  python -m scripts.mandatory_test_gate /tmp/fly-context-stdio-required.xml --required-module "$module"
done
```

Next: publish this sealed standard merge on existing #1050 with #1052 as its base, then inspect the exact combined-head image and required CI results and obtain independent maintainer approval. Prior successful image results below do not waive that gate.

### Actual prior image evidence and the remaining combined gate

- Context head `698199c7a687793979684ca95107c4a3a591602c`: [run 47566235213 / job 145818561843](https://github.com/rumman52/Shuddho/actions/runs/47566235213/job/145818561843), artifact `15952486009`, archive SHA-256 `5b63d1a89472d445b7a74774456ad3069931823e57744ab59fee8f8415be2c84`. One outer pytest case passed, zero failures/errors/skips, with eight isolation cases, both context cases, legacy `/work`, rejection/cleanup and filter controls. Package/data snapshot digests: `c024dee84c9d2934bb3464864badfb0ce53baf0166598bd10acdcb9f5ccd5cc7` and `8c4e65513c545fe59647b2f085f8574522a5fc439bd21027eabfbd797a913e02`.
- Original stdio head `ee88a884146e13515457f5190b8d0ec0fd38e598`: [run 47566185917 / job 145818386964](https://github.com/rumman52/Shuddho/actions/runs/47566185917/job/145818386964), artifact `15951414618`, archive SHA-256 `286e0f590d1eefebba1aeb3a92476a6b8d15c585aa9a81c0b649c85ac1daef0e`. One outer pytest case passed, zero failures/errors/skips, with eight isolation cases and seven stdio scenarios. Original stdio JSON SHA-256: `3bc2176dc60a53c6e584d37ceadb882e72840afb6b94e762f23e9b16fc96ce49`.

Those artifacts establish their exact earlier controlled-image assertions. Neither executes the new combined fixture or establishes a full-workflow pass, arbitrary project test authenticity, hosted qualification or activation. No actual image result for `a1e13d3e` is claimed here. The new published head must execute the unchanged mandatory container lane and its zero-skip gate. Local Docker is unavailable; compilation and substituted subprocess fixtures cannot replace that gate.

## Historical unittest context contract and evidence

The following records preserve the original context implementation and its earlier #1040 synchronization. Current integration scope and completion status are recorded above.

- Objective and user-visible behavior: explicitly selected Python unittest files retain package-relative imports and repository-relative data reads in the immutable private snapshot.
- Dependency tasks and current evidence: builds on PR #1040's Python-only repository runner and unverified framework reports. Related PRs #1044, #1046 and #1048 address deadlines, image process identity and lifecycle locks; their changes do not implement this context correction.
- Base branch/SHA: originally `feat/fly-private-workspace-review` at `a5b7c2f85df7284aabdb88ca1c695828b5429abd`; current main at selection was `ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808`. The current standard merge starts from published child `f8afc0044b83e5c80d3f3d9cafc4251b61d5aec0` and integrates current parent `5190fc10e8da1832fb4acdaa08125e7d0cd1c1a9`.
- Work branch/PR: `fix/rukh-fly-runner-context-20261206`, [PR #1050](https://github.com/rumman52/Shuddho/pull/1050), stacked on #1040.
- Existing interfaces to reuse: `build_bwrap_command`, `repository_harness`, immutable snapshot decoding, the worker-owned launcher, existing completion DTO and untrusted framework receipt.
- Exact files to create/modify: `scripts/sandbox_worker.py`, `tests/test_fly_repository_worker.py`, `tests/test_fly_repository_container.py`, this contract and `PROGRESS.md`.
- New interface signatures / schema and compatibility: no public signature, schema or receipt changes. Repository tests use `/repo` as cwd; direct Python keeps `/work`. Preserve explicit file selection and nonpackage filenames containing spaces, hyphens or extra dots. Reuse only cached selected modules and parent packages whose origins match the selected snapshot paths; reject foreign cached origins.
- Acceptance scenarios and assertions: a nested package relative import and a repository-relative data read both pass one controlled case; a foreign cached selected module or parent fails before the selected body; legitimate matching cached imports execute once; an unselected module is not discovered; direct Python retains its original cwd. Extend the mandatory real-image fixture with both context cases.
- Reproduction / initial failure: on the exact base, two controlled source probes pass ordinary `unittest discover` but fail the production harness: package import raises `ImportError` before discovery; repository-relative read raises `FileNotFoundError`. The two probes failed with zero skips. The nine in-repository regression cases then reproduced five failures with four compatibility cases passing. Source probes replace namespace launch and are not isolation evidence.
- Expected failure outcomes: origin conflicts, import exceptions, real test failures, zero tests, timeout and cancellation retain existing failure/cleanup behavior; framework diagnostics remain unverified.
- Tests and required CI commands: focused new behavioral tests, the worker/lifecycle/control-plane suites and their zero-skip JUnit gates; syntax checks for the worker and actual embedded container program. The real-image test must execute in its existing mandatory CI lane.
- Secrets / owner / grant / approval / egress boundaries: no owner, source approval, network, mount authority or credential changes. Preserve read-only repository/root/device mounts, isolated namespaces, cleared environment and writable monitored `/tmp` only.
- Budget / timeout / cancellation / revocation behavior: preserve all existing limits, the inner hard NPROC limit of one, supervisor control polling, cleanup and repair budgets.
- Default-off gate and rollback: no flag changes; revert this bounded source commit to restore earlier context behavior. No test profile becomes qualified.
- External prerequisites: exact published merged-head CI and independent maintainer review. Parent `5190fc10e8da1832fb4acdaa08125e7d0cd1c1a9` passed the mandatory real-image step in run `47565461338`, job `145816135206`; the merged image fixture adds two context cases that still require their own execution. Local Docker is unavailable and this host blocks the full network namespace path.
- Out of scope: Docker/AppArmor policy, namespace startup limits, PostgreSQL lifecycle fixes, trusted evaluators, Node/TypeScript, frontend, new ledgers, deployment or activation.

## Completion evidence

| Level | Status | Exact revision / evidence |
| --- | --- | --- |
| Implemented | Complete | Repository-only cwd and explicit package/cached-origin loading; both controlled image cases record their own snapshot digest. |
| Repository-verified | Local checks passed; exact merged-head CI pending | Current merged source: nine focused cases and 137 mandatory Fly cases passed with zero skips; all six required-module gates passed. Original context source also passed 149 worker/lifecycle/control-plane cases and 126 mandatory Fly cases. Suites overlap. |
| Staging-verified | Blocked operator | Read-only refresh at 6 December 2026, 02:06:52–02:08:05 Asia/Dhaka: PostgreSQL 17.11 / schema 0070 versus source 0073; zero accounts, runs, worker instances, claims, Auth users and stored objects; bucket private. Scoped Render inventory has three web services and no background worker; latest API deployment source is `0e0b662fad0a02817a79a4514abba8f94e0ad022`. Public version GET timed out after 20 seconds, so runtime identity remains unverified. |
| Production-qualified | No | No matching operated qualification evidence. |
| Activated | No | No runtime or release authority changed. |

- Test pass/fail/skip counts: Python 3.12.16 locally. Initial standalone probes: two failed, zero skipped. New in-repository RED: five failed, four passed, zero skipped. Original focused GREEN: nine passed, zero skipped. Original probes after correction: two passed, zero skipped. Original worker/lifecycle/control-plane: 149 passed, zero skipped in 99.17 seconds, with all three required-module gates passing. Original mandatory Fly coding/admission suite: 126 passed, zero skipped in 124.33 seconds, with all six required-module gates passing. After parent synchronization: nine focused cases passed in 4.17 seconds and 137 mandatory Fly cases passed in 92.13 seconds, both with zero skips; all six required-module gates passed. These suites overlap and must not be added into a single total. The merged worker, both test modules, actual embedded container program and new context fixture sources compile; `git diff --check` passes. The mandatory container execution was not run locally because Docker is absent.
- Exact-head CI links: parent image success [run 47565461338 / job 145816135206](https://github.com/rumman52/Shuddho/actions/runs/47565461338/job/145816135206); merged child CI pending publication. The earlier base's [run 47561929047 / job 145806093496](https://github.com/rumman52/Shuddho/actions/runs/47561929047/job/145806093496) failed before payload execution with Bubblewrap mount `Permission denied` and is retained only as historical evidence.
- Review findings and resolution: parent and independent automated source review found no blocking issue in the original correction or current integration. The current review verified byte-identical parent confinement controls and unchanged original context harness/regressions. Each new controlled container case retains its own snapshot SHA-256 beside its result. Independent maintainer approval remains required.
- Residual risks: arbitrary Python can forge its same-interpreter report; cached-origin checks preserve loader identity, not a trusted test evaluator. The parent image pass does not execute the two newly added context cases; the merged expanded fixture requires exact-head CI.
- Next exact action: publish the sealed merge to #1050 for exact-head CI and independent maintainer review. Hosted work still requires a selected frozen candidate, matching actual API and persistent worker source/build/schema/heartbeat, and approved operator scope.

### Current parent integration

The only merge conflict was the inline image fixture's result block: retain the parent's eight isolation cases and append the two context results with their snapshot digests. Preserve the legacy `/work` assertion. The CI workflow, Dockerfile, AppArmor profile, isolation contract and immutable inner launcher are byte-identical to parent `5190fc10e8da1832fb4acdaa08125e7d0cd1c1a9`; only the existing repository cwd and package-loading correction differs in worker behavior. No #1049 alternative prototype or policy change is included.

Merged code blob identities: `scripts/sandbox_worker.py` = `6e3ee88ae44cae5a397ba4a5d595b4853dc6ac8e`; `tests/test_fly_repository_worker.py` = `3b2dd6040ed452d410ad2c13afcb42b495beaad9`; `tests/test_fly_repository_container.py` = `26b4b3e3bea6068a12204e2622f0e01f4cde7449`.

Parent image artifact `15951403817` (archive SHA-256 `ebb73712e23cd994c08e3103c9e0af3150280b491e7a7bf5cb425a0475b18b14`) records one mandatory pytest case, zero failures/errors/skips, at 6 December 2026, 02:28:03 Asia/Dhaka. Its controlled report records eight isolation cases passing under UID/GID 65532 and `shuddho-sandbox-worker (enforce)`, failing/zero-test rejection, timeout rejection, cleanup, legacy Python, filter persistence after exec and failed-filter-setup rejection. The bounded denial log is empty; no audit event is claimed. This is controlled parent-image evidence, not verification of arbitrary project test reports or hosted qualification. The larger Coworker job was still running at the synchronization checkpoint.

### Reproducible validation commands

Run with the repository's coworker-extra environment:

```bash
python -m pytest tests/test_fly_repository_worker.py -q -rs \
  -k 'preserves_file_context or foreign_cached_origins or matching_cached_package or arbitrary_names or keeps_work_directory'
python -m pytest tests/test_fly_repository_worker.py tests/test_sandbox_worker_lifecycle.py \
  tests/test_sandbox_control_plane.py -q -rs --junitxml=/tmp/fly-context-worker.xml
for module in tests.test_fly_repository_worker tests.test_sandbox_worker_lifecycle tests.test_sandbox_control_plane; do
  python -m scripts.mandatory_test_gate /tmp/fly-context-worker.xml --required-module "$module"
done
python -m pytest \
  tests/test_coworker.py::test_provider_capacity_settings_fail_closed \
  tests/test_sandbox_control_plane.py::test_sandbox_worker_command_is_networkless_minimal_and_fail_closed \
  tests/test_fly_repository_coding.py tests/test_fly_repository_execution.py \
  tests/test_fly_repository_worker.py tests/test_sandbox_admission_locking.py \
  -q -rs --junitxml=/tmp/fly-context-required.xml
for module in tests.test_coworker tests.test_sandbox_control_plane tests.test_fly_repository_coding tests.test_fly_repository_execution tests.test_fly_repository_worker tests.test_sandbox_admission_locking; do
  python -m scripts.mandatory_test_gate /tmp/fly-context-required.xml --required-module "$module"
done
```

The existing CI image lane remains mandatory and unchanged in authority. It runs `tests/test_fly_repository_container.py` with `SHUDDHO_REQUIRE_FLY_WORKER_ISOLATION=true`, its reviewed worker image and the required-module gate. Compilation and local subprocess fixtures do not replace that execution.
