# Package 03 — integrate reviewed Fly source and verify the complete boundary

- **Objective:** Carry the existing pinned import, private exact source versions,
  immutable review, separate apply, selected tests and fresh repair through one
  reviewable source head, preserving each independently reviewed correction.
- **Base:** #1054 `05b18a14b03a569c7b6d872a15f695b1538e275d`, tree
  `5e7b650f1080dc955ed8dafd3ccee11ee90fa583`, based on #1052
  `a1e13d3ef3becfc6313f1f68feb88c19c5e76e99` and #1051 lifecycle.
- **Work branch:** `integrate/rukh-fly-qualified-source-20261206`. Exact published
  head and required CI belong in the draft PR, not in an inferred release ID.
- **Selected existing corrections:** #1050 context at
  `323e1a28f6bb79bf40dd5106081155cec8c1e37f`; its child #1041 import/sync guards at
  `be703db46be238f396c685e1615deab425f99dad`; #1055 host attestation at
  `0ec481b685cc1148b19af5ebef7547a18e9eb6d8`; the independently reviewed stdio
  identity/finality and UI follow-up is #1056 at
  `8bd9e9118887a9365299238c5e7a4c414e0aaa29`, tree
  `dbf896a34fe2e608fbfb9ba04c3f321eb33047bf`, byte-identical to locally merged
  `78935bc13b5c7dfd432adc5f9a501fd2c83f51e4`.
- **Existing interfaces:** PostgreSQL SandboxSession/Execution, private document
  versions and manifests, Fly proposals/reviews/applications, existing worker
  protocol and budgets, `python_unittest` and `python_stdio_v1`. No additional
  orchestrator, run ledger, schema, provider registration or test ABI.
- **Scope:** Standard merges and the minimum resolution needed to retain the
  complete controlled image qualifier when it moves into a fixed root-owned
  script. Keep all original source contracts and progress records.
- **Acceptance:** Empty package files remain exact zero bytes; selected package
  and nested entrypoint imports work; both profiles use repository cwd; old
  direct Python keeps `/work`; stale owner/project/editor/case callbacks cannot
  admit obsolete work; same uncertain binding reuses its request key; result
  identity and private cleanup survive cancellation/replay. Preserve eight
  isolation checks, repository-context cases, original bilingual functional
  bytes, oracle exclusion, zero-case rejection, shared budgets and launch-failure
  rejection in the actual image.
- **Initial gap:** These already-reviewed fixes reside on separate PR heads;
  none of their earlier CI runs proves the combined source. The host extraction
  also predates the latest context fixture and must retain those cases when
  combined. Parent failures and corrections stay in their own task contracts.
- **Expected failure:** Malformed or stale input, no tests, unsupported worker,
  revoked/expired authority, reserved launcher failure, mismatched raw policy,
  uncertain container cleanup and lost responses remain closed or reconciled.
- **Verification:** Run the existing relevant Fly/stdio/host modules with their
  mandatory zero-skip gates, actual React suite and production build; compile
  and compare the fixed qualifier; run required GitHub CI and inspect original
  image/attestation/cleanup outputs on the final head. Use the existing
  PostgreSQL lifecycle lane. Do not label local namespace substitution isolation.
- **Authority and bounds:** GitHub imports stay read-only. Keep owner/version/
  grant checks, exact review/application, worker authentication, no network,
  read-only source/root, UID/GID 65532, no-new-privileges, cap drop, single enforced
  AppArmor policy and irreversible payload seccomp. Trusted setup inherits the
  host NPROC bound under container pids 64; payload hard NPROC is 1. No new host
  permission, global policy mutation, paid provider action or deployment.
- **Default and rollback:** Capability defaults and qualified-profile list are
  unchanged. Revert the integration source to its reviewed parent; stored
  histories and private versions are not rewritten. Preserve the explicit model
  adapter rollback and local Writing fallback.
- **External prerequisites:** Independent maintainer approval and governance
  configuration; authorized isolated host/frozen API/persistent-worker identity;
  matching schema/build/provider/model/queue/flags; operated and human release
  evidence. This source integration does not provide those approvals.
- **Out of scope:** Production activation, staging restore, provider writes,
  telemetry activation, paid inference, protected blind holdout judgments and
  natural scheduled observations.

## Completion evidence

| Level | Status | Exact evidence |
| --- | --- | --- |
| Implemented | Selected source merged | Selected source identities above |
| Repository-verified | Combined local checks passed; published-head CI pending | 316 mandatory Fly cases/eight gates, 342 frontend cases and build |
| Staging-verified | No | Approved matching hosted candidate is absent |
| Production-qualified | No | Existing canonical source decision remains NO-GO |
| Activated | No | No capability/cohort activation is authorized or performed |

The exact local check results follow. Final published-head CI and maintainer
review remain separate and must be read from the PR. Do not add overlapping
parent counts or reuse an earlier image receipt as final-head evidence.

## Independent integration review before the combined checks

The host/context intermediate head `843af3eaf09cea9ddb7c3edd5e9633fecb30911d`,
tree `0d8ea6f059c4e503aa44a00c7049539b477d85c3`, received independent read-only
review with no blocking finding. The reviewer passed 54 host tests with zero
skips and the required-module gate; reviewed hashes were unchanged. Docker,
workflow, policy, loader, fixed entry and host test bytes equal #1055. The fixed
qualifier's executable AST equals the latest #1050/#1041 embedded program,
except the existing package-positive fixture now uses an actual zero-byte
`tests/__init__.py`. All eight isolation, seven stdio and two context cases
remain; the outer test explicitly requires both context receipts and nested
`src/main.py`. This is source review, not a new image run.

The stdio backend follow-up separately passed the root's nine actual API and
child-process regressions with both module gates, unchanged reviewed hashes and
no blocking source finding. The independent UI review caught and reproduced
two incorrect response assumptions: execution DTOs have no session ID, and an
omitted proposal may be inferred by the server. Both were corrected against the
real API; a reserved-exit125 UI labeling case was also corrected. Its final
independent React/client run passed 85 cases with no skips. Parent task
contracts retain the broader RED/GREEN and build evidence. These overlapping
scopes are not a combined qualification count.

## Final local source verification

Immutable integration `ce9da42eb0ef645c80f2cea9f0d3bf65dd7c9c9f`, tree
`98a30cd46ca16d0db944544fe816724c7b85f9e1`, passed the exact mandatory CI Fly
source scope: **316 passed, zero failures/errors/skips, 100.97 seconds**. All
**eight** required-module gates passed. Full web-editor tests: **342 passed**,
zero failures/cancellations/skips, 6.76 seconds. TypeScript/Vite production
build passed in 2.13 seconds. The subsequent evidence update changes only these
task documents and PROGRESS; executable and test bytes remain unchanged.

```bash
uv run --locked --extra coworker python -m pytest \
  tests/test_coworker.py::test_provider_capacity_settings_fail_closed \
  tests/test_sandbox_control_plane.py::test_sandbox_worker_command_is_networkless_minimal_and_fail_closed \
  tests/test_fly_repository_coding.py tests/test_fly_repository_execution.py \
  tests/test_fly_repository_worker.py tests/test_fly_stdio_profile.py \
  tests/test_fly_stdio_repository.py tests/test_sandbox_admission_locking.py \
  -q -rs --tb=short --junitxml=/tmp/master-fly-final-contracts.xml
npm run test --workspace=@shuddho/web-editor
npm run build --workspace=@shuddho/web-editor
```

Run `python -m scripts.mandatory_test_gate` on that report separately for every
collected module using `--required-module`. Exact logs:
`/tmp/master-fly-final-contracts.{xml,log}`,
`/tmp/master-fly-final-frontend.log`, and `/tmp/master-fly-final-build.log`.
The source/qualifier proof is `/tmp/master-fly-integrated-qualifier-source.json`;
independent host source/AST evidence is
`/tmp/master-fly-host-integration-review-source.json` and its matching JUnit.
No mandatory local test was skipped. Docker/kernel execution is not available
in this local namespace; the existing mandatory GitHub image lane must run the
combined fixture. A CI failure is to be diagnosed, not waived or counted as
passing. PostgreSQL 17/18, old-history replay, worker drain, rollback and the
broader mandatory Coworker contracts run through the unchanged required CI.

The first unresolved release prerequisite remains the approved governance App
configuration and current-head independent maintainer review. Authorized
isolated restore/freeze, matched API/persistent-worker/schema readbacks,
original operated/scheduled evidence and protected human evaluations remain
outside this source pass. The canonical Day 10 decision is not upgraded.
