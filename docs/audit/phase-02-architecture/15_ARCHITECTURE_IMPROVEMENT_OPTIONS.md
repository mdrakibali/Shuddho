# 15 — Architecture improvement options

## Scope ও decision criteria

Recommendations provisional। ডিসেম্বর ২৬-এর আগে demo stability, user data integrity, recovery ও rollback মূল্যায়ন করা হয়েছে। Source evidence [issue register](14_ARCHITECTURE_ISSUE_REGISTER.md)-এ। Build/hosted qualification এবং precise schedule feasibility unresolved।

| Option | Benefits ও trade-offs | Complexity / risk / recommendation |
|---|---|---|
| A — Preserve current architecture | Keep same compositions, rules/ML fallback, provider adapters, owner scopes, DB/outboxes, Temporal workflow versions, private artifact boundaries and Vite/legacy entry points. Fixtures and bounded defect fixes only when approved। Low deployment surface, existing debt remains। | ছোট incremental per fix, কম–মাঝারি regression। December 26-এর আগে default recommendation। |
| B — Incremental improvements | Introduce explicit contract ownership and stream-specific transport, align app state/readiness, split construction/persistence interfaces as evidence warrants। Extract typed client shared package in bounded slice and isolate legacy adapter semantics। | মাঝারি, release context/fixture prerequisites। Narrow A01/A02/A05/A06/A07 work realistic if verified; wider shared package ownership after event। |
| C — Larger structural refactoring | Separate composition/runtime modules or app dependency graph after measuring change coupling and upgrade limitations। Explicit compatibility and migrations for persisted workflows, source refs, auth and manifests। | উচ্চ migration risk, full task/history replay and architecture tests required। Defer, business case and dependency impact needed। |

## Before December 26

- Preserve local Bangla rules/spelling, exact spans, provider diagnostics, explicit DeepSeek/Gemma selection, private file provenance and approval/claim semantics। Preserve old workflow histories, operator flags and owner-scoped recovery। [AI paths](06_AI_NLP_LLM_ARCHITECTURE.md) · [Workflow](08_WORKFLOW_ARCHITECTURE.md)
- Establish demo route+capability matrix and run representative non-production fixtures after authorization। Prioritize A01 unexpected model admission and A02 recurrence terminal mismatch. For actual intended demo surfaces verify A05 chat SSE and A07 extension edit integrity; A06 same-owner refresh and A04 expiry/availability are strong smoke scenarios. A12 clear truncation disclosure fits UI validation; end-to-end quality changes later। [Register](14_ARCHITECTURE_ISSUE_REGISTER.md)
- Required preconditions are exact branch/lock identity, authorized isolated inputs and explicit demo feature selection। Suggested acceptance covers representative Bangla writing fallback, signed conversation, durable result, verified download, approved/no-mutation fake-provider path and repeated occurrence. Hosted readiness remains a separate decision। [Phase 03 plan](17_NEXT_AUDIT_PLAN.md)

## After December 26

- Consolidate typed API client ownership outside app internals, starting with measured import fan-out। Keep auth transport, standalone routes, history and handoff intact. Medium complexity/risk; require build and browser parity first (A03/A13)।
- Isolate legacy gateway contracts and ephemeral paths. Retire only with consumer/traffic evidence and tested compatibility. Medium complexity, risk to extensions/legacy Next; confirm configured upstream and response expectations (A08/A09)।
- Investigate scheduling linkage/notification interleaving and outbox loop isolation. Make cross-store/object lifetime policy explicit. Requires failure injection, migration/replay review, preservation of idempotent receipts (A04/A10/A11)।

## Long-term

Bound use-case ownership and clarify public/demo versus authenticated state; version contracts before large extraction। Establish separate process readiness indicators and user-facing state model tied to durable projection; retain deterministic authorization and current stores/workflow engine. Evidence from usage, actual rollback, incident logs and qualitative outputs should govern whether larger boundaries give meaningful benefits. [Runtime topology](13_RUNTIME_DEPLOYMENT_TOPOLOGY.md) · [Data flow](09_DATABASE_DATA_FLOW.md)
