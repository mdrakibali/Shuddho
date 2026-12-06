# Package 05 / Day 8 — preserve original economics evidence

- **Objective and user-visible behavior:** publish the compiled task-economics report once, privately and atomically. Refuse an existing output path before printing a success report, preserving original measurements and previous reports.
- **Dependencies and initial evidence:** the existing PA-11 compiler and staging private-evidence writer are present on the original base. Package 05 requires immutable first-attempt and release artifacts. At that base, main's application checks passed and governance/merge checks failed. Source work is independent of hosted qualification.
- **Original base branch/SHA:** `main`, `6eed8b6206e48e69e6acb2df120baa18dea9e9c2`.
- **Prior integration:** normal merge of main `ae31abda84f08293773bb78d9dea4cfad8122def` into published branch head `3e8c7bd3559a7e15d84b8856453131a674ac7e52`.
- **Current integration:** normal merge of main `ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808` into published branch head `0262e8aa8ec34cf5ae4b064c7999aeb41c573201`. Preserve all incoming progress entries and prior integration history; the economics implementation/tests and shared writer remain unchanged.
- **Work branch/PR:** `fix/rukh05-economics-write-once`; existing draft PR requires checks and review on its synchronized head.
- **Existing interfaces to reuse:** `compile_task_economics_evidence()` and `scripts.staging_release_evidence.write_private_bytes()`.
- **Files:** `scripts/task_economics_evidence.py`, `tests/test_task_economics_evidence.py`, `docs/PA11_TASK_ECONOMICS_EVIDENCE.md`, this contract and `PROGRESS.md`.
- **Schema and compatibility:** preserve schema v1, compiled values, UTF-8 JSON serialization, input validation and success stdout. An existing output now fails instead of being overwritten. The operator supplies a trusted existing parent directory.
- **Acceptance:** ordinary output is a complete private file; reusing any input path, an existing report, or a symlink/hardlink alias preserves existing bytes and fails; failed publication exposes no partial report or success stdout. Reruns use distinct output paths.
- **Reproduction:** the original CLI's `Path.write_text()` replaces its `--samples` input when both arguments name the same path. The printed report says `PASS` but its recorded samples digest no longer matches the overwritten input. It also replaces earlier reports and follows output symlinks.
- **Expected failures:** controlled CLI errors for an existing destination or a filesystem publication failure. Preserve any complete file published before a later directory-sync failure; the operator must reconcile it and use a new path, never overwrite it.
- **Tests:** run the focused CLI regressions before the fix, then the complete economics, observability and scale-review suites. Run `git diff --check`, module CLI help and applicable exact-head CI. Preserve RED/GREEN logs and report skipped/unavailable checks.
- **Secrets and authority:** use synthetic local fixtures only. Keep the existing credential, owner, privacy and egress boundaries; do not collect real provider or customer data.
- **Budgets, timeouts and cancellation:** unchanged; this patch publishes local evidence only.
- **Default-off and rollback:** no flag or capability activation. Revert this bounded source/test change if necessary; already published evidence remains immutable.
- **External prerequisites:** independent review and final-head CI; approved hosted rollout, price/budget inputs, genuine metering and independent receipt custody for operated economics qualification.
- **Out of scope:** shared writer changes, pricing or acceptance thresholds, report schema changes, billing, provider calls, telemetry, staging/production mutations and pilot admission.

## Completion evidence

| Level | Status | Exact revision / evidence |
| --- | --- | --- |
| Implemented | Yes, source only | Regression-first change in `fix/rukh05-economics-write-once` |
| Repository-verified | Local focused checks pass; final-head CI pending | 45 economics tests and 239 downstream tests, zero skips |
| Staging-verified | Blocked operator | No approved live economics collection in this source task |
| Production-qualified | No | Independent release evidence remains required |
| Activated | No | No capability or cohort changed |

- **Test counts:** RED: 11 intended failures against unchanged source, 34 deselected, exit 1. GREEN: 45 economics tests passed, zero skips. Downstream: 239 tests passed, zero skips, across economics, observability, scale review, provider-policy compiler and staging evidence. The mandatory JUnit gate for all five modules passed. Module CLI help and `git diff --check` passed. The supplemental whole-project local sweep was interrupted at 19% (exit 130); 1,411 pass markers and no failure/error/skip markers were observed, but no final summary or JUnit was generated. This is not a full-suite pass.
- **Local evidence:** `/tmp/rukh05-economics-red.log`, `/tmp/rukh05-economics-green.log`, `/tmp/rukh05-economics-downstream.log` and corresponding JUnit XML; interrupted sweep log `/tmp/rukh05-economics-full.log` and summary `/tmp/rukh05-economics-full-interrupted.json`.
- **Prior integration verification:** after merging exact main `ae31abda`, the focused 45-test and downstream 239-test groups passed again with zero skips. The five-module mandatory gate and diff check passed. Logs and JUnit: `/tmp/rukh05-economics-merged-focused.{log,xml}` and `/tmp/rukh05-economics-merged-downstream.{log,xml}`.
- **Current integration verification:** after merging exact main `ac9d7b0d`, the focused 45-test and downstream 239-test groups passed with zero skips. The five-module mandatory gate and diff check passed. Logs and JUnit: `/tmp/rukh05-economics-ac9-focused.{log,xml}` and `/tmp/rukh05-economics-ac9-downstream.{log,xml}`.
- **Exact-head CI:** synchronized-head results pending publication.
- **Review:** independent synchronized-head review pending.
- **Residual risks:** protected input custody and the trustworthiness of the metering/pricing remain operator responsibilities. Atomic publication cannot recover authentic measurements that were never collected.
- **Next action:** independently review the synchronized diff and complete final-head CI. Real economics collection remains gated by approved infrastructure, metering, pricing, budgets and independent custody.
