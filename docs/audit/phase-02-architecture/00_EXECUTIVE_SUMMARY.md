# 00 — Executive summary

## Architecture verdict

**Rukh AI একটি hybrid architecture।** FastAPI process-এ Bangla writing এবং feature-gated Coworker modular domains, পৃথক Temporal worker-এ durable task/agent/action/schedule execution, private object storage ও dedicated render/browser/sandbox boundaries। Legacy Node gateway ও Next web পৃথক compatibility applications। Modern Vite shells independently buildable হলেও shared internal imports আছে। [System architecture](01_SYSTEM_ARCHITECTURE.md) · [Application matrix](02_APPLICATION_ARCHITECTURE.md)

| Journey | Current source path |
|---|---|
| Writing | Textarea/highlights → debounced immutable snapshot → /api/check → local dictionary/rules/optional ML → optional DeepSeek/Gemma → exact spans, preview ও diagnostics। User apply-এর সময় text আবার verify হয়। [Request lifecycle A/B](05_REQUEST_LIFECYCLES.md) |
| Conversation ও agent | Supabase session → verified bearer ও owner account → durable message/brief। Direct chat process-backed reply; reviewed/direct tasks persist DB outbox → Temporal → bounded typed agent or skill activities → receipt/results → DB-derived SSE/poll। [Agent](07_AGENT_ARCHITECTURE.md) · [Workflow](08_WORKFLOW_ARCHITECTURE.md) |
| Persistence ও memory | PostgreSQL metadata, Temporal history, private object bytes, writing SQLite/profile, process-local cache ও browser draft distinct। Owned structured facts/proposals versioned and bounded retrieval supports planner/drafts; direct chat bounded transcript/attachments। [Data](09_DATABASE_DATA_FLOW.md) · [Memory](10_MEMORY_ARCHITECTURE.md) |
| Documents ও artifacts | Two-stage verified source upload, runner extraction/draft/render, expected files/manifest, hash readback, SQL-published metadata, authorized download বা text copy handoff। Version browse/trash restore partial। [Artifacts](11_DOCUMENT_ARTIFACT_ARCHITECTURE.md) |

## Strengths, risks ও priorities

Local Bangla fallback ও exact-span validation, owner-scoped authorization and version pins, durable outbox and receipts, approval separation, private object readback এবং versioned workflows সংরক্ষণের মতো শক্তি। Runtime v3, scheduled tasks, browser/code, connector actions ও model features flag-dependent। Checkout/travel registration incomplete; standalone deployed identity unverified। [Agent L15](../../../services/coworker/workflow.py#L15) · [Artifact readback L300](../../../services/coworker/runner.py#L300) · [Capability analysis](07_AGENT_ARCHITECTURE.md)

**১৫ findings** — Critical ০, High ৩, Medium ৮, Low ৩, Informational ১। High entries: includeLLM/config precedence contradiction, recurring overlap considers terminal runs active, extension stale/offset apply data integrity। Additional verified boundaries: chat SSE prebuffers full body, expired uploaded files still appear, same-owner session callback clears editor library, reciprocal app imports। Notification race ও worker/startup propagation runtime investigation items। [Issue register](14_ARCHITECTURE_ISSUE_REGISTER.md)

২৬ ডিসেম্বরের আগে current stack and safe defaults ধরে lightweight fixtures ও bounded confirmed fixes prioritize করুন। Recurring, chat ও extension journeys-তে কোন risk demo-তে প্রাসঙ্গিক তা আগে নির্ধারণ করুন। Larger app/package extraction, legacy retirement ও deeper persistence/recovery redesign পরে। [Options](15_ARCHITECTURE_IMPROVEMENT_OPTIONS.md) · [Phase 03 plan](17_NEXT_AUDIT_PLAN.md)

## Verification boundary

main 1b3ea3b39dcf7559c8fe9d69fa82eca01923015e এবং আগের package-lock.json diff Phase 01 baseline-এর সঙ্গে মেলে। তিন read-only specialist workstream-এর findings main agent source-এ মিলিয়েছে। Source, local Git ও checked-in configs reviewed। Builds, tests, Mermaid rendering, deployments, migrations, hosted CI status, actual database contents, paid inference, external actions ও failover exercised হয়নি। Phase 01-এর Tiptap description Phase 02-তে manifest/helper এবং actual textarea runtime আলাদা করে clarify করা হয়েছে। [Frontend report](03_FRONTEND_ARCHITECTURE.md) · [Central diagrams](16_ARCHITECTURE_DIAGRAMS.md) · [Audit progress](../AUDIT_PROGRESS.md)
