# WP05 fan-out-aware FK plan evidence — design

## Intent

Extend the existing Day 8 disposable PostgreSQL FK collector with an opt-in, read-only measurement of low-, median-, and high-fan-out child keys for each of the 32 pinned FK identities. The current one-key equality probe is useful smoke evidence but cannot show how selectivity changes across the observed child-key distribution.

This is a source-side preparation for the next WP05 representative-workload step. It must not claim that the database distribution is representative unless a separate operator-frozen workload profile and isolation receipt exist.

## Goals

- Preserve the default 32-FK report and all existing opt-in workload flags.
- Add `--fanout-workload`, measuring the existing FK equality predicate for deterministic low/median/high child-row fan-out samples.
- Derive sample buckets from the actual disposable database snapshot; never invent row counts or tenant distributions.
- For each bucket, run three bound `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` measurements and verify the observed plan row count matches the grouped child-row count.
- Use catalog-derived, quoted identifiers for scalar and composite FK columns; bind sampled key values as parameters.
- Emit only bucket labels, cardinalities, and sanitized plan summaries. Never emit sample keys, owner IDs, or raw plans.
- Return unavailable/incomplete status for empty, insufficient, malformed, inconsistent, or timed-out samples rather than treating them as zero.

## Non-goals and safety boundaries

- No application behavior, schema, migration, grant, index, CI-policy, telemetry, provider, or deployment changes.
- No hosted/staging database access. Keep the existing loopback disposable database guard, PostgreSQL 17/18 version check, schema-0073 single-head check, repeatable-read/read-only transaction, statement timeout, and lock timeout.
- Do not seed or mutate data from the collector. A separate operator-approved disposable workload must already exist.
- This is observed FK child-key fan-out evidence, not proof of production representativeness, query frequency, parent-delete/update cost, write amplification, lock contention, p50/p95 under concurrency, or index benefit.
- Keep `index_changes_authorized=false`; no index recommendation or migration follows automatically.

## Sampling contract

For each FK, group rows by the complete non-null child key (all columns for a composite FK), count child rows per distinct key, and deterministically select:
- `low`: smallest child-row count, ties ordered by FK key columns;
- `median`: lower median by child-row-count rank, ties ordered by FK key columns;
- `high`: largest child-row count, ties ordered by FK key columns.

Require at least three distinct non-null keys so the three buckets are genuinely distinct. If there are fewer than three, return `unavailable_insufficient_distinct_keys`. If no complete non-null key exists, return `unavailable_no_nonnull_child_keys`. The key values are held only in process memory and used as bound EXPLAIN parameters.

Each selected key receives three measurements. A measured bucket is accepted only if all three plan summaries are valid and each root actual-row count exactly equals the grouped child-row count. The report includes total distinct keys and total non-null child rows, but no key values.

## Report contract

The optional `fk_fanout_workload` object contains:
- `query_id=fk_child_key_fanout_v1`;
- `status=measured` only when all 32 FK findings have all three buckets; otherwise `incomplete`;
- `representative_workload_confirmed=false`;
- `write_cost_measured=false`, `lock_cost_measured=false`, and `index_changes_authorized=false`;
- per-finding table/constraint identity, status, distinct-key count, non-null child-row count, and low/median/high plan summaries.

The CLI exits 2 when the requested fan-out workload is incomplete. Existing default and other opt-in output/exit semantics remain unchanged.

## Review focus

- Composite FK columns remain in catalog order for grouping, ordering, and bound parameters.
- SQL identifiers are composed with psycopg.sql.Identifier; sampled values never enter SQL text.
- A lower-median tie is deterministic and does not collapse distinct bucket labels.
- Fewer than three distinct keys cannot masquerade as three samples.
- Actual rows must equal the independently grouped fan-out count on all repetitions.
- Missing keys, timeouts, malformed plans, and inconsistent counts are unavailable, not zero.
- Report serialization cannot contain synthetic sample keys or raw plan details.
