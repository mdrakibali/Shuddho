# 00 — Executive summary

**Rukh AI হলো Bangla-কেন্দ্রিক writing assistant এবং authenticated AI Coworker-এর একই product ও codebase।** Writing foundation-এ local spelling, dictionary, grammar/punctuation/spacing rules ও configured LLM review আছে। Coworker source-এ conversations, tasks, planning, research, file artifacts, approvals, memory, goals এবং recurring automation রয়েছে। Capability flags, provider configuration ও worker readiness ব্যবহারকারীর access নির্ধারণ করে। [Writing API L503](../../../services/api/shuddho_api/app.py#L503) · [Coworker API L81](../../../services/coworker/api.py#L81) · [Settings L260](../../../services/coworker/config.py#L260)

| প্রশ্ন | Phase 01 finding |
|---|---|
| কোন frontend কী করে? | Configured Vercel target apps/web-editor shell, যার entry /coworker এবং /writing-এ @rukh/coworker ও @rukh/editor ব্যবহার করে। দুটি app-এর standalone Vite builds-ও আছে। Next.js apps/web ও Node apps/api local/legacy pair। Chrome MV3 build আলাদা writing surface। [Application inventory](05_APPLICATION_INVENTORY.md) |
| মূল backend কী? | FastAPI writing API ও conditional Coworker routes। Writing local analysis, process-local async review ও SQLite feedback/preferences। Coworker durable records/outbox, PostgreSQL, Temporal worker এবং private local/S3 store। [System flows](08_HIGH_LEVEL_SYSTEM_OVERVIEW.md) |
| কোন AI stack? | Local Bangla NLP, optional PyTorch/SentencePiece। DeepSeek default, explicit Gemma adapter, distinct Coworker planning/drafting/reply adapters, typed agent runtime ও Tavily research। [Technology stack](06_TECHNOLOGY_STACK.md) |
| কী source-level implemented? | Writing/editor foundation এবং gated task/run, artifact, approval, memory, browser, code ও scheduling paths। Live checkout/travel booking planned, general-purpose multi-agent delegation inspected source-এ পাওয়া যায়নি। [Feature inventory](07_INITIAL_FEATURE_INVENTORY.md) |
| সবচেয়ে গুরুত্বপূর্ণ uncertainties? | Current CI outcomes, release/hosted identity, provider/worker configuration, ML checkpoints, long-document coverage, precise flag defaults in deployment এবং recovery behavior। ৬ ডিসেম্বরের historical handoff একটি dated NO-GO snapshot। [Observations](09_INITIAL_OBSERVATIONS.md) |

Baseline main commit 1b3ea3b39dcf7559c8fe9d69fa82eca01923015e। আগে থেকে package-lock.json modified ছিল। পৃথক read-only workstreams-এর findings source থেকে মিলিয়ে এই reports লেখা হয়েছে। Audit evidence static এবং local Git-based। Tests, installs, migrations, hosted probes, production operations ও product competitor research এই phase-এ করা হয়নি। [Repository baseline](01_REPOSITORY_BASELINE.md)

Phase 02-এর প্রস্তাবিত scope হলো application ownership, API-to-worker/data flow, write/read authority, durable state ও feature gate map। [Next plan](10_NEXT_AUDIT_PLAN.md)
