# WP05 fan-out-aware FK evidence Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an opt-in read-only collector workload that measures low-, median-, and high-fan-out child keys for each of the 32 pinned foreign-key identities.

**Architecture:** Extend `scripts/day8_fk_plan_evidence.py` and its existing unit/PostgreSQL integration tests. Use catalog-derived FK columns, quoted identifiers, grouped non-null child-key counts, deterministic low/lower-median/high selection, bound EXPLAIN parameters, and the existing sanitized plan summarizer. Preserve the default collector and every existing opt-in workload.

**Tech Stack:** Python, psycopg 3, PostgreSQL 17/18, pytest, SQLAlchemy test fixtures.

**Spec:** `docs/superpowers/specs/2026-12-04-wp05-fk-fanout-measurement-design.md`

## Global Constraints

- Only explicitly confirmed loopback disposable PostgreSQL test databases; PostgreSQL 17/18; exactly one schema-0073 head.
- Preserve the repeatable-read, read-only transaction, 5-second statement timeout, 1-second lock timeout, and savepoint isolation.
- Do not write/seed data, change indexes, emit keys/raw plans, query hosted staging, send telemetry, call providers, deploy, or activate features.
- Preserve the default 32-FK report and existing `--application-workload`, `--conversation-workload`, and `--project-push-workload` behavior.
- Report observed fan-out only; representative workload, write/lock cost, index benefit, and release qualification remain unproven.

## Review Focus

- Composite FK key order is preserved for grouping, deterministic ordering, and bound parameters.
- High-fanout tie-breaking reverses every FK key column so low/median/high remain distinct when cardinalities tie.
- Dynamic identifiers are always quoted; all sample values are bound.
- Fewer than three distinct complete keys is unavailable, not a duplicated low/median/high result.
- The lower median is deterministic when the number of distinct keys is even.
- Three repeated plan row counts must equal the grouped child-row count exactly.
- Empty data, malformed counts/plans, query errors, and timeouts remain explicit unavailable states.
- No private key, identifier, or raw plan enters the JSON report.

---

### Task 1: Add unit regressions for the fan-out contract

**Files:**
- Modify: `tests/test_day8_fk_plan_evidence.py`

- [ ] Add a fake database that returns grouped low/median/high samples and repeated EXPLAIN plans.
- [ ] Test scalar and composite FK key binding order, three repetitions per bucket, deterministic bucket order, and redaction.
- [ ] Test no non-null keys, fewer than three distinct keys, invalid grouped counts, mismatched plan row counts, and unavailable status.
- [ ] Test CLI exit 2 for an incomplete requested fan-out workload and exit 0 only for a complete 32-FK result.
- [ ] Run the focused tests and confirm the expected RED failures before implementation.

### Task 2: Implement the opt-in fan-out collector

**Files:**
- Modify: `scripts/day8_fk_plan_evidence.py`

- [ ] Add `measure_fk_fanout_workload(db, sql, table, columns)` using catalog-derived quoted identifiers and a grouped/ranked CTE.
- [ ] Select distinct low, lower-median, and high fan-out keys; require at least three distinct complete keys.
- [ ] Run three parameter-bound EXPLAINs per bucket; require each plan's actual row count to equal the grouped count.
- [ ] Add `fanout_workload: bool = False` to `collect`, emit a separate `fk_fanout_workload` report, and preserve the default report shape.
- [ ] Add `--fanout-workload`; return exit 2 when any of the 32 findings is unavailable or invalid.
- [ ] Run focused unit tests and `py_compile`; confirm GREEN.

### Task 3: Add disposable PostgreSQL integration coverage

**Files:**
- Modify: `tests/test_day8_fk_plans_postgres.py`

- [ ] Create a fresh random child database using the existing disposable fixture and migration helper.
- [ ] Seed three synthetic owners/workspaces with deliberately distinct task fan-outs (1, 2, and 3 rows); do not reuse live data.
- [ ] Run the collector with `fanout_workload=True`; assert the `cw_tasks.workspace_id_fkey` low/median/high buckets return 1/2/3 rows in three repetitions each.
- [ ] Assert sample keys and all seeded identifiers are absent from serialized evidence.
- [ ] Keep the integration result explicitly non-representative and index-neutral; run the existing PostgreSQL 18 CI integration.

### Task 4: Record evidence and verify compatibility

**Files:**
- Modify: `docs/coworker-roadmap/DAY8_DISPOSABLE_FK_PLAN_EVIDENCE_2026-11-28.md`
- Modify: `docs/coworker-roadmap/PROGRESS.md`

- [ ] Record the sampler, redaction, unavailable semantics, and explicit limitations.
- [ ] Verify existing collector tests and all three prior opt-in workload tests remain unchanged in behavior.
- [ ] Verify PostgreSQL 18 disposable integration and exact-head CI.
- [ ] Leave PostgreSQL 17 representative execution BLOCKED until WP03 provides an independently confirmed disposable schema-0073 target and frozen workload profile; do not use hosted staging.
