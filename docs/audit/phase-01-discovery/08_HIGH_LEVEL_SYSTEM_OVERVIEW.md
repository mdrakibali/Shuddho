# 08 — High-level system overview

Diagram-এ source/config-এ পাওয়া call path দেখানো হয়েছে। Optional edges চালু হতে flags, credentials, provider ও worker readiness প্রয়োজন।

```mermaid
flowchart LR
    V["Vite shell · apps/web-editor"] --> W["Writing UI · apps/editor + web-editor"]
    V --> C["Coworker UI · apps/coworker + web-editor"]
    X["Chrome extension"] --> A["Python FastAPI"]
    N["Legacy Next web"] --> G["Legacy Node gateway"]
    G --> A
    W --> A
    C --> S["Supabase Auth"]
    C -->|Bearer| A
    A --> L["Bangla analysis · rules / spell / optional ML"]
    A --> P["DeepSeek / explicit Gemma review"]
    A --> R["Coworker /api/v1 · gated"]
    R --> D["SQLAlchemy / PostgreSQL · metadata and outbox"]
    R --> O["Private local / S3 bytes"]
    D --> K["Coworker dispatcher / worker"]
    K --> T["Temporal workflows & schedules"]
    T -->|Activities| K
    K --> O
    K --> Y["Drafting / planning / Tavily / rendering"]
    R --> B["Browser and sandbox brokers"]
    B --> Z["Dedicated browser / sandbox workers"]
    K --> H["Approved provider actions"]
```

Diagram references [Shell L12](../../../apps/web-editor/src/WorkspaceShell.tsx#L12) · [FastAPI L324](../../../services/api/shuddho_api/app.py#L324) · [Node orchestrator L46](../../../apps/api/src/services/orchestrator.ts#L46) · [Coworker container L51](../../../services/coworker/container.py#L51) · [Worker L251](../../../services/coworker/worker.py#L251) · [Storage L200](../../../services/coworker/storage.py#L200) · [Coworker Compose L18](../../../infra/compose.coworker.yml#L18)

## আটটি source trace

| Flow | Source trace ও verification boundary |
|---|---|
| 1. Writing correction | Editor debounce/abort → client POST /api/check → FastAPI normalize request → AnalysisPipeline normalize, rule/spell, optional detector/corrector, rank/validate → canonical suggestions → UI। Local check-এর backend rule precedence Observation 02-এ। [Editor L556](../../../apps/web-editor/src/App.tsx#L556) · [Client L317](../../../apps/web-editor/src/lib/api.ts#L317) · [API L503–531](../../../services/api/shuddho_api/app.py#L503) · [Pipeline L101–145](../../../services/analysis/shuddho_analysis/pipeline.py#L101) |
| 2. LLM-assisted writing | Deep AI Review → /api/check অথবা async /api/llm/review (POST + GET status) → configured DeepSeek JSON অথবা explicit Gemma structured transport → span validation ও merged suggestions → corrected preview, assessment/warnings। Sync ও async দুই পথেই provider input-এর default cap 5,000 chars। Async jobs process-local। /api/rewrite local RewriteService-এর অন্য path। [API L574](../../../services/api/shuddho_api/app.py#L574) · [L768](../../../services/api/shuddho_api/app.py#L768) · [L1352](../../../services/api/shuddho_api/app.py#L1352) · [L1406](../../../services/api/shuddho_api/app.py#L1406) · [Async execution L1496](../../../services/api/shuddho_api/app.py#L1496) · [Rewrite L853](../../../services/api/shuddho_api/app.py#L853) |
| 3. Authenticated Coworker task | Supabase session → API JWT issuer/audience validation → owner/account/workspace ও optional cohort check → /api/v1/tasks with Idempotency-Key → task/steps/outbox transaction → dispatcher starts skill workflow → list/detail/SSE and cancellation। [Auth L76](../../../services/coworker/auth.py#L76) · [API L89](../../../services/coworker/api.py#L89) · [L2719–2773](../../../services/coworker/api.py#L2719) · [Task repository L1495](../../../services/coworker/repository.py#L1495) · [Outbox dispatch L450](../../../services/coworker/worker.py#L450) |
| 4. Agent run | /agent-runs বা conversation task brief/dispatch → owner-scoped persisted run/outbox → workflow v1/v2/v3 selection → core router + deterministic/model plan → typed tool, budgets, receipts and before/after durable boundaries। Runtime v3-এ decide → execute/wait/approve → commit/fail activities। Direct chat reply/SSE পৃথক path। [API L1935–1999](../../../services/coworker/api.py#L1935) · [L2071](../../../services/coworker/api.py#L2071) · [Agent repo L751](../../../services/coworker/agent_repository.py#L751) · [Workflow L16](../../../services/coworker/workflow.py#L16) · [Worker L257](../../../services/coworker/worker.py#L257) |
| 5. Generated artifact | File/source → runner extract + optional research → structured draft → subprocess export → manifest validation + content-addressed private object write → bytes/digest/source readback → durable artifact record → owner-checked download বা short-lived reference। [Runner L30](../../../services/coworker/runner.py#L30) · [L248–345](../../../services/coworker/runner.py#L248) · [Repo L2130](../../../services/coworker/repository.py#L2130) · [API L2776](../../../services/coworker/api.py#L2776) |
| 6. Memory | /memory ও /memory-proposals → owner/workspace typed fact/revision/consent persistence → selection under context policy → eligible planner/chat context। Retrieval freshness ও revocation runtime validation pending। [API L975](../../../services/coworker/api.py#L975) · [Memory L115](../../../services/coworker/memory_repository.py#L115) · [Context L635](../../../services/coworker/context.py#L635) |
| 7. Human approval | Model/tool proposal বা UI prepare → ExternalAction preview ও digest → authenticated exact review/approve/cancel → durable claim/permission gateway → Temporal approved action → provider অথবা reconcile result। Separately gated reviewed code path-এর boundary আলাদা। [Approvals L26](../../../services/coworker/approval_boundary.py#L26) · [API L2586](../../../services/coworker/api.py#L2586) · [Action repo L1219](../../../services/coworker/action_repository.py#L1219) · [Worker L415](../../../services/coworker/worker.py#L415) · [Workflow L118](../../../services/coworker/workflow.py#L118) |
| 8. Recurring task | Goal বা /automations admission → revisioned automation/outbox → Temporal Schedule reconciler → occurrence workflow → profile-specific internal reminder বা reviewed agent run → notification outbox/delivery। Connector events-এর পৃথক ledger path আছে। [API L683–875](../../../services/coworker/api.py#L683) · [Scheduler L30–122](../../../services/coworker/automation_scheduler.py#L30) · [Workflow L92](../../../services/coworker/workflow.py#L92) · [Occurrence L2184](../../../services/coworker/automation_repository.py#L2184) |

Writing feedback/preferences SQLite-এ ও writing async jobs Python process memory-তে থাকে। Coworker metadata PostgreSQL, generated bytes private object storage এবং workflow history Temporal-এ থাকে। Coworker dev/test path SQLite-ও গ্রহণ করে। Hosted durability, migration state, replay এবং retention এখনও independently অযাচাইকৃত। [Feedback L61](../../../services/feedback/shuddho_feedback/store.py#L61) · [Writing state L358](../../../services/api/shuddho_api/app.py#L358) · [Database L5](../../../services/coworker/database.py#L5) · [Coworker settings L924](../../../services/coworker/config.py#L924)
