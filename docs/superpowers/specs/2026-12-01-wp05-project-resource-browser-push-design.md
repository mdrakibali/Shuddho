# WP05 project-resource and browser-push query measurement design

## Intent

Continue the existing WP05 read-only query-plan evidence collector with the next two query shapes recorded in `docs/coworker-roadmap/DAY8_DISPOSABLE_FK_PLAN_EVIDENCE_2026-11-28.md`: project-detail resource-link retrieval and the pending Browser Push delivery candidate lookup. The goal is to measure actual application query shapes on an explicitly disposable PostgreSQL 17/18 database without changing application behavior or inferring an index recommendation from a smoke fixture.

## Goals

- Measure the exact `ProjectRepository._detail` link query: `cw_project_resources` filtered by both `project_id` and `owner_id`, ordered by `resource_type, resource_id`. Sample only a non-deleted project by joining `cw_projects` on both project and owner keys; keep that sample-selection join out of the measured link query.
- Measure the pending Browser Push candidate SELECT and its joins to subscriptions, notifications and accounts, using the production predicates (pending state, attempts below three, lease absent or expired), creation-time ordering and batch limit 20. Bind state, retry ceiling, and one `utcnow()` lease timestamp in production predicate order.
- Run three `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` measurements per query in the collector's existing repeatable-read, read-only transaction; bind sample keys and query parameters; emit only the existing sanitized plan summary.
- Preserve the default 32-FK report, task-context opt-in and conversation-workload opt-in. Add a separate opt-in flag for this paired workload.
- Return unavailable status rather than treating missing project/pending-delivery context as zero rows. Reject inconsistent, non-integral or over-limit row counts.

## Non-goals and safety boundaries

- No application query, runtime behavior, schema, migration, grant, index, CI policy, telemetry or deployment changes.
- No live/staging database measurement; only the existing loopback disposable-database guard and schema-head check.
- No raw plans, owner/project/delivery IDs, notification text, subscription endpoint or ciphertext in output.
- The production claim query uses `FOR UPDATE SKIP LOCKED`. The collector's transaction is explicitly read-only, so the row-lock clause is intentionally omitted. This measures the candidate-selection read plan, **not** lock acquisition, skip-locked contention, claim/update cost or concurrency behavior.
- Project measurement covers the `ProjectResource` link-row query only, not the subsequent per-resource Conversation/Document hydration queries or the full HTTP request.
- No index recommendation or release qualification is implied. Representative workload distribution, p95, cache state, write/storage/lock costs and WP03 disposable-PG17 authorization remain separate requirements.

## Approaches considered

1. **Extend the existing collector (chosen):** reuse its endpoint guard, schema-0073 gate, transaction, plan sanitizer, CLI failure semantics and disposable PostgreSQL integration fixture. This avoids a second benchmark implementation and preserves the default report.
2. Create a separate benchmark script: rejected because it duplicates safety and plan-reduction logic and fragments the evidence contract.
3. Measure the connected staging database: rejected because the recorded WP03 disposable-target authorization is absent and staging is schema 0070, not the required disposable schema 0073.

## Acceptance

The opt-in report contains two named cases, each with three measurements; the project-resource case returns one row per seeded project and the pending-candidate case returns both seeded deliveries. Unit tests pin SQL predicates, joins, ordering, limits, bound parameters, redaction, unavailable states, malformed counts and CLI exit status. The disposable PostgreSQL integration seeds two synthetic owners and checks actual EXPLAIN row counts. The report explicitly records that Browser Push row locking was not measured.
