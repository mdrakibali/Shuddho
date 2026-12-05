# WP03 Day 2 task and source identity — 6 December 2026

## Task contract

- **Objective:** A Day 2 success receipt must describe the task admitted by this
  exercise and the immutable document version created and uploaded by it.
- **Dependency evidence:** `main` was refreshed through GitHub as
  `6eed8b6206e48e69e6acb2df120baa18dea9e9c2`. Existing PR #1029 owns complete
  restored-object inventory verification; #1027 owns the Days 3–6 source
  migration-head check. This patch is independent of both.
- **Review branch:** `fix/wp03-day2-task-source-identity`.
- **Existing interfaces:** `Repository.create_upload` and `_document_dto`
  return the immutable `version_id`; the upload completion endpoint returns
  that document/version DTO. Task creation returns the admitted task ID, and
  each task read returns its ID and persisted source manifest.
- **Files:** `scripts/staging_day2_execution.py`, its existing test module,
  `docs/DAY2_PRIVATE_PDF_CONTENT_FIDELITY.md`, this contract and `PROGRESS.md`.
- **Compatibility:** Keep the existing receipt schema, CLI, model, workflow,
  release identity and owner-isolation contracts. No schema migration,
  runtime capability or new execution path is introduced.

## Reproduction and cause

The collector discarded the upload response's immutable version identity and
accepted any nonempty source ID whose document ID, filename and hash matched.
It also trusted task-response content without comparing the response ID to
the admitted task ID. With the existing synthetic HTTP fixture, replacing a
completed task ID or replacing its source version and matching citation still
produced `status=passed`. A matching byte digest alone cannot establish which
immutable version the worker used.

The regression run before implementation reproduced 12 failures and one
passing matching-version control (114 unrelated cases deselected). These are
source tests with synthetic HTTP responses, not hosted staging receipts.

## Acceptance

1. Capture a valid immutable source-version ID from document creation.
2. Before task admission, require owner A's upload completion to preserve the
   created document ID, version ID and uploaded state.
3. Require every polled task response, including nonterminal responses, to
   match the originally admitted task ID.
4. Require the completed task's selected source and report citation to name
   the original upload version. Retain document ID, filename and exact-byte
   SHA-256 checks, model accounting and both owner-isolation directions.
5. Reject missing or malformed identity, changed upload identity, and a
   self-consistent but different source version without publishing success.
6. The unchanged matching source/task path still produces the existing
   receipt, with `document_version_id` copied from the original upload.

Use the canonical `test_staging_day2_execution.py` suite and adjacent Day 2
acceptance, archive, restore, freeze and API tests with the locked coworker
dependencies. Save JUnit output and run `scripts.mandatory_test_gate` for the
required modules. Inspect exact final-head CI and independent review before
claiming repository integration.

## Authority and operation

The change introduces no new credentials, destinations, budget, retries,
cancellation behavior or provider authority. Existing task timeouts and
release/identity guards remain in place. Production activation is not part
of this task.

Read-only provider inventory on 6 December 2026 (Asia/Dhaka) still found
PostgreSQL 17.11 at `0070`, a private empty bucket, zero Auth/application
users and zero worker registrations. Render has no persistent staging
worker and its staging API remains on the 14 November deployment. Those
observations do not authenticate a current runtime or establish a freeze.

Hosted execution requires dated Founder/release-operator authority, the
original database and empty-bucket baseline, approved isolated restore
destinations, a reviewed aligned API/worker/schema, scoped protected
credentials, two managed synthetic owners and the approved model budget.
The same approved release must then supply independently observed hosted
private-byte, recovery and restore receipts.

## Completion evidence

| Level | Status | Evidence |
| --- | --- | --- |
| Implemented | Yes | Task/upload/source identity checks and regressions |
| Repository-verified | Pending | Exact final-head checks and independent review required |
| Staging-verified | Blocked | Operator prerequisites above are absent |
| Production-qualified | No | No operated qualification collected |
| Activated | No | No capability or deployment changed |

The complete execution module passed 127 tests. The mandatory Day 2 CI group
passed 616 tests with zero failures or skips; all 13 required-module JUnit
gates passed. Automated source review found no actionable findings. The
broader Python suite uses CI's separate `ci-runtime-imports` dependency group;
its result and exact-head GitHub checks are recorded in the corresponding PR.

Separate disposable verification passed 21 migration tests on PostgreSQL
17.11, 21 on PostgreSQL 18.7, seven PostgreSQL 18 worker drain/registry rollback
checks, and five Temporal legacy-replay checks, all without skips. The replay
fixtures are synthetic histories from the frozen legacy workflow, not an
archived operated history corpus. Local PostgreSQL bundles omit `pg_dump`
and `pg_restore`; native archive proof must come from the existing CI job or
the approved isolated restore operation, not this local rehearsal.

Final source revision and review disposition are recorded in `PROGRESS.md`
and the corresponding PR. Next action is exact-head CI and independent
maintainer review, followed by the separately authorized hosted sequence.
