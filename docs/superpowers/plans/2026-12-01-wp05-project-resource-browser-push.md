# WP05 Project Resource and Browser Push Query Measurement Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add two opt-in, sanitized PostgreSQL query-plan measurements for project resource-link retrieval and pending Browser Push candidate selection.

**Architecture:** Extend the existing Day 8 FK evidence collector and its current unit/integration tests. Keep its loopback disposable-database guard, schema-0073 check, read-only snapshot and output sanitizer; do not alter application behavior. The Browser Push measurement deliberately omits `FOR UPDATE SKIP LOCKED` because the collector remains read-only.

**Tech Stack:** Python, psycopg 3, SQLAlchemy ORM source shapes, pytest, PostgreSQL 17/18.

**Spec:** `docs/superpowers/specs/2026-12-01-wp05-project-resource-browser-push-design.md`

## Global Constraints

- Preserve the default 32-FK inventory and existing `--application-workload` and `--conversation-workload` flags.
- Only connect to a validated loopback disposable PostgreSQL test database and require the single schema-0073 head.
- Do not write data, acquire row locks, modify indexes, or emit raw plans, IDs, message text, endpoints or ciphertext.
- Missing context and invalid plans are unavailable, not measured zero.
- No hosted/staging query, migration, grant, CI-policy change, deployment, provider call or index recommendation.

## Review Focus

- No project-resource rows: return unavailable, not zero.
- No pending deliveries or only exhausted/future-leased deliveries: return unavailable, not zero.
- Cross-owner project context: both project and owner predicates must be present and bound.
- Private IDs and notification/subscription fields: never appear in report.
- Browser Push locking semantics: report explicitly that `FOR UPDATE SKIP LOCKED` is not measured.

---

### Task 1: Add regression tests for both query shapes

**Files:**
- Modify: `tests/test_day8_fk_plan_evidence.py`

**Interfaces:**
- Expected collector API: `measure_project_push_workload(db) -> dict`
- Expected opt-in collector argument and CLI flag: `project_push_workload: bool = False`, `--project-push-workload`
- Expected report key: `project_push_workload`

- [x] **Step 1: Write failing tests** for exact project-resource SQL, pending-delivery joins/predicates/order/limit, bound parameters, three repetitions per case, redaction, missing contexts, invalid row counts and required CLI status.
- [x] **Step 2: Verify RED** in two passes: initial 2 expected failures (missing workload function/CLI flag), then 7 expected query-fidelity failures when tests required active-project sampling and a bound lease timestamp. Exact repository CI remains the final verification.

### Task 2: Implement the read-only workload collector

**Files:**
- Modify: `scripts/day8_fk_plan_evidence.py`

**Interfaces:**
- Add `measure_project_push_workload(db) -> dict`.
- Add `project_push_workload=False` to `collect`.
- Add CLI flag `--project-push-workload`.
- Preserve all existing optional workload behavior and make the CLI exit 2 if the requested paired workload is unavailable.

- [x] **Step 1: Implement the project-resource probe** using `project_id = %s AND owner_id = %s ORDER BY resource_type, resource_id`, three EXPLAIN measurements and a maximum of 1000 rows.
- [x] **Step 2: Implement the Browser Push candidate probe** using the four production joins, pending/attempt/lease predicates, `created_at` order and limit 20; explicitly mark row locking as not measured.
- [x] **Step 3: Run focused tests** — isolated extracted harness 12/12 passed and `py_compile` passed after the active-project and bound-time changes. Exact-head PostgreSQL 18 and full CI are running; disposable integration is not yet accepted.

### Task 3: Add real disposable PostgreSQL smoke coverage

**Files:**
- Modify: `tests/test_day8_fk_plans_postgres.py`

- [x] **Step 1: Seed** two synthetic project-resource links and eligible, exhausted and future-leased deliveries for each of two synthetic owners, with matching notification, workspace and browser subscription rows.
- [x] **Step 2: Analyze the affected tables** and request the new opt-in collector workload.
- [x] **Step 3: Assert** project-link row count 1 and pending-candidate row count 2, each repeated three times; assert no synthetic identifiers or notification/subscription values leak. Exact PG18 artifact confirms all six row-count assertions and redaction pass.
- [x] **Step 4: Run the disposable PostgreSQL integration test** on the exact PR head — PostgreSQL 18.7/schema-0073 step passed in workflow run 46686558806.

### Task 4: Record the evidence contract and checkpoint

**Files:**
- Modify: `docs/coworker-roadmap/DAY8_DISPOSABLE_FK_PLAN_EVIDENCE_2026-11-28.md`
- Modify: `docs/coworker-roadmap/PROGRESS.md`

- [x] **Step 1:** Record the measured SQL scope, red/green evidence, first integration status and explicit lock/hydration limitations.
- [x] **Step 2:** Run `py_compile`, focused tests, full exact-head CI and review-thread checks. Extracted harness 12/12 and py_compile passed; exact CI: 5,291 passed, 60 failed, 125 skipped, with the 60 failures in unchanged base-branch `tests/test_ruke_pilot_eval.py` (`prepare_blind` unexpected `competitor_identity`); coworker source-preflight has the same unrelated failure. Review threads: 0.
- [x] **Step 3:** Keep the PR draft and report SOURCE_ONLY / NO-GO; independent review, representative disposable-PG17 evidence and existing WP05 external gates remain outstanding.
