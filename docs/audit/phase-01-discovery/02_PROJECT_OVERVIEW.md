# 02 — Project overview

**Rukh AI** একই codebase-এ Bangla-কেন্দ্রিক writing assistant এবং authenticated AI Coworker তৈরি করছে। Writing surface-এ editor, quick check, Deep AI Review ও suggestion workflow আছে। Coworker surface-এ conversation, project/file context, task execution ও personal goals/automations-এর source আছে। Product rename ও ২৬ ডিসেম্বর ২০২৬-এর International AI Builders Congress finalist status ব্যবহারকারী-প্রদত্ত context। Conference status independently যাচাই করা হয়নি। [README L1](../../../README.md#L1) · [WorkspaceShell L12](../../../apps/web-editor/src/WorkspaceShell.tsx#L12) · [Coworker routes L1](../../../apps/coworker/src/navigation.mjs#L1)

| Product surface | User journey ও responsibility |
|---|---|
| Writing | Editor-এ লেখা, range-based suggestions দেখা ও apply, corrected preview, provider status। FastAPI local analysis ও নির্বাচিত LLM review চালায়। [Writing UI L1541](../../../apps/web-editor/src/App.tsx#L1541) · [FastAPI L503](../../../services/api/shuddho_api/app.py#L503) |
| Coworker | Supabase session থেকে Bearer token দিয়ে /api/v1। Conversation সরাসরি reply দিতে পারে বা review-এর পরে কাজ শুরু করতে পারে। Durable task/run-এর জন্য owner metadata, outbox, worker ও Temporal রয়েছে। [API L81](../../../services/coworker/api.py#L81) · [Worker L251](../../../services/coworker/worker.py#L251) |
| Personal agent | Goals, structured memory, context, notifications ও schedule-এর API/repository আছে। Flag ও release gate eligibility প্রভাবিত করে। [Settings L291](../../../services/coworker/config.py#L291) · [Scheduler L30](../../../services/coworker/automation_scheduler.py#L30) |
| Fly ও integrations | Fly workspace/repository editing, reviewed code ও sandbox, browser এবং connected-app services Coworker API-র capability। [FlyCodeService L39](../../../services/coworker/fly_code.py#L39) · [Tool registry L81](../../../services/coworker/agent_tools.py#L81) |
| Compatibility surfaces | Next.js frontend, Node gateway ও Chrome extension parallel entry point ধরে রাখে। [package.json L8–33](../../../package.json#L8) · [Compose L13–33](../../../infra/docker-compose.yml#L13) |

Vercel-এর configured shell এবং Render staging blueprint আছে। ৬ ডিসেম্বরের handoff-এ SOURCE_ONLY / NO-GO লেখা আছে। বর্তমান hosted availability ও production activation এই audit-এ Unknown। [Vercel L3–19](../../../vercel.json#L3) · [Staging blueprint L1](../../../infra/render.staging.yaml#L1) · [Handoff L5–34](../../coworker-roadmap/DAY10_NO_GO_OPERATOR_HANDOFF_2026-12-06.md#L5)
