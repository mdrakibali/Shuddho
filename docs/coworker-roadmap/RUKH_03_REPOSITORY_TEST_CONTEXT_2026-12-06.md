# Package 03 repository test context

- Objective and user-visible behavior: explicitly selected Python unittest files retain package-relative imports and repository-relative data reads in the immutable private snapshot.
- Dependency tasks and current evidence: builds on PR #1040's Python-only repository runner and unverified framework reports. Related PRs #1044, #1046 and #1048 address deadlines, image process identity and lifecycle locks; their changes do not implement this context correction.
- Base branch/SHA: `feat/fly-private-workspace-review` at `a5b7c2f85df7284aabdb88ca1c695828b5429abd`; current main at selection was `ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808`.
- Work branch/PR: `fix/rukh-fly-runner-context-20261206`; bounded stacked PR pending publication by the parent task.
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
- External prerequisites: exact published-head CI and independent maintainer review. The base's mandatory real-image run `47561929047`, job `145806093496`, failed before payload execution with Bubblewrap mount `Permission denied`; separate CI policy investigation remains outside this patch. Local Docker is unavailable and this host blocks the full network namespace path.
- Out of scope: Docker/AppArmor policy, namespace startup limits, PostgreSQL lifecycle fixes, trusted evaluators, Node/TypeScript, frontend, new ledgers, deployment or activation.

## Completion evidence

| Level | Status | Exact revision / evidence |
| --- | --- | --- |
| Implemented | Complete | Repository-only cwd and explicit package/cached-origin loading; both controlled image cases record their own snapshot digest. |
| Repository-verified | Local checks passed; exact-head CI pending | Nine focused cases, 149 worker/lifecycle/control-plane cases and 126 mandatory Fly cases passed with zero skips; all required-module gates passed. Suites overlap. |
| Staging-verified | Blocked operator | Read-only refresh at 6 December 2026, 02:06:52–02:08:05 Asia/Dhaka: PostgreSQL 17.11 / schema 0070 versus source 0073; zero accounts, runs, worker instances, claims, Auth users and stored objects; bucket private. Scoped Render inventory has three web services and no background worker; latest API deployment source is `0e0b662fad0a02817a79a4514abba8f94e0ad022`. Public version GET timed out after 20 seconds, so runtime identity remains unverified. |
| Production-qualified | No | No matching operated qualification evidence. |
| Activated | No | No runtime or release authority changed. |

- Test pass/fail/skip counts: Python 3.12.16 locally. Initial standalone probes: two failed, zero skipped. New in-repository RED: five failed, four passed, zero skipped. Focused GREEN: nine passed, zero skipped. Original probes after correction: two passed, zero skipped. Worker/lifecycle/control-plane: 149 passed, zero skipped in 99.17 seconds, with all three required-module gates passing. Exact mandatory Fly coding/admission suite: 126 passed, zero skipped in 124.33 seconds, with all six required-module gates passing. These suites overlap and must not be added into a single total. All three changed Python modules, the actual embedded container program and eight literal Python fixture sources compile; `git diff --check` passes. The mandatory container execution was not run locally because Docker is absent.
- Exact-head CI links: parent failure [run 47561929047 / job 145806093496](https://github.com/rumman52/Shuddho/actions/runs/47561929047/job/145806093496); child CI pending publication.
- Review findings and resolution: parent and independent automated source review found no blocking issue in the bounded source/tests. The parent's evidence request was applied: each new controlled container case records its own snapshot SHA-256 beside its result. Independent maintainer approval remains required.
- Residual risks: arbitrary Python can forge its same-interpreter report; cached-origin checks preserve loader identity, not a trusted test evaluator. Full isolated-container execution has not passed on the base.
- Next exact action: publish the sealed child branch for exact-head CI and independent maintainer review. Hosted work still requires a selected frozen candidate, matching actual API and persistent worker source/build/schema/heartbeat, and approved operator scope.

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
