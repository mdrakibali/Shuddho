# Day 8 FK plan evidence — 2026-11-28 (Asia/Dhaka)

D08.T10: the read-only Supabase advisor snapshot observed at 2026-11-27T19:54:21Z reports 32 unindexed FK findings, 204 unused-index findings and one duplicate-index finding. The staging migration ledger reports 0070. These findings are not proof that an index is useful.

The collector pins the 32 table/constraint identities and, only on an explicitly confirmed disposable loopback PostgreSQL test database, resolves each constraint's child key in the actual catalog. It samples one non-null key from the child relation and runs a bound, quoted SELECT using EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) in a repeatable-read, read-only transaction. Each statement has a five-second timeout and a one-second lock timeout. Per-finding savepoints isolate query errors. No bound key, filter expression, connection URL, account identifier, or raw error is included in the evidence. Missing constraints, unavailable keys and failed queries remain explicit and do not acquire zero metrics. The report also records schema revision and PostgreSQL version.

CI reuses the existing random disposable database fixture, upgrades it, seeds two synthetic owners with two tasks each, and records actual measured task plans plus the disposition of every other finding. The JUnit artifact is deliberately labeled a smoke receipt, not representative workload qualification; the test asserts the task lookup returned two rows. No existing indexes are changed and no hosted database is contacted.

Local test-first command: python -m pytest -q tests/test_day8_fk_plan_evidence.py. RED: collection error (module absent), exit 2, log SHA256 65eeb456ccbcc498202f089cd1f82cb4bb8f30a719c21360aefe916cee1b5b7f. GREEN: 17 passed in 0.05s, log SHA256 e4c0c618ce1c326456771af833546fea51520615a3c2e055f04f16fcdefdc8a6. The locally tested script blob is 39f5e6b075ed1dbd6d86e44e02521b8e4b35b06c. PostgreSQL integration was not run locally (no driver/server); exact-head CI and independent review remain required.

For an independently approved, workload-representative disposable database: set SHUDDHO_TEST_POSTGRES_URL to its explicit loopback test URL, then run uv run --extra coworker python -m scripts.day8_fk_plan_evidence --disposable-confirmed > day8-fk-plans.json. Exit 0 requires all 32 measured; exit 2 means at least one is unavailable; exit 1 indicates collection failure. The loopback guard cannot prove an operator has not forwarded a production tunnel: confirm disposal, synthetic/deidentified data and isolation before use. Do not use a hosted URL. Compare repeated real workload plans and measured cardinalities before proposing a separately reviewed migration. A single equality probe is not evidence of query frequency or index benefit. D08.T10 remains NOT_ATTESTED until the actual representative plans, index decision, and exact freeze manifest are independently reviewed.


## 30 November 2026 — D08.T10 application workload inventory (source/metadata only)

Task contract: extend the existing collector documentation, not its interface. Base `9c85ce43209ec68b67075c35d350e026aeec441c`; source references were inspected at `6fa0bbc1b6fbd246853aeccf8726b6640be0aaf4`, and the comparison to this base changes only the FK collector/its tests and `tests/test_coworker_postgres.py`, not the mapped application files. The original 32 identities were checked against the current collector and fresh Supabase catalog. No migration, index DDL, test-data write, new harness, or live EXPLAIN ran.

Fresh read-only advisor/catalog review: staging PostgreSQL 17.11, schema 0070 (required 0073), 32 FK INFO, 204 unused index INFO, 1 duplicate index finding. All 32 findings resolve to catalog constraints; all have reltuples=-1 (unknown, NOT zero), estimated live tuples=0 and recorded insert/update/delete counters=0. These counters do not demonstrate real cardinality or query frequency. A leading-column SET comparison restricted to valid, ready, nonpartial B-tree indexes with enough key columns found 16 alternative prefixes containing the same FK columns; the observed examples below are reverse order. For both-column equality they are plausible access paths, not measured planner results. The other 16 have no equivalent prefix detected by this check; this does not rule out other useful indexes or plans.

All source paths below are under `services/coworker/`. FK columns are listed in declared order. “—” means no equivalent prefix identified, not a recommendation to add one.

| Child table | Constraint | FK columns → parent table | Source location | Observed query / limitation | Existing alternative B-tree example |
| --- | --- | --- | --- | --- | --- |
| cw_action_proposals | cw_action_proposals_promoted_action_id_fkey | promoted_action_id → cw_external_actions | action_repository.py:1104–1204 promote_proposal | Reads field after loading proposal; no child-key query established | — |
| cw_action_proposals | cw_action_proposals_promotion_connection_id_fkey | promotion_connection_id → cw_connections | action_repository.py:1104–1204 promote_proposal | Reads field after loading proposal; no child-key query established | — |
| cw_agent_runs | cw_agent_runs_workspace_id_fkey | workspace_id → cw_workspaces | repository.py:1764–1765 _require_task_memory_pins | Owner/workspace equality | — |
| cw_browser_push_deliveries | cw_browser_push_deliveries_subscription_id_fkey | subscription_id → cw_browser_push_subscriptions | notification_repository.py:245,332,367,387,433 | Subscription equality and join; delivery claims | — |
| cw_conversation_messages | cw_conversation_messages_conversation_id_owner_id_fkey | conversation_id, owner_id → cw_conversations | conversation_repository.py:131,152,161 | Conversation equality, owner scope, sequence range, delete | — |
| cw_documents | cw_documents_workspace_id_fkey | workspace_id → cw_workspaces | repository.py:1263,1270 | Owner/deleted filters; workspace-only query not established | — |
| cw_external_actions | cw_external_actions_connection_id_fkey | connection_id → cw_connections | action_repository.py:725 _disconnect | Connection equality, state IN, FOR UPDATE | — |
| cw_fly_patch_proposals | cw_fly_patch_proposals_project_id_owner_id_fkey | project_id, owner_id → cw_projects | fly_code.py:81–82,344–367 | Owner/project equality, expiry/listing | cw_fly_patch_owner_project_state |
| cw_fly_patch_reviews | cw_fly_patch_reviews_project_id_owner_id_fkey | project_id, owner_id → cw_projects | fly_code.py:372–373 list_proposals | Owner/project equality | cw_fly_patch_reviews_owner_project |
| cw_fly_workspace_manifests | cw_fly_workspace_manifests_project_id_owner_id_fkey | project_id, owner_id → cw_projects | fly_workspace.py:183–184,307–308 | Owner/project equality | cw_fly_workspace_owner_project_revision |
| cw_github_connect_attempts | fk_cw_github_attempt_project_owner | project_id, owner_id → cw_projects | project_repository.py:154–155 delete | Owner/project equality, delete | — |
| cw_github_repository_bindings | fk_cw_github_binding_installation_owner | installation_record_id, owner_id → cw_github_installations | github_app.py:828–829 | Owner equality, installation IN | — |
| cw_github_repository_bindings | fk_cw_github_binding_project_owner | project_id, owner_id → cw_projects | github_app.py:709–710,765–766,946–947 | Owner/project equality, binding read/write | cw_github_binding_owner_project |
| cw_memory_proposals | cw_memory_proposals_accepted_fact_id_fkey | accepted_fact_id → cw_memory_facts | memory_repository.py:196–198 delete | Accepted-fact equality with owner/workspace | — |
| cw_model_attempts | cw_model_attempts_owner_id_fkey | owner_id → cw_accounts | repository.py:1966 settle_model | Owner selected by task/attempt; owner-only predicate not established | — |
| cw_notifications | cw_notifications_workspace_id_fkey | workspace_id → cw_workspaces | notification_repository.py:666,680,710 | Owner scope; workspace-only predicate not established | — |
| cw_project_resources | cw_project_resources_project_id_owner_id_fkey | project_id, owner_id → cw_projects | project_repository.py:39,83–93,123,148 | Owner/project equality, project-only count, delete | — |
| cw_restaurant_reservation_intents | fk_cw_restaurant_reservation_intents_transaction_owner | transaction_id, owner_id → cw_transactions | restaurant_reservations.py:63–64,175–176,200–201 | Owner/transaction equality | cw_restaurant_reservation_intents_owner_transaction |
| cw_shopping_cart_intents | fk_cw_shopping_cart_intents_transaction_owner | transaction_id, owner_id → cw_transactions | shopping_carts.py:108–109,245–246 | Owner/transaction equality | cw_shopping_cart_intents_owner_transaction |
| cw_shopping_cart_verifications | fk_cw_shopping_cart_verifications_transaction_owner | transaction_id, owner_id → cw_transactions | shopping_carts.py:58–59,254–255 | Owner/transaction equality, latest verification | cw_shopping_cart_verifications_owner_transaction |
| cw_shopping_checkout_bindings | fk_cw_shopping_checkout_bindings_transaction_owner | transaction_id, owner_id → cw_transactions | shopping_carts.py:311–312,503–504 | Owner/transaction equality | cw_shopping_checkout_bindings_owner_transaction |
| cw_shopping_checkout_bindings | fk_cw_shopping_checkout_bindings_verification | verification_id → cw_shopping_cart_verifications | shopping_carts.py:399,513 | Parent ID read; child value compared in memory | — |
| cw_tasks | cw_tasks_workspace_id_fkey | workspace_id → cw_workspaces | repository.py:1609,1617,1639 | Owner/task filters; workspace-only predicate not established | — |
| cw_transaction_events | fk_cw_transaction_events_transaction_owner | transaction_id, owner_id → cw_transactions | transaction_repository.py:243–244,462–463,711–712 | Owner/transaction equality, sequence/order | cw_transaction_events_owner_transaction_sequence |
| cw_transaction_execution_links | fk_cw_transaction_execution_links_transaction_owner | transaction_id, owner_id → cw_transactions | transaction_repository.py:981–982 _execution_link | Owner/transaction equality | cw_transaction_execution_links_owner_transaction |
| cw_transaction_reconciliation_evidence | fk_cw_transaction_reconciliation_transaction_owner | transaction_id, owner_id → cw_transactions | transaction_repository.py:1243–1258,1355–1356 | Owner/transaction equality, evidence sequence | cw_transaction_reconciliation_owner_transaction_sequence |
| cw_transaction_revisions | fk_cw_transaction_revisions_transaction_owner | transaction_id, owner_id → cw_transactions | transaction_repository.py:441–442 revisions | Owner/transaction equality | cw_transaction_revisions_owner_transaction |
| cw_transaction_terms | fk_cw_transaction_terms_transaction_owner | transaction_id, owner_id → cw_transactions | transaction_repository.py:600,611,634,700 | Transaction/revision PK lookup; owner-scoped index candidate for RI | cw_transaction_terms_owner_transaction_revision |
| cw_travel_booking_bindings | fk_cw_travel_booking_bindings_transaction_owner | transaction_id, owner_id → cw_transactions | travel_quotes.py:351–352,557–558 | Owner/transaction equality | cw_travel_booking_bindings_owner_transaction |
| cw_travel_booking_bindings | fk_cw_travel_booking_bindings_verification | verification_id → cw_travel_quote_verifications | travel_quotes.py:450,567 | Parent ID read; child value compared in memory | — |
| cw_travel_quote_intents | fk_cw_travel_quote_intents_transaction_owner | transaction_id, owner_id → cw_transactions | travel_quotes.py:110–111,284–285 | Owner/transaction equality | cw_travel_quote_intents_owner_transaction |
| cw_travel_quote_verifications | fk_cw_travel_quote_verifications_transaction_owner | transaction_id, owner_id → cw_transactions | travel_quotes.py:63–64,293–294 | Owner/transaction equality, latest verification | cw_travel_quote_verifications_owner_transaction |

### Remaining representative experiments (BLOCKED_OPERATOR, do not run on hosted staging)

1. WP03 must provide the independently confirmed disposable loopback PostgreSQL **17** database at migration revision **0073**, synthetic/deidentified workload and isolation receipt. Use its existing migration fixture and the documented `SHUDDHO_TEST_POSTGRES_URL` collector; no production tunnel or real user data.
2. Freeze the representative workload before measuring: owner/workspace/project/transaction fan-out, tenant skew, null rates, parent deletion/update frequency, read/write mix and concurrency. Record synthetic seed/row counts, distribution, PostgreSQL version/revision and baseline index definitions. Actual target cardinalities and SLOs are unknown; do not invent them.
3. Run the existing equality collector and repeat the actual application query shapes above (including predicates, order, limit and joins); use bound synthetic keys and `EXPLAIN (ANALYZE, BUFFERS)` for reads. Measure referential-integrity parent changes only on disposable data with safe rollback, using the existing migration rehearsal. Compare representative selective and nonselective keys, warm/cold cache conditions where controllable, actual rows/loops, buffer usage, p50/p95 and plan types; retain first-run evidence and explicit unavailable states. Never count a single sampled equality probe or empty staging table as representative.
4. For the 16 existing reverse prefixes, test those plans first and avoid redundant indexes absent a separately demonstrated need (e.g. first-column-only query). For the other 16, measure real application/RI cost before proposing any index. In-memory-only references and unestablished paths need RI/workload evidence rather than an assumed hot lookup.
5. For any candidate justified by measurements, compare baseline vs one candidate index on matched data, capture relation/index bytes and write overhead (insert/update/delete throughput, p50/p95, WAL where available), build/lock duration and concurrent-write behavior. Verify supported migration upgrade and rollback on the disposable environment. A read benefit alone is insufficient. Record no-change decisions explicitly if benefits do not justify costs; no numerical read/write budget is assumed.
6. Preserve private schema/grants and existing owner predicates. Submit any migration separately for independent review, only after measured benefit and acceptable write/storage/lock costs; never apply here to connected Supabase.

Verification of this documentation: 32 unique mapped constraints matched the collector exactly; 16 alternative prefixes and 16 without an equivalent prefix matched the fresh catalog counts. Latest inspected base CI [46306584404](https://github.com/rumman52/Shuddho/actions/runs/46306584404) passed application/Coworker/frontend/browser/PG18 and failed governance/merge; it is NOT this documentation branch's CI or operated proof. No source code modified; RED/GREEN not applicable to this documentation-only checkpoint. Exact-head PR checks and independent review remain pending.

| Level | Status |
| --- | --- |
| Source inventory | PASS (32/32 mapped, including explicit unestablished direct query paths) |
| Representative plans and lock/write costs | BLOCKED_OPERATOR; no qualifying disposable environment or workload |
| Repository-verified | Pending branch checks/review |
| Staging-verified | Not attested |
| Production-qualified | SOURCE_ONLY / NO-GO |
| Activated | No |

Next: WP03 supplies the schema-matched disposable PostgreSQL 17 receipt; execute representative plans and compare measured alternatives before proposing any migration.


## 1 December 2026 — WP05 Task C application-query smoke extension

Task contract: measure the real prior-task lookup in `services/coworker/context.py:402–407` (owner and workspace equality, current-run exclusion including NULL, completed/needs-input states, descending update time, limit 12) rather than treating the existing child-key equality probe as its proxy. Reuse the existing read-only collector, database identity checks, savepoints and isolated migration fixture. Base `6bbb38a3274c9462f0cd61da311597281b40e5e8`; branch `codex/wp05-task-context-plan-20261201`; tests `9866dacde35f534a38d20a6b4e77a7bed082349f`, `d4c58f407e35255f7ad360db863476481b8758be`; source `9abffc27f329c3278a9a2651fc86c2c3c90dff2d`. No migration, CI configuration, grants or application behavior changed.

On the separately confirmed disposable, schema-matched PostgreSQL 17 database, optionally run:

```bash
uv run --extra coworker python -m scripts.day8_fk_plan_evidence --help
uv run --extra coworker python -m scripts.day8_fk_plan_evidence --disposable-confirmed --application-workload
```

The opt-in report adds `task_context_workload` without altering the existing 32-finding denominator or default report. It samples one task-linked non-null run ID with owner/workspace, then records three ordered EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) measurements of the application query shape within the same read-only repeatable-read snapshot. Reports contain only reduced measurements, not bound keys or text. Absent sample, invalid/inconsistent result or statement failure is explicitly unavailable; an opted-in unavailable probe forces incomplete CLI exit 2, even if all 32 equality probes were measured. The first measurement is retained rather than discarded as warm-up. Three repetitions on one sample do not estimate p95, representative cache state, or workload frequency. The sampled run ID is a query parameter, not proof of an actual runtime execution.

Test-first isolated local command `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q test_workload.py`: RED 6 failures (probe absent), exit 1; GREEN 9 passed (including 3 CLI cases), exit 0; compilation passed. These are extracted probe/CLI functions with synthetic driver stubs, not a full checkout or actual PostgreSQL execution. Readback fingerprints matched both tested functions. The existing real database smoke now seeds two synthetic owners with two completed tasks each and synthetic task-linked IDs; the prior-task query should return exactly one row for each of the three measurements. The unchanged CI job runs this integration on PostgreSQL 18; it is not the required representative PG17 workload. No benchmark outcome or index benefit claimed before actual execution/readback.

Status: source implemented, repository CI/review pending. Staging read-only readback still PG17.11/schema 0070, zero agent runs/artifacts. Representative PG17 data distribution, write/storage/lock/concurrency cost, separately reviewed index decision and release freeze remain BLOCKED_OPERATOR. No index proposed or applied, no hosted mutation, provider call, telemetry, holdout access or activation. Next: independently approved disposable PG17 workload and repeat actual application shapes for remaining findings; do not treat smoke as qualification.


## 1 December 2026 — WP05 Task C conversation-message workload smoke

Task contract: extend the existing collector without changing the 32-FK inventory, default output or existing task-context flag. Measure the actual message-row query shapes in `ConversationRepository.messages` (`services/coworker/conversation_repository.py:152–157`) and reply history (`services/coworker/conversation_replies.py:273–275`). Base `3d425bd266ddee19f808acc0440fb81800bafb78`, branch `codex/wp05-conversation-plans-20261201`. Test commits `dbd0eed706b7ef0753cfe15564c46941a46264c3`, `7851241297735008dffbf2bc5e58a18689124567`; source `185a8c4b117eed0d2f843e11999b44ddf324ec49`. No application behavior, migration, CI configuration, authorization, grant or runtime flag changed.

On the separately confirmed disposable schema-0073 PostgreSQL 17 database:

```bash
uv run --extra coworker python -m scripts.day8_fk_plan_evidence --help
uv run --extra coworker python -m scripts.day8_fk_plan_evidence --disposable-confirmed --application-workload --conversation-workload
uv run --extra coworker pytest tests/test_day8_fk_plan_evidence.py tests/test_day8_fk_plans_postgres.py -q -rs
```

The opt-in `conversation_workload` report selects one active, nonempty conversation and uses its owner and conversation ID as bound parameters, with no IDs, text or raw plans emitted. Four separately named cases have three ordered EXPLAIN ANALYZE BUFFERS measurements each: first page (cursor 0, limit 100); late page (cursor max(0, sequence-10), limit 20); exhausted page (cursor sequence, limit 100); and bounded reply history (sequence <= current sequence, descending order, limit 13). The query shapes cover the child-row reads, not the entire application request, ownership precheck, provider call or network latency. Row counts must be integral, consistent within a snapshot and within their limits; the exhausted page must return zero. No sample, invalid evidence or query failure is unavailable, not zero. A savepoint isolates this opt-in workload from the existing task-context/FK probes. A requested unavailable workload makes CLI exit 2 even when all 32 FK probes are measured.

RED: isolated extracted source/driver-stub command `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q test_conversation_probe.py --tb=line` produced 15 failures (11 missing probe, 4 missing CLI flag), exit 1. GREEN: same test module, 15 passed/0 skipped, exit 0; `python -m py_compile probe.py test_conversation_probe.py` exit 0. Remote function-length/FNV fingerprints matched the local tested plan summarizer (1482/2215530034), probe (1919/603857397), and CLI (1359/522787696). These are function-level local tests, not a full checkout. The existing real disposable smoke integration now seeds two owners with 25 synthetic messages each; expected returned counts are 25, 10, 0, 13, repeated three times. Its exact-head PG18 CI execution is pending at this source checkpoint. Previous PR #998 PG18 FK suite passed 49 tests; the prior merge gate failed independent current-head review. No independent review of this new source yet.

Fresh Supabase metadata readback: PG17.11, schema 0070, zero agent runs and artifacts. The connected staging database is not an authorized measurement target. One sampled conversation and four cursor shapes do not establish selectivity distribution, representative cache/latency, p95, index benefit, write/storage or lock costs. WP03 disposable PG17 receipt and representative synthetic workload remain required. Source implemented; exact-head CI and review pending; no index recommendation or live DDL, hosted mutations, telemetry, provider calls, holdout access, paid provisioning or activation. SOURCE_ONLY / NO-GO. Next: project-resource owner-scoped retrieval and browser-push pending-delivery lookup, followed by actual representative PG17 measurements when authorized.

## 1 December 2026 — WP05 Task D project-resource and Browser Push candidate-read hardening

Current base `99b437721efe838e38bce7a8c09563eb6135c5be`; branch `codex/wp05-project-push-plan-20261201`; draft PR #1012. Main already contains the initial paired probe; this branch tightens its production-query fidelity, active-project sample selection and fixture redaction.

The opt-in `--project-push-workload` preserves the default 32-FK report and existing task-context/conversation flags. It runs three ordered EXPLAINs per case:
1. Project detail link retrieval: sample an active project by joining `cw_projects` to `cw_project_resources` on both `project_id` and `owner_id`, requiring `deleted IS FALSE`; measure only the production `cw_project_resources` query filtered by both keys and ordered by `resource_type, resource_id`.
2. Browser Push pending candidate selection: join deliveries to subscriptions, notifications and accounts; bind `state='pending'`, the production retry ceiling, one `utcnow()` lease timestamp and batch limit 20 in the same predicate order as the repository query; order by delivery `created_at`.

Only summarized EXPLAIN metrics are emitted. Missing context and inconsistent/non-integral/over-limit rows are unavailable, not zero. The collector remains `REPEATABLE READ, READ ONLY`. Production `FOR UPDATE SKIP LOCKED` is intentionally omitted and `browser_push_locking_clause_measured=false`; this does not measure row-lock acquisition, skip-locked contention or claim/update cost. Project measurement covers link rows only, not Conversation/Document hydration. No application behavior, schema, migration, grant, index, CI policy or deployment change.

Test-first evidence: isolated RED 2 expected failures (missing probe API and CLI flag), exit 1; extracted-function GREEN 12/12; local `py_compile` passed. First exact-head PG18.7/schema-0073 smoke ran the real plans and returned project-link rows 1 x3 and pending candidates 2 x3. Its redaction assertion was a false positive because the fixture put non-sensitive label `exhausted` in the private-value set while the report already contains case `exhausted_page`. The artifact showed no project/delivery/owner IDs, notification text, endpoint hash or ciphertext. The fixture now retains exhausted and future-leased database rows but excludes their labels from the sensitive-value set; Notification is flushed before its BrowserPushDelivery child. Exact-head PG18 rerun after the active-project and bound-time refinements is pending.

A prior full Python job reported 60 failures / 5,286 passed / 125 skipped, all traced to repeated `TypeError: prepare_blind() got an unexpected keyword argument 'competitor_identity'` in unchanged base-branch `tests/test_ruke_pilot_eval.py`, outside this PR diff. Frontend passed; coworker/browser jobs were cancelled by the failed gate. The latest PR run must be checked independently before claiming CI status. No independent review.

No staging/production query, telemetry, provider call, holdout access, paid provisioning or deployment. Representative PostgreSQL 17 workload distribution, p95/cache, write/storage/lock costs and WP03 disposable-target authorization remain outstanding. No index recommendation. SOURCE_ONLY / NO-GO.
