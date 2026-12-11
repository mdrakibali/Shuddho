# 13 — Automated test baseline

পরীক্ষা committed HEAD copy-তে হয়েছে। Temporary Python runner real socket outbound connect/connect_ex/getaddrinfo বন্ধ রেখেছে যখন TestClient thread isolation-এর জন্য approved execution প্রয়োজন ছিল। Missing external identity/LLM fixtures fake/mocked, no test edits। Current workspace dependency tree ব্যবহার করা হয়নি। Tests installed tooling দিয়ে চালানো হয়। Existing JS tests-এর safety review-এর পরে bind-only cases approved rerun হয়েছে। [Environment](01_ENVIRONMENT_BASELINE.md) · [Isolation and install](03_DEPENDENCY_INSTALLATION.md)

| Command / selected suite | Collected / passed / failed / skipped / errors | Exit · duration | Scope |
|---|---|---|---|
| .venv/bin/python -m pytest -q -rs tests/test_frontend_backend_only.py tests/test_suggestion_validation.py tests/test_normalizer.py tests/test_rule_engine.py tests/test_rule_modules.py tests/test_spell_engine.py tests/test_deepseek_provider.py tests/test_llm_pipeline.py tests/test_gemma_only_runtime.py | 112 / 112 / 0 / 0 / 0 | 0 · pytest 1.16s | Deterministic NLP, input contract, provider mocks। |
| .venv/bin/python <socketguard-runner> -q -rs tests/test_api_app.py | 101 / 101 / 0 / 0 / 0 | 0 · pytest 4.53s | API status, fallback, mock provider behavior। |
| .venv-coworker/bin/python <socketguard-runner> -q -rs <target list below> | 82 / 40 / 0 / 42 / 0 | 0 · pytest 50.45s | 40 fixture checks pass; 42 opt-in real Temporal/replay cases report skipped। |
| npm test --workspace @shuddho/web-editor | 382 / 382 / 0 / 0 / 0 | 0 · TAP 7.447s | Full normal workspace unit suite; initial constrained run 380/382 and two EPERM listen cases। [Manifest L6](../../../apps/web-editor/package.json#L6) |
| npm test --workspace @rukh/editor | 3 / 3 / 0 / 0 / 0 | 0 · wall 1.27s | Editor handlers/state fixtures। |
| npm test --workspace @rukh/coworker | 2 / 2 / 0 / 0 / 0 | 0 · wall 0.26s | Standalone app UI unit fixtures। |
| npm test --workspace @shuddho/web | 3 / 3 / 0 / 0 / 0 | 0 · wall 3.39s | Legacy writing tests। |
| npm test --workspace @shuddho/shared; npm test --workspace @shuddho/nlp | Assertion runners, enumerated test counts emitted হয়নি | 0 / 0 · wall 1.98s / 1.68s | Existing package scripts pass। |
| node --import <temporary-Chrome-sandbox-profile-guard> --test apps/web-editor/test/writing-roundtrip-browser.test.mjs | 7 / 7 / 0 / 0 / 0 | 0 · TAP 14.232s | Real Chrome UI with intercepted auth and storage। [Browser suite L43](../../../apps/web-editor/test/writing-roundtrip-browser.test.mjs#L43) |

Initial constrained Python TestClient run reached 13 dots then timeout exit 124; focused diagnosis captured AnyIO TestClient portal wait, then timed out (137 after bounded escalation of the process signal). Approved no-egress rerun passed। JavaScript timeout fixtures originally failed `listen EPERM 127.0.0.1`; approved run passed same full workspace suite। These failures describe the initial execution boundary। [ENV-001](15_RUNTIME_ISSUE_REGISTER.md)

### Coworker target list

- `tests/test_coworker.py` — `test_auth_validation_and_private_errors`, `test_document_content_download_is_owner_scoped_and_integrity_checked`, `test_owned_documents_tasks_events_and_preferences`, `test_agent_runtime_owned_idempotent_and_cancelable`, `test_memory_api_is_owner_scoped_and_user_controlled`, `test_real_multilingual_exports_and_checkpoint_recovery`, `test_artifact_read_failure_blocks_completion_and_reuses_export_on_retry`, `test_needs_input_is_reviewable_not_a_sent_email`, `test_outbox_recovery_does_not_start_another_workflow`।
- `tests/test_conversation_dispatch.py` — `test_http_conversation_dispatch_and_activity_contract`, `test_two_conversation_runs_progress_and_cancel_independently`। `tests/test_conversation_task_briefs.py::test_reviewed_memory_selection_is_rechecked_at_admission_replay_and_worker_use`।
- `tests/test_context_memory.py`, `tests/test_coworker_office.py::test_editable_files_and_intake_roundtrip`, `tests/test_automations.py::test_occurrence_dedupes_to_one_bounded_run_and_one_notification`, `tests/test_automations.py::test_buffer_one_keeps_only_one_waiting_occurrence`।
- `tests/test_coworker_temporal.py` ও `tests/test_temporal_history_replay.py` were selected and skipped by existing gates। No flag was enabled against an unqualified server। [Temporal](10_TEMPORAL_WORKER_VERIFICATION.md)

Root aggregate npm test, full pytest, PostgreSQL-gated suite, Node API scripted suite (fixture uses hostless server bind), additional browser suites, and extension browser tests **NOT TESTED**। Node gateway core forwarding was directly exercised on loopback। Extension has no test script, Phase 03 BUILD-002। [Build/tooling](../phase-03-code-quality/12_BUILD_TOOLING_AUDIT.md) · [Gateway smoke](05_SERVICE_STARTUP_VERIFICATION.md)
