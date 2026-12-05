# P05 — Preserve every Runtime v3 inference attempt

- Objective and user-visible behavior: qualification reports retain failed and interrupted provider attempts. A successful retry cannot hide an earlier failure or turn unknown usage into a complete cost estimate.
- Dependency tasks and current evidence: the existing Runtime v3 recording transport, offline helper tests, live opt-in suite, and Day 8/9 qualification tools exist on main. This task repairs their measurement boundary without operating the live suite.
- Base branch/SHA: `main` / `6eed8b6206e48e69e6acb2df120baa18dea9e9c2`.
- Prior integration base/SHA: `main` / `ae31abda84f08293773bb78d9dea4cfad8122def`, merged normally after published runtime head `f21b627e1c4535f7bd42b3cada153edfa71125f6`. Only the progress log needed manual conflict resolution; both histories and the original implementation/test blobs were preserved. The original reproduction base above remains unchanged.
- Prior integration verification: 24 helpers and 910 bounded offline consumer/release tests passed again on the `ae31abda` merged tree with zero skips; mandatory JUnit, canonical release-contract and diff checks passed.
- Integration base/SHA: `main` / `ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808`, merged normally after published runtime head `7b75456411528622b6dd146f4d2abf0d0b9644b1`. All incoming progress records and the original implementation/test blobs are preserved.
- Integration verification: 24 helpers and 910 bounded offline consumer/release tests passed again on the `ac9d7b0d` merged tree with zero skips; both mandatory JUnit gates, canonical release-contract, Python syntax and diff checks passed. Refreshed exact-head CI and independent review remain required; prior-revision CI remains historical evidence.
- Work branch/PR: `fix/rukh05-inference-evidence`; review pending.
- Existing interfaces to reuse: `RecordingTransport.handle_async_request()`, `summarize_model_calls()`, the existing helper test module, and the Runtime v3 qualification runbook.
- Exact files to create/modify: `scripts/runtime_v3_qualification.py`, `tests/test_runtime_v3_qualification_helpers.py`, `docs/coworker-roadmap/RUNTIME_V3_QUALIFICATION_2026-11-09.md`, this contract, and `docs/coworker-roadmap/PROGRESS.md`.
- New interface signatures / schema and compatibility: no new callable or database schema. Add a boolean `response_complete` to new per-call metadata and its sanitized summary projection. It records complete bounded provider-body capture, before the intentional late-response hold. Existing call records without this field retain the legacy full-response interpretation; they cannot prove that old omitted attempts existed.
- Acceptance scenarios and assertions: timeout then successful retry retains both attempts; partial/oversized HTTP 200 is not a completed success; HTTP errors and cancellation remain counted; exceptions and cancellation propagate; response cleanup and capture limits remain; complete response usage survives cancellation during the intentional hold; known usage from every completed attempt contributes to the total, including failed HTTP statuses; any missing or incomplete attempt usage keeps total tokens and estimated total cost null.
- Reproduction / initial failure: an offline `httpx.MockTransport` timeout followed by a 100-token success produced one recorded call, zero failures, complete usage, and a 200-micro-USD estimate at a 2,000-micro-USD rate. HTTP 500 with unknown usage followed by success also claimed complete usage. Oversized bodies and cancellation produced no call record.
- Expected failure outcomes: missing transport/body evidence remains visibly incomplete; no provider operation, task, or human review is represented as successful by this source fix.
- Tests and required CI commands: locked offline helper tests with a preserved RED run; related economics/evaluator/release tests; `scripts.mandatory_test_gate` over the helper JUnit artifact; Python syntax and `git diff --check`. Exact-head GitHub CI and independent review remain separate gates.
- Secrets / owner / grant / approval / egress boundaries: new records contain only existing configured model/kind, HTTP status, response completeness, numeric usage, and elapsed time. Never retain raw error text, URLs, headers, request/response bodies, or credentials. Tests use an in-memory HTTP transport.
- Budget / timeout / cancellation / revocation behavior: change observation only; no extra attempt, retry, provider switch, timeout, paid call, cancellation suppression, or authority change.
- Default-off gate and rollback: live qualification remains opt-in; capability flags and deployment configuration remain unchanged. Reverting this source commit restores the earlier collector behavior.
- External prerequisites: independently approved model budget/credentials and operator execution for live measurements; authenticated C/D qualification evidence and exact-head review for release. None are supplied by synthetic tests.
- Out of scope: evidence-file publication, private holdout operation, hosted migration/deployment, telemetry activation, live provider measurements, pilot admission, and production activation.

## Completion evidence

| Level | Status | Exact revision / evidence |
| --- | --- | --- |
| Implemented | Yes | Attempt records and all-attempt usage accounting on this branch |
| Repository-verified | Local checks passed; exact-head CI pending | 24 helper tests and 910 bounded offline tests, zero skips |
| Staging-verified | Not run | Requires authorized operator execution |
| Production-qualified | No | Release gates remain separate |
| Activated | No | No capability or cohort change |

- Test pass/fail/skip counts: initial RED had 15 failures and 7 passes; parser compatibility RED had 2 failures; GREEN has 24 helper tests and 910 bounded offline consumer/release tests passing with zero skips. The mandatory helper JUnit gate, canonical release-contract check, Python syntax, and diff-whitespace checks pass.
- Exact-head CI links: pending publication.
- Review findings and resolution: bounded HTTP error-body JSON parsing could introduce a recursion/integer-conversion exception; both regressions were reproduced before treating unparseable usage as unknown. Independent review remains pending.
- Residual risks: the transport records observed metadata, not provider invoice charges, output quality, or live recovery proof. Legacy files cannot recover attempts the old collector omitted.
- Next exact action: publish the review branch, inspect required exact-head GitHub checks, and obtain independent review. Operated measurements require separate approved execution and preserve earlier artifacts.
