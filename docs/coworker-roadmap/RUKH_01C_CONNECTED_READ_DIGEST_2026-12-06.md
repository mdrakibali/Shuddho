# RUKH-01C — connected-read review digest foundation (6 December 2026)

- Objective: bind explicitly selected connected-read grant identities and contract versions to a versioned reviewed digest, without admitting any connected read yet.
- Base: main `3ab63b77c91ea11ae5bb0d166b2fae3b6c314177`. Branch: `fix/rukh-01c-connected-read-digest-20261206`.
- Existing interfaces: `canonical_brief_digest`, `AgentRunCreate.connector_read_grant_ids` (maximum four), `PermissionGateway.validate_read_grant_in_session`.
- Scope: internal typed grant pin and digest primitive; tests. No public request schema, API, worker, authority, or capability flag change.
- Compatibility: absent/empty pins preserve exact historical v1/v2 digest bytes. Nonempty pins require explicit memory selection and version 3, preserve order, reject duplicates/extra fields/invalid versions/over-limit input, and count toward the same UTF-8 budget. Digest equality is not authorization.
- Reproduction: actual source schema rejects proposed explicit pin selection for both English and Bangla (2 failures, 2 no-grant controls passed). This is a schema-only probe, not a full API reproduction. The internal digest regression on the unchanged source reported 16 failed, 1 passed (unsupported keyword). The fixed isolated source reported 17 passed, zero skipped/failures, including compatibility, language, identity/version/order/project, malformed input, byte-budget and closed public schema checks.
- Commands: `python -m pytest -q -rs tests/test_reviewed_connector_grant_digest.py`; repeated with `--junitxml=/tmp/rukh-01c-probe/green.xml`; `python -m py_compile services/coworker/task_brief_schemas.py tests/test_reviewed_connector_grant_digest.py`. Pydantic 2.13.5. Exact original source blobs matched GitHub: task schema c164d7301da74be3ce583483973de5e7a8315b18, goal schema 7a32a21ff9b2aace924c37c7f30bd3846b385c68. Tested replacement 899e4f90c5a194d0faaf7d344d56048f462efa62; test blob 2b48f991215fc543e1ef5c30324b6d45e139f91a. Local full checkout unavailable: git ls-remote failed DNS, Temporal dependency absent. No full-repository pass claimed.
- Next slice: add separately user-selected pins to preview and dispatch, not model TaskBrief; resolve grant in same admission transaction through gateway; bind exact owned project and immutable reviewed grant/version. Preserve old replay, reject changed digest or grant selection, and revalidate at use and after revocation/expiry. Extend stored review context reader for v3 before persisting any v3 run. Exercise public signed HTTP, PostgreSQL races, runtime planner, and actual UI. Existing grant rows have no project column; establish project scope via existing authoritative project/conversation binding rather than inventing a grant field. Verify selected/unselected, foreign owner/project, invalid version, purpose, revocation, expiry, duplicate dispatch, cancellation, ordinary chat without tools, separate consequential approval. Do not relax current empty-grant admission until these pass.
- Mandatory broader verification remains pending, including focused Coworker, frontend and browser checks on final head. No provider, hosted or production operations.

| Level | Status |
|---|---|
| Internal digest primitive | Implemented; 17 isolated focused tests passed |
| End-to-end reviewed connected read | Not implemented |
| Repository verification | Pending exact-head CI and independent review |
| Staging / production qualification / activation | Not established / NO-GO / no |

First release gate is still governance: [exact-main CI](https://github.com/rumman52/Shuddho/actions/runs/47646289057) fails for missing protected App inputs and inadequate native ruleset. Repository owner must repair; staging and independent evaluation remain separate.
