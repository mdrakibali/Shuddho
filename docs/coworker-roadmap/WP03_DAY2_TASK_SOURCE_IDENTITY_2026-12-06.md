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

## Current-main synchronization — 6 December 2026 (Asia/Dhaka)

The existing [PR #1031](https://github.com/rumman52/Shuddho/pull/1031) now
integrates main `ae31abda84f08293773bb78d9dea4cfad8122def` with its prior head
`dfa798cfd32d9618fc0c883ef69765c47ee52862`. Main includes the merged
[#1027](https://github.com/rumman52/Shuddho/pull/1027) schema boundary at
`8a9158c4ff05e2e3abca1e41569ed46ad4a637ec` and
[#1029](https://github.com/rumman52/Shuddho/pull/1029) complete restored-object
readback at `ae31abda84f08293773bb78d9dea4cfad8122def`. The sole merge conflict
was the independently prepended `PROGRESS.md` entries; both are preserved.
The task/upload/source identity implementation and its regression tests are
unchanged by this synchronization. This continuation uses the existing PR
and does not merge it into main.

### Verification of the combined source

The locked Coworker dependency environment ran the 13-module Day 2 CI group
plus `tests/test_staging_days3_6_acceptance.py`: **1,202 passed, zero skips**
(621 Day 2 cases and 581 Days 3–6 cases). All 14 required-module JUnit gates
passed, as did both guarded Day 2 CLI help commands, affected Python
compilation and `git diff --check`. The first attempt encountered a full local
workspace volume: 1,200 passed, one temporary-file setup error and one
private-object fixture write failure. The unchanged suite passed after
placing temporary fixtures on `/tmp`; no source change or hosted-storage
conclusion is attributed to that infrastructure failure.

At the inspected main SHA, [CI run 47557842591](https://github.com/rumman52/Shuddho/actions/runs/47557842591)
provides the following separate evidence:

| Check | Observed result | Limit |
| --- | --- | --- |
| [PostgreSQL compatibility job](https://github.com/rumman52/Shuddho/actions/runs/47557842591/job/145792192439) | 21 migration tests on PostgreSQL **17.12**, 21 on **18.7**, 22 native archive/isolated-restore tests, and 261 worker/transaction/rollback tests; mandatory module gates passed with zero skips | Disposable CI databases and synthetic data; the PG17 minor differs from hosted 17.11 |
| [A-03 replay step in Coworker](https://github.com/rumman52/Shuddho/actions/runs/47557842591/job/145792192416) | Five tests, zero failures/errors/skips; downloaded artifact ZIP SHA-256 `a3fe139fa742c3ae50e8d2655e2a0960689062217fe02ad5f96e5d7f57d9150d` matches GitHub metadata | Two synthetic legacy histories generated from frozen workflow source `b6e57dd8f378b0b878c66fd6ef8ceb1d09dbcb4d`; not an archived operated history corpus or a deployed mixed-version drain |
| General tests, frontend and browser | Passed at the inspected main SHA | Does not establish API/worker deployment parity or human language acceptance |
| [Governance audit](https://github.com/rumman52/Shuddho/actions/runs/47557842591/job/145792192133) | Failed before token creation: both `V01_RULESET_APP_CLIENT_ID` and `V01_RULESET_APP_PRIVATE_KEY` are missing | The repository/environment administrator must provide the approved App inputs; this continuation does not change governance or supply credentials |

The full main Coworker job was still running at this checkpoint, although
its A-03 step had completed. These results are main-baseline evidence. The
new PR head requires its own exact-head CI and independent maintainer review;
neither is inferred from an older run. PR #1031 had no recorded reviews or
review threads before this update. Its earlier run's merge gate rejected
the then-draft state; the subsequently started readiness run is a separate
observation.

### Read-only hosted inventory and missing operator inputs

Read-only Render and Supabase queries on 6 December independently observed:

- Supabase `shuddho-staging` is PostgreSQL **17.11**, with Coworker schema
  **`0070`**. Auth users, application accounts, tasks, Agent runs, registered
  workers, worker claims, documents, artifacts and automations each have zero
  rows. The `shuddho-coworker-staging` bucket is private with zero objects.
- Render's [staging API](https://dashboard.render.com/web/srv-dav98otg1s2s73cod4gg)
  is still deployment `dep-dbsbon4r5hns73b3dv9g`, source
  `0e0b662fad0a02817a79a4514abba8f94e0ad022` from 14 November, on the free
  web-service plan with auto-deployment disabled. The confirmed workspace
  inventory has no persistent background worker.

This empty inventory is **not** the original database/object baseline
attestation, an archive checksum, a restore receipt, or an authenticated
two-owner workflow. Preserve the original `0070` archive and explicit empty
object baseline through the existing Phase 0 tools **before** authorized
synthetic seeding or migration. Later nonempty task-byte restore evidence
is separately required; never substitute the zero-object baseline for it.

| Owner | Exact missing input or action |
| --- | --- |
| Repository/environment administrator | Approved GitHub App client ID/private-key references for `v01-governance`, followed by the live governance audit; no weakened gate |
| Founder and operator C | Distinct dated decisions binding the exact reviewed source/build, approved staging services, worker region/plan, bounded spend/duration/provider attempts, original backup custody, rollback owner/procedure and approved operation window |
| Authorized restore operator, independently checked by D | Separately approved database and private bucket fingerprints plus restored HTTPS API-origin hash; original archive/attestation and post-task archive; actual isolated restore and full byte/owner readback |
| Runtime/secret operator | Protected database, S3 and Temporal credentials; authorized persistent worker; source/build/schema/model/queue and runtime-manifest-v3 parity for the API and workers; immutable prepare/deploy/verify freeze |
| Synthetic-account and model-budget owners | Two distinct managed synthetic identities with protected valid tokens; exact approved model configuration and cost/attempt budget; authorized workflow, interruption/drain/rollback observations and retained evidence |
| Independent reviewer D / maintainer | Review the original authority and evidence, exact final-head source/CI, and the real hosted observations; automated source tests do not provide this approval |

Hosted backup/restore, aligned deployment, two-owner private output, worker
recovery and release freeze remain **BLOCKED_OPERATOR**. No staging DDL,
account creation, object writes, provider/model calls, credential edits,
deployment, worker operation or production activation occurred in this
continuation. The next source step is exact-head CI and independent review
of this synchronized PR; the next hosted step remains the authorized
original-state preservation sequence, not qualification from empty counts.
