# PA-10 deadline/proactive completion-notification evidence

- **Objective:** Let the existing scheduled-profile verifier recognize the actual producer's start/completion pair for deadline and goal-driven runs, while rejecting duplicates and mismatched identities before writing an acceptance receipt.
- **Base:** `main` `6eed8b6206e48e69e6acb2df120baa18dea9e9c2`.
- **Branch:** `fix/package04-profile-notification-evidence`; no published PR at task creation.
- **Dependency evidence:** The exact-base CI transaction and automation checks passed. The staging database remains revision `0070`, with no synthetic users, registered workers, automations or occurrences in the read-only 6 December inventory. Hosted qualification remains blocked.
- **Existing interfaces:** `AutomationRepository.notify_run_completed`, the notification inbox, owner-scoped automation history, and `scripts.staging_pa10_scheduled_profile.verify`.
- **Defect:** Non-briefing starts occupy the unique occurrence notification binding. Their completion notices intentionally have `occurrence_id = None` and a UUID5 derived from profile, occurrence and run. The verifier filters every notice by occurrence ID before looking for the completion, so a valid persisted pair cannot pass.
- **Files:** `scripts/staging_pa10_scheduled_profile.py`, `tests/test_staging_pa10_scheduled_profile.py`, this contract, and `PROGRESS.md`.
- **Compatibility:** Preserve daily/weekly briefing correlation, existing receipt schemas, source producer behavior, and all approval, scheduler and notification authorities.
- **Acceptance:** Full `verify` execution with owner-scoped HTTP response fixtures matching the producer's inbox shape accepts one start plus the exact deterministic completion. It excludes prepared baseline IDs and unrelated automations; rejects missing, duplicate, extra, wrongly linked or differently bound notices; and writes no evidence on rejection.
- **Initial verification:** Full collector module RED: 8 failed / 128 passed / zero skips. Six failures reproduced rejection of valid producer-shaped pairs; two exposed acceptance of completion records with the wrong occurrence binding. Initial GREEN: 136 passed / zero skips.
- **Review correction:** Independent source review found that a substituted prepared `briefing` profile could route a deadline/proactive case through the single-notice branch. Two additional full-verifier regressions failed before moving profile parity validation ahead of both branches. Prepared profile, canonical scenario and notification binding must now agree.
- **Adjacent producer verification:** The initial collector plus two-day, proactive-read and automation suite passed 474 tests with zero skips/failures/errors, including all 79 unchanged automation producer tests. That process started before the final parity guard. The final collector contracts were then independently rerun: 138 scheduled-profile, 252 two-day and seven proactive-read tests, 397 total. Required-module JUnit checks passed for all four modules across those runs.
- **Independent re-review:** The reviewer confirmed the guard precedes both branches and reran both profile-substitution cases: two passed. No remaining blocking source findings were reported. This agent review is not independent maintainer approval on GitHub.
- **Boundaries:** Synthetic local HTTP fixtures only. No live schedule, model/provider call, credential, schema, deployment, production flag or external action change.
- **Rollback:** Revert the bounded collector change; no data migration required.

## Completion evidence

| Level | Status | Evidence |
| --- | --- | --- |
| Implemented | Yes, source-only | Exact completion UUID, null occurrence and distinct start binding; exact two-notice count; prepared profile parity |
| Repository-verified | Local contracts passed; published exact-head CI pending | 397 final collector/two-day/proactive-read tests, zero skips/failures/errors; mandatory required-module checks passed |
| Staging-verified | BLOCKED_OPERATOR | Approved frozen deployment, schema parity, worker and synthetic owners required |
| Production-qualified | No | Hosted/provider and release requirements outstanding |
| Activated | No | No capability changes |

The source test evidence cannot establish natural Temporal firing, provider delivery, usefulness or production readiness.

## Local verification

```bash
uv sync --locked --extra coworker
uv run --locked --extra coworker pytest -q -rs --tb=short \
  tests/test_staging_pa10_scheduled_profile.py \
  tests/test_staging_day7_two_day_gate.py \
  tests/test_staging_proactive_read_event.py \
  --junitxml=/tmp/package04-profile-notification-final-contracts.xml
uv run --locked --extra coworker python -m scripts.mandatory_test_gate \
  /tmp/package04-profile-notification-final-contracts.xml \
  --required-module tests.test_staging_pa10_scheduled_profile
uv run --locked --extra coworker python -m scripts.mandatory_test_gate \
  /tmp/package04-profile-notification-final-contracts.xml \
  --required-module tests.test_staging_day7_two_day_gate
uv run --locked --extra coworker python -m scripts.mandatory_test_gate \
  /tmp/package04-profile-notification-final-contracts.xml \
  --required-module tests.test_staging_proactive_read_event
uv run --locked --extra coworker python -m scripts.staging_pa10_scheduled_profile --help
git diff --check
```

The collector change preserves receipt schema v1 for deadline/proactive, v2 for weekly briefing and v4 for daily briefing. Existing baseline notice IDs and other automations remain excluded. Additional notices for the same controlled automation block acceptance. Tests retain Bangla (`bn`) output-language evidence.

Next: publish this bounded change after final review, inspect exact-final-revision mandatory CI, and retain hosted `BLOCKED_OPERATOR` until the approved deployment and natural schedule observations exist.

## PR review and current-main conflict resolution — 6 December 2026

Current-main conflict review on 6 December: merge `ae31abda84f08293773bb78d9dea4cfad8122def` into this PR without rewriting its existing history. The only conflict was the prepended progress log; both the PR record and all incoming WP03 records are retained. Application and regression-test blobs match the pre-merge PR. Fresh merged-tree verification: 397 scheduled-profile, two-day-gate and proactive-read tests passed with zero skips, failures or errors. Hosted checks must run on the new published head; independent maintainer approval remains required.
