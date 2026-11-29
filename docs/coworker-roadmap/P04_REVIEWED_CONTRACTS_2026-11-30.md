# Work Package 04 — reviewed message references and explicit memory pins

Status: source candidate, not full qualification or hosted acceptance.

## Contract evidence
- Original [10 November completion plan](https://docs.google.com/document/d/1JvuAYTmP-0pp7VhOGdV4YnMYLvv0vffuRBqJ0P8Pd8E/edit) specifies up to 12 relevant message IDs and 10 explicit memory pins subject to a lower configured limit.
- [#730](https://github.com/rumman52/Shuddho/issues/730) repeats the message-ID requirement. [#731](https://github.com/rumman52/Shuddho/issues/731), [#723](https://github.com/rumman52/Shuddho/pull/723) and [#956](https://github.com/rumman52/Shuddho/pull/956) describe exact memory selection and configured cap enforcement; no explicit approved 10-to-20 replacement was found in the inspected history.
- [#740](https://github.com/rumman52/Shuddho/pull/740) already implements current-constraint precedence; extend the regression rather than rewrite the filter.

## Source changes
- New explicit message references are bounded UUIDs; the server resolves exact owner/conversation/sequence and text hash, binds them to the existing canonical UTF-8 digest, stores them in existing reviewed JSON, and rechecks them at dispatch and worker use. Model-proposed IDs cannot exceed the server-provided history. The existing reviewed form shows the references and invalidates preview on selection edits.
- Omitted references retain the historical digest byte format. Explicit empty message selection is distinct from omission; origin message and sequence remain bound regardless. Explicit memory cap is ten; lower configured limit still applies. Namespace-only legacy retrieval keeps its existing configuration. Previously persisted explicit selections above ten fail closed at use time; no persisted runs were rewritten. Historical over-cap API replays are not grandfathered, and this compatibility decision needs independent review.
- Existing Day 5 and Day 6 regressions extended for constraint retention, later preference reuse, a selected private document, multi-turn review, native artifact MIME/hash/readability and zero external action/proposal records. Existing Day 3 grounding and exporter code left intact.

## Evidence and qualification
- Initial main `0305ee691afd970bfd2cce544ec1f44f1a0b25cd`. Test-first commits `d1f86d2efd3288c19b6edf085ff92bdc5f451bec`, `1d8c4278534f7d76681295e7fed15a8c9f57154f`, `45c16b2ce8cd2c82b91f91aa5460aafccb497058`. Initial isolated RED: Python 3 failed / 1 passed; Node 3 failed / 1 passed; zero skips. The test-first PR CI was cancelled; not a completed CI RED receipt.
- Main advanced to `40d660ba828a073bf25cebf0425783b9c3b63ad3`; no overlapping changed paths. Merge into feature branch only at `57d0ebc29e2eaef2ade530c47fbbc3da88c2e9b6`; all 14 WP04 file blobs verified unchanged.
- Isolated exact-blob GREEN: schema `c164d7301da74be3ce583483973de5e7a8315b18`; frontend memory helper `7f71d9ca87c42ef8a57a02899a00b9f8e1c2f13e`. Python 8 passed (original 4 + 4 digest/boundary checks), Node 4 passed; exit codes 0, zero skips. Local pytest 9.0.2 differs from project constraint; this is not a full checkout or locked-environment qualification.
- Draft [PR #981](https://github.com/rumman52/Shuddho/pull/981) requires fresh exact-head CI, focused Day 3–6 and full Coworker qualification, frontend build/browser checks, and independent review. No approval or live acceptance claimed.
- Local GitHub DNS resolution failed, and ProductOS personal GitHub discovery is not connected. Live staging is assigned to Work Package 03. No production activation, paid provisioning, live DDL, telemetry transmission, external email send, or protected merge performed.
