# WP03 Task D — source expiry and invalidation fence

- **Objective and user-visible behavior:** An expired uploaded source cannot be downloaded, admitted to a new task, used by an active worker, or accepted at final artifact publication. Revoked/deleted pinned sources fail closed. A rejected finalization creates no artifact row and does not transition the task to a success state.
- **Dependency tasks and current evidence:** WP03 Task B restore operator runbook is in merged PR #999. Test-only source-lifecycle coverage from PR #1005 is merged. This task continues that exact Coworker document/task path; it does not replace the separate hosted restore/operator gates.
- **Base branch/SHA:** `main` at `22955382227a92abddd26a66a4983c35ea021d87`.
- **Work branch/PR:** `fix/wp03-active-source-expiry-fence-v2-20261201`, [draft PR #1008](https://github.com/rumman52/Shuddho/pull/1008).
- **Existing interfaces to reuse:** `DocumentVersion.expires_at`, `DocumentVersion.state`, `Document.deleted`, immutable `Task.input_versions`; repository methods `get_upload`, `finish_upload`, `create_task`, `worker_task`, and `complete`.
- **Exact files to create/modify:** `services/coworker/repository.py`; `tests/test_staging_day2_execution.py`; `docs/coworker-roadmap/DAY2_EXECUTION_CONTRACT_2026-11-12.md`; `docs/coworker-roadmap/PROGRESS.md`; this task contract.
- **New interface signatures / schema and compatibility:** No schema or migration changes. A private repository helper revalidates exact task-pinned source versions. Existing task payloads, API shapes, idempotency fingerprints and terminal-task history semantics remain unchanged.
- **Acceptance scenarios and assertions:** (1) expired uploaded content read returns HTTP 410 / `upload_expired`; (2) expired source admission returns `source_expired`; (3) worker use after admission rejects an expired exact version; (4) finalization revalidates after the worker snapshot for expiry, revocation and deletion; (5) invalidated finalization inserts no Artifact and leaves the task nonterminal. Existing owner scoping and active-task delete guard remain intact.
- **Reproduction / initial failure:** Test-first commit `301f9be46cd1b67b0e93ae37111bdbcc7f33e0bc`. [RED run #46680834394](https://github.com/rumman52/Shuddho/actions/runs/46680834394), mandatory Day 2 suite: 5 failed / 598 passed. The five failures were the intended expiry-read/admission, worker-after-expiry, and three finalization invalidation cases.
- **Expected failure outcomes:** Upload read/completion: `upload_expired` (410); expired admission/worker/finalization: `source_expired` (409); revoked/deleted source: `not_found`; no artifact row or terminal-success transition on finalization failure.
- **Tests and required CI commands:** `uv run --extra coworker pytest tests/test_staging_day2_execution.py -q -rs`; repository mandatory Day 2 CI also runs acceptance, backup/restore, preseed, archive attestation, release-build identity, object backup and evidence tests. Exact-head [run #46682542312](https://github.com/rumman52/Shuddho/actions/runs/46682542312): Day 2 603 passed / zero skips; Day 6 export-manifest 85 passed / zero skips; PostgreSQL 18, browser and frontend jobs passed. Full general Python suite remains blocked by the unrelated base-main Ruke pilot evaluation failure described below.
- **Secrets / owner / grant / approval / egress boundaries:** Source reads remain owner-scoped and pinned to exact immutable DocumentVersion IDs. No secret, grant, owner, endpoint, egress or provider authority was added. No hosted source or credential was used.
- **Budget / timeout / cancellation / revocation behavior:** Expiry is evaluated at `expires_at <= utcnow()`. Expired, revoked and deleted sources fail closed; do not extend expiry, silently select a newer version or reuse extracted text to rescue a task. The public delete endpoint continues to return `document_in_use` while an active task references the source.
- **Default-off gate and rollback:** No feature flag, deployment, schema or runtime default changed. Rollback is source revert of the PR; no hosted state requires reversal.
- **External prerequisites:** Independent code review; resolution of the existing Ruke pilot evaluation test baseline; a new exact-head full CI run. Any hosted staging operation remains separately operator-authorized and is not part of this source task.
- **Out of scope:** Database migrations, uploaded-object retention/cleanup policy, provider execution, telemetry ingestion, Render/Vercel deployment, staging restore execution, production qualification or activation.

## Completion evidence

| Level | Status | Exact revision / evidence |
| --- | --- | --- |
| Implemented | Yes, PR draft | Source commit `0a0dd2b25089947afcb7688f72e92562889591d5`; contract update `241b7cf4a23863e332393a3f93f8519f14ddd007` |
| Repository-verified | Targeted pass | [CI #46682542312](https://github.com/rumman52/Shuddho/actions/runs/46682542312): Day 2 603 passed / zero skips; Day 6 85 passed / zero skips |
| Staging-verified | Not applicable / not performed | No hosted staging mutation or restore operation |
| Production-qualified | No | No production operation or release claim |
| Activated | No | No deployment or flag change |

- **Test pass/fail/skip counts:** RED 5 failed / 598 passed on #46680834394. GREEN Day 2 603 passed / zero skipped and Day 6 85 passed / zero skipped on #46682542312. General Python job: 60 failed / 5,279 passed / 125 skipped / 6 warnings; all 60 failures are in `tests/test_ruke_pilot_eval.py` due `prepare_blind()` rejecting `competitor_identity`. Base-main run #46679306889 independently shows the same TypeError with 60 failed / 5,274 passed / 125 skipped.
- **Exact-head CI links:** [#46682542312](https://github.com/rumman52/Shuddho/actions/runs/46682542312); targeted source evidence [#46680834394](https://github.com/rumman52/Shuddho/actions/runs/46680834394).
- **Review findings and resolution:** No independent reviewer approval recorded; PR remains draft. Do not merge while the full CI/merge gate is red.
- **Residual risks:** Full general suite baseline remains red; independent review pending; no hosted staging or production qualification. Expired objects remain governed by the existing retention/cleanup policy, which is outside this task.
- **Next exact action:** Resolve the unrelated Ruke pilot evaluation baseline failure, rerun exact-head CI, obtain independent review, then reassess merge eligibility. Keep PR #1008 draft until all required checks and review gates pass.
