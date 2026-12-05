# Package 05 / Day 8 — preserve original economics evidence

- **Objective and user-visible behavior:** publish the compiled task-economics report once, privately and atomically. Refuse an existing output path before printing a success report, preserving original measurements and previous reports.
- **Dependencies and current evidence:** the existing PA-11 compiler and staging private-evidence writer are present on current main. Package 05 requires immutable first-attempt and release artifacts. Main's application checks pass; governance and merge checks fail. Source work is independent of hosted qualification.
- **Base branch/SHA:** `main`, `6eed8b6206e48e69e6acb2df120baa18dea9e9c2`.
- **Work branch/PR:** `fix/rukh05-economics-write-once`; review publication pending.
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

- **Test counts:** RED: 11 intended failures against unchanged source, 34 deselected, exit 1. GREEN: 45 economics tests passed, zero skips. Downstream: 239 tests passed, zero skips, across economics, observability, scale review, provider-policy compiler and staging evidence. The mandatory JUnit gate for all five modules passed. Module CLI help and `git diff --check` passed. The whole-project Python sweep was started and remains pending at this handoff; it is not claimed as passing.
- **Local evidence:** `/tmp/rukh05-economics-red.log`, `/tmp/rukh05-economics-green.log`, `/tmp/rukh05-economics-downstream.log` and corresponding JUnit XML; pending whole-project output is `/tmp/rukh05-economics-full.log`.
- **Exact-head CI:** pending review publication.
- **Review:** independent review pending.
- **Residual risks:** protected input custody and the trustworthiness of the metering/pricing remain operator responsibilities. Atomic publication cannot recover authentic measurements that were never collected.
- **Next action:** independently review the committed diff, complete final-head CI and record the pending full-suite outcome. Real economics collection remains gated by approved infrastructure, metering, pricing, budgets and independent custody.
