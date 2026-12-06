# RUKH-01C — reviewed conversation, work and usable result

- Objective and user-visible behavior: preserve the latest complete user instruction when proposing a task, retain only current unambiguous earlier preferences, resolve a follow-up to an eligible completed assistant reply, and expose verified private outputs in the originating conversation.
- Dependency tasks and current evidence: Package 01A restores safe task retries; Package 01B repairs the Writing/project round trip. Existing conversation admission, source and memory pins, Runtime v3, activity cursors and task artifacts are reused.
- Base branch/SHA: `main`, `6eed8b6206e48e69e6acb2df120baa18dea9e9c2`, refreshed through GitHub on 6 December 2026 (Asia/Dhaka).
- Work branch: `fix/rukh-01c-reviewed-journey-20261206`; draft PR pending verification.
- Existing interfaces: `ConversationTaskBriefService.propose/validate`, `TaskBrief`, canonical reviewed digest, `ConversationDispatchService`, owner-scoped task/artifact reads and `ConversationRunStatus`.
- Files: `services/coworker/conversation_task_briefs.py`, `services/coworker/agent_planning_model.py`, `services/coworker/agent_router.py`, `tests/test_conversation_reviewed_briefs.py`, `tests/test_core_agent_router.py`, `tests/test_rukh_reviewed_journey.py`, `apps/web-editor/src/coworker/ConversationRunStatus.tsx`, its existing React test module, the existing `coworker-agent-continuity-browser.mjs` entry, `.github/workflows/ci.yml`, this contract and `PROGRESS.md`.
- Compatibility: no migration, new ledger, tool authority or changes to historical reviewed digests. Optional assistant text is proposal context only; the user reviews the resolved brief and admission persists the same existing canonical snapshot. Existing message references continue to bind user text.
- Effective acceptance limits: at most 12 referenced conversation turns; planner offers at most 20 already-selected source IDs; the reviewed brief selects at most 5 sources and 10 exact-version memory facts. Proposal input is at most 24,000 UTF-8 bytes; canonical reviewed snapshot is at most `min(16,000, max_agent_context_bytes)` bytes. These limits have different purposes and must not be conflated.
- Acceptance scenarios: whole English/Bangla latest instruction reaches the actual planner boundary; an oversized newest turn fails before provider admission; earlier overridden preferences are not reintroduced; completed ungrounded assistant options can inform a reviewed proposal, but failed/unfinished/grounded replies cannot; identical dispatch/reconnect retains run and artifact identities; the originating conversation exposes actual persisted outputs and fails closed on unavailable owner-scoped reads.
- Reproduction: baseline clips every user turn to its first 1,800 characters. Two-page/British instructions followed by four-page/American corrections and a later table request reintroduce the old constraints. Persisted assistant options are absent from proposal context. Conversation run status shows receipt JSON but no direct usable output. Genuine Bangla report requests are unsupported because the report route recognizes only English keywords.
- Failure outcomes: no tool execution from ordinary chat or a proposal; oversized or ambiguous context remains an explicit error/needs-input; unavailable output reads do not expose download/edit links.
- Verification: focused tests first, package-prescribed Python/frontend tests and builds, browser entry points, real local PostgreSQL/Temporal fixtures with mandatory JUnit gates where available, and immutable PR-head CI. Record exact commands/counts below.
- Boundaries: source/memory owner, version, deletion and expiry checks remain in admission and worker use. This source-selected report journey needs no connected account access; reviewed dispatch currently supplies empty connected-read grants and cannot acquire them from chat. The existing separately authorized connected-read route is unchanged. No send/purchase/deployment authority is introduced.
- Budgets/cancellation: keep provider reservations, whole-turn UTF-8 limits, bounded Runtime v3 calls, durable replay, cancellation finality and stale UI-read suppression.
- Default-off/rollback: preserve existing conversation/runtime capability flags; disable the relevant UI/runtime capability or revert this slice if needed.
- External prerequisites: Package 02/operator owns a frozen matching staging API/worker/schema, synthetic owners, protected provider credentials, and human bilingual/native-output acceptance. Maintainer owns independent PR approval; governance operator owns missing GitHub App inputs.
- Out of scope: new connector grant selection, production activation, hosted operations, paid inference, external messages and whole-roadmap parity claims.

## Completion evidence

| Level | Status | Exact revision / evidence |
| --- | --- | --- |
| Implemented | Yes, on this review branch | Complete bounded proposal context, conservative precedence, Bangla report route and inline persisted output controls |
| Repository-verified | Pending | Final-head local checks and CI required |
| Staging-verified | Not established | Matching operated environment required |
| Production-qualified | Not established | Separate release contract applies |
| Activated | No | Existing defaults and authority unchanged |

- Exact-head CI links: recorded in the implementation PR and Package 01 handoff after publication; local evidence does not substitute for those results.
- Review findings and resolution: independent review found same-turn competing preferences, global resets and later indirect corrections that could restore an old two-page/British fallback. Regressions reproduce each case. The fallback now stops on revision language even without a repeated category, recognizes spelling/dialect changes, and retains only an unambiguous supported preference. Ownership, legacy digest compatibility and whole-turn UTF-8 checks were also reviewed.
- Residual risks: only inference is simulated in the bilingual integration tests; live model quality and operated staging remain unverified. Local Chromium installation is blocked by HTTP 403, so actual Chromium execution is required from hosted CI. Plain-text outputs have a Writing link; editing a report's DOCX directly is not introduced by this slice.
- Next exact action: run the completed three-slice integration, inspect immutable-head application/frontend/browser checks, obtain independent maintainer review, then give the eligible bilingual scenario to the Package 02 operator.

## Reconciled current contract

The checkout contains the current Day 4/Day 5 contracts and schemas; no separate WP04 document was supplied with this package. These existing constants govern the implementation and are not expanded:

| Boundary | Effective limit / binding |
| --- | --- |
| Saved user message | 12,000 characters; full text retained for an offered turn |
| Referenced turns | At most 12 owner-scoped turns, in sequence, with user-text hash binding |
| Proposal source candidates | At most 20 previously selected source IDs offered to the inert model |
| Reviewed selected sources | At most 5 exact owned resource/version pins |
| Reviewed memory | At most 10 exact-version facts, also subject to the configured memory limit; explicit empty selection supplies none |
| Proposal context | Actual serialized JSON at most 24,000 UTF-8 bytes; drop complete oldest turns; reject an oversized latest turn before provider admission |
| Reviewed canonical snapshot | At most `min(16,000, max_agent_context_bytes)` UTF-8 bytes; default configured context limit is 12,288 bytes |
| Ordinary direct chat | Existing separate 32,000-byte context limit; no tool admission |
| Historical assistant reply | Completed and ungrounded only; untrusted proposal context; never included as new authority or a verified source |

The proposed brief resolves any assistant reference before explicit review. The existing digest still binds the reviewed objective, constraints, language, selected source/version pins, relevant user-message references and memory selection. No digest version or historical replay contract changes. A changed binding conflicts; unchanged dispatch reuses its run/outbox.

## Verified implementation behavior

The server no longer clips the latest user instruction at character 1,800. It includes eligible completed assistant replies so a follow-up can resolve an offered structure, but excludes selected-source and grounded replies that might contain revoked excerpts. The deterministic preference fallback is deliberately conservative; ambiguous language remains the model's proposal and the user's explicit review, rather than a restored old constraint.

The Bangla words `প্রতিবেদন`, `রিপোর্ট` and `সারসংক্ষেপ` select the existing private `report.create` capability. Informational questions still take the earlier tool-free branch. No connected read, external action or new permission is added.

`ConversationRunStatus` derives file requests from persisted completed task results. It loads each task through the authenticated client, verifies task identity, terminal state and artifact metadata, and exposes real downloads plus canonical Writing links for text/Markdown files. Model summary URLs are never used. Read failures, cancellation, navigation and account changes suppress stale files; retries perform reads only.

The English/Bangla acceptance test enters through the signed FastAPI endpoints, selects exact source and memory versions, previews and dispatches the same canonical brief, runs the real Runtime/DocumentRunner, verifies all four private native outputs and source provenance, reconnects by activity cursor, and returns an edited private version to the original conversation and project. The real rendered Writing entry is qualified in 01B; the existing Chromium continuity entry covers inline file access and refresh in 01C.

## Local verification recorded before publication

| Check | Observed result |
| --- | --- |
| Original focused context regressions | 8 failed, 4 passed, 42 deselected, zero skips |
| Focused context/assistant/budget/precedence verification | 21 passed, 37 deselected, zero skips |
| Same-turn/reset preference regressions before correction | 4 failed, 54 deselected, zero skips |
| Indirect preference regressions before correction | 3 failed, 58 deselected, zero skips |
| Additional indirect change/make-it regressions before correction | 2 failed, 1 passed, 60 deselected, zero skips |
| Indirect/preference/retained-bound verification after correction | 14 passed, 47 deselected, zero skips |
| Final complete reviewed-brief module, bilingual journey and routing suites | 93 passed, zero skips |
| Broader reviewed/task-brief suites before the final indirect-correction additions | 118 passed, zero skips |
| Bangla request/question routing before correction | 3 failed, 3 passed, zero skips |
| Complete router and multilingual route suites after correction | 28 passed, zero skips |
| New signed English/Bangla native-file journey | 2 passed, zero skips; required-module JUnit gate passed |
| New inline-output React cases before correction | 8 failed, 6 passed, zero skips |
| Inline-output React module after correction | 14 passed, zero skips |
| Web-editor unit suite after UI change and final rerun | 272 passed, zero skips |
| Web-editor TypeScript and production build | Both exit 0 |
| Real PostgreSQL 18 conversation admission/race selection | 4 passed, 34 deselected, zero skips; required-module gate passed |
| Unchanged package-prescribed eight-module Python baseline | 257 passed, zero skips |

These selections overlap and must not be summed as distinct tests. Final integrated counts and exact-head hosted status are recorded in the PR/handoff.

```bash
uv run --locked --extra coworker pytest -q -rs tests/test_conversation_reviewed_briefs.py tests/test_conversation_task_briefs.py tests/test_rukh_reviewed_journey.py tests/test_core_agent_router.py tests/test_core_agent_multilingual_eval.py --junitxml=/tmp/rukh-01c.xml
uv run --locked --extra coworker python -m scripts.mandatory_test_gate /tmp/rukh-01c.xml --required-module tests.test_rukh_reviewed_journey
uv run --locked --extra coworker python -m scripts.mandatory_test_gate /tmp/rukh-01c.xml --required-module tests.test_conversation_reviewed_briefs
npm run test --workspace @shuddho/web-editor
npm run build --workspace @shuddho/web-editor
```

The new journey module is explicitly collected by the existing Day 4 CI step and has its own mandatory no-skips gate. The changed Chromium continuity helper remains part of the existing `node apps/web-editor/test/coworker-browser.mjs` job, which starts the real fixture API and Temporal worker. Hosted tests must run that entry; a syntax check or unavailable local browser is not counted as a browser pass.
