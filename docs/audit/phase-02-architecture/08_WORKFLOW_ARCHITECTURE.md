# 08 — Workflow ও background processing

## Scope ও mechanism

Source থেকে durable triggers, state authority, retry/timeout ও recovery fences trace করা হয়েছে। Feature Flagged · উচ্চ confidence। Temporal cluster ও process interruption পরীক্ষা করা হয়নি।

| Mechanism | Trigger, state ও failure behavior |
|---|---|
| Temporal agent/document/action | HTTP admission transaction writes metadata/outbox। Dispatcher claims rows, starts deterministic workflow ID with REJECT_DUPLICATE, handles WorkflowAlreadyStartedError then marks dispatch। Agent version selects workflow; document report/work/research phases registered separately। Side-effect receipt DB-তে। [Worker L257–304](../../../services/coworker/worker.py#L257) · [L415–472](../../../services/coworker/worker.py#L415) · [Workflows L118–210](../../../services/coworker/workflow.py#L118) |
| Worker lifetime | Worker connects configured Temporal namespace, address, TLS, task queue; runtime identities registry/heartbeat। API and worker require compatible DB/schema/store and settings. max_concurrent_activities=4, cache disabled and graceful shutdown window declared। [Worker main L521–569](../../../services/coworker/worker.py#L521) |
| Runtime v3 retries | decide 45s start-to-close / 2m schedule-to-close / 2 attempts। step 8m / 12m / 15s heartbeat / 2 attempts। Completion retries 3। Approved action wait timer 5s in v3. Permanent/typed errors get failed activity; deadline sweeper handles stranded active rows। [V3 L20–88](../../../services/coworker/workflow.py#L20) · [Activity wrapper L177–249](../../../services/coworker/worker.py#L177) |
| Scheduling | SQL desired revision + schedule outbox → leased ScheduleReconciler creates/updates/pauses/deletes Temporal Schedule। UTC once, timezone daily/weekly and meeting reconcilers; connector events separate durable admission path। Occurrence workflow calls bounded activity, validates identity/revision and links reminder or separate run। [Schedule outbox L929–978](../../../services/coworker/automation_repository.py#L929) · [Scheduler L30–122](../../../services/coworker/automation_scheduler.py#L30) · [Workflow L91–114](../../../services/coworker/workflow.py#L91) |
| Observing & cancelling | App reads committed task/run DTO/events; SSE runs bounded loop over DB, terminal/disconnect/expiry breaks। Cancel endpoints update DB plus worker's step claim/commit checks। Inspected active cancellation/approval flow uses DB, timers and fences; Temporal signal/query handler পাওয়া যায়নি। [Agent SSE L2251–2288](../../../services/coworker/api.py#L2251) · [Task SSE L2738–2773](../../../services/coworker/api.py#L2738) · [Cancel L1910](../../../services/coworker/agent_repository.py#L1910) |
| Non-Temporal work | Local check/rewrite, prefs, health, upload/auth/read and direct chat admit separately। Writing async compatibility ThreadPool+map; direct chat uses process producer/stream queue and persisted claim expiry। Browser/sandbox workers claim through API, parse/render subprocess via runner activity। Worker sweep handles expired inputs/objects and DB outbox notifications। [Writing L358–367](../../../services/api/shuddho_api/app.py#L358) · [Chat producer L446–462](../../../services/coworker/conversation_replies.py#L446) · [Sweep L477–499](../../../services/coworker/worker.py#L477) |

## Registered workflow contract

| Temporal name | Activity budget ও transition |
|---|---|
| shuddho_report_email_v1, shuddho_work_services_v1, shuddho_research_v1 | Skill-specific serialized phases। প্রতিটি phase 180s start-to-close, 6m schedule-to-close, 15s heartbeat, সর্বোচ্চ 2 attempts। Exhaustion-এ পৃথক failed activity। [Workflow L136–210](../../../services/coworker/workflow.py#L136) |
| shuddho_approved_action_v1 | Execute 100s start-to-close, 4m schedule-to-close, 3 attempts। Interruption helper provider outcome state মেলায়। Receipt uncertainty actions service-এ handled। [Workflow L117–133](../../../services/coworker/workflow.py#L117) · [Actions L333](../../../services/coworker/actions.py#L333) |
| shuddho_automation_occurrence_v1 | 5m workflow execution window scheduler config-এ, admission activity 45s start-to-close, 3m schedule-to-close, 5 attempts। [Workflow L91–114](../../../services/coworker/workflow.py#L91) · [Schedule L30](../../../services/coworker/automation_scheduler.py#L30) |
| shuddho_agent_run_v1, shuddho_agent_run_v2, shuddho_agent_run_v3 | Runtime versions registered together; v1 sequential, v2 readiness/fan-out, v3 result-aware bounded decisions। [Workflow L15](../../../services/coworker/workflow.py#L15) · [L213–403](../../../services/coworker/workflow.py#L213) · [Registration L540](../../../services/coworker/worker.py#L540) |

## Ownership, idempotency ও divergence

Temporal history deterministic scheduling and retry authority। PostgreSQL user-visible states, checkpoints, decisions, source bindings, approvals ও delivery events-এর authority। Outbox commit এবং Temporal start ভিন্ন operations। Stable ID ও duplicate handling start acknowledgment gap সামলায়। Activities resume verified checkpoints; unsigned provider response একা success নয়। Workflow terminal state এবং DB state অস্থায়ীভাবে আলাদা হতে পারে, যেমন workflow fail acknowledgment retry চলার সময়। [AgentOutbox model L1887](../../../services/coworker/models.py#L1887) · [Dispatcher L257–334](../../../services/coworker/worker.py#L257) · [Agent completion L3002](../../../services/coworker/agent_repository.py#L3002)

Approved provider call-এর retry আলাদাভাবে exact binding ও claim status দেখে। executing/unknown disposition reconciliation-এ যায়। API admission success external outcome প্রমাণ করে না। Ordinary child doc render repeatable হওয়ার জন্য receipt/content hash/bytes readback ব্যবহার করে। [Action execute L333–474](../../../services/coworker/actions.py#L333) · [Runner L248–345](../../../services/coworker/runner.py#L248)

Task path queued → running phase → completed, needs_input, failed বা cancelled। Running cancellation প্রথমে cancelling state নিতে পারে। [Task cancel L1694](../../../services/coworker/repository.py#L1694) · [Task completion L2130](../../../services/coworker/repository.py#L2130) Agent run path queued/planning/running/awaiting_approval → completed/failed/cancelled/needs_input/blocked। Temporal replay এই app states পড়ে; scheduler কিছু terminal states differently interprets। Serial dispatcher earlier branch exceptions, schedule→run link gap ও follow-up notification নিয়ে fault-injection evidence বাকি। [Run status L28](../../../services/coworker/agent_repository.py#L28) · [Overlap L2299](../../../services/coworker/automation_repository.py#L2299) · [Register](14_ARCHITECTURE_ISSUE_REGISTER.md)

## Next verification

Particular workflow start-ack replay, cancellation during activity, owner reconnect cursor, schedule overlap and completion notification ordering Phase 03-এ synthetic clock/fixture দিয়ে reproduce করুন। [Execution, worker, state ও recovery diagrams](16_ARCHITECTURE_DIAGRAMS.md#workflow)
