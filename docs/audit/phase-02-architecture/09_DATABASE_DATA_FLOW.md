# 09 — Database, persistence ও data flow

## Storage ownership

| Store | Authority ও access path | Evidence/status |
|---|---|---|
| Supabase Auth | Authentication, browser session lifecycle, signed JWT। Coworker stores app owner ID derived from issuer + subject। Supabase project identity is configuration-dependent। | Source Verified · উচ্চ। [Auth client L24](../../../packages/auth/src/index.ts#L24) · [Verifier L23–86](../../../services/coworker/auth.py#L23) |
| Coworker PostgreSQL | SQLAlchemy engines/schema search_path, Account/Workspace and domain records, claims/outboxes, event history, audit metadata। SQLite FK-enabled alternative in development/test path। Alembic managed private schema; current worker identity migration revision 0073। | Source Verified · উচ্চ; actual applied head অযাচাইকৃত। [DB L5–32](../../../services/coworker/database.py#L5) · [Migration L20–45](../../../services/coworker/migrate.py#L20) · [0073 L8](../../../services/coworker/migrations/versions/0073_worker_runtime_identity.py#L8) |
| Private object storage | Immutable input/version and artifact bytes keyed by owner/version or task/content digest, local and S3-compatible implementations। Metadata + hashes PostgreSQL-এ। | Feature Flagged · উচ্চ। [Storage L37](../../../services/coworker/storage.py#L37) · [L96](../../../services/coworker/storage.py#L96) · [Runner L248](../../../services/coworker/runner.py#L248) |
| Temporal | Workflow identifiers, history, scheduled actions, timers and activity outcomes। Domain user-visible truth repositories থেকে। | Feature Flagged · উচ্চ। [Worker L257](../../../services/coworker/worker.py#L257) · [Workflow L15](../../../services/coworker/workflow.py#L15) |
| Writing SQLite | Feedback records and preferences keyed by writing profile। Python creates schema and persists supplied feedback fields। Writing profile is independent of Supabase principal and Coworker preferences। | Source Verified · উচ্চ। [Feedback schema L61–110](../../../services/feedback/shuddho_feedback/store.py#L61) · [Editor prefs L139–151](../../../services/feedback/shuddho_feedback/store.py#L139) · [Coworker prefs L1200](../../../services/coworker/repository.py#L1200) |
| Process/browser stores | Python analysis cache / review jobs, Node Map and event sink; browser React state, draft sessionStorage, writing profile and Supabase session storage। Legacy Prisma/Redis declared in config। | Source Verified for process/browser, Configuration Only legacy DB adapters। [FastAPI L355](../../../services/api/shuddho_api/app.py#L355) · [Node docs L3](../../../apps/api/src/services/documents.ts#L3) · [Editor drafts L166](../../../apps/editor/src/App.tsx#L166) · [Legacy Compose L2](../../../infra/docker-compose.yml#L2) |

## Logical model ও write ownership

| Domain | Relationships ও create/update authority |
|---|---|
| Account/workspace/project | ensure_account lazily creates deterministic Account + Workspace; Projects owner-bound; ProjectResource typed resource reference, server validates linked resource। [Models L18–63](../../../services/coworker/models.py#L18) · [Repository L1162](../../../services/coworker/repository.py#L1162) |
| Conversations | Conversation 1:N ConversationMessage, owner composite relationship ও request/sequence uniqueness। Assistant reply stored on message JSON। Conversation resource links reference existing run/task/doc; run ledger retains execution truth। [Models L131–165](../../../services/coworker/models.py#L131) · [Conversation repo](../../../services/coworker/conversation_repository.py) |
| Files ও work | Document 1:N DocumentVersion schema; ordinary create_upload creates new pair। Task inputs stored as version JSON references, TaskEvent ordered progress, Artifact nullable Task or SandboxExecution association। [Models L168–228](../../../services/coworker/models.py#L168) · [L377–409](../../../services/coworker/models.py#L377) · [Create L1254](../../../services/coworker/repository.py#L1254) |
| Agent execution | AgentRun → decisions, checkpoints, steps, events ও AgentOutbox। Step → ToolInvocation → ToolReceipt। Text/context/source references and durable receipt state are DB-managed; temporal workflow ID bound at dispatch। [Models L1817–1970](../../../services/coworker/models.py#L1817) |
| Approvals ও external | Connection owner scope; ExternalAction exact preview/hash/state/provider receipt with unique idempotency; permission grants/checks in app-managed policy। [Models L477–534](../../../services/coworker/models.py#L477) · [Approvals L1219–1276](../../../services/coworker/action_repository.py#L1219) |
| Memory, goals ও recurrence | MemoryFact/proposal optional accepted fact/run refs। PersonalGoal revisions; Automation revisions → Occurrence → optional run, Notification/outboxes. Automation-এর goal_id required FK; occurrence-এর run_id optional। [Models L739–826](../../../services/coworker/models.py#L739) · [L1502–1604](../../../services/coworker/models.py#L1502) |

Owner filters repositories, composite foreign keys and unique constraints join করে lifecycle enforce করে। JSON, typed resource_id, value/checkpoint links application-validated। ERD-এ physical constraint ও logical reference labels আলাদা। SQLAlchemy uses application identity; Supabase RLS enforcement app assumption হিসেবে ধরা হয়নি। [Models L54](../../../services/coworker/models.py#L54) · [API principal L89](../../../services/coworker/api.py#L89)

## Lifecycle ও risks

DB transactions quota, metadata/refs and outbox update করে। Bytes store cross-system write; publish uses readback and metadata commit। Delete/revoke marks state, cleanup worker এবং retention/admin sweep physical object deletion করে। Retention records mismatches or failures; orphan cleanup dry-run path আছে। Expired uploaded list/read contract mismatch [A04](14_ARCHITECTURE_ISSUE_REGISTER.md)-এ। [Delete L1317](../../../services/coworker/repository.py#L1317) · [Cleanup L2228](../../../services/coworker/repository.py#L2228) · [Retention L130–160](../../../services/coworker/retention.py#L130) · [L435–476](../../../services/coworker/retention.py#L435)

## Verification ও next scope

Physical data, migration execution, query plans, restore ও retention durations runtime-এ অযাচাইকৃত। Phase 03 workflow fixtures-এ lifecycle consistency নিন; schema/query optimization পৃথক follow-up। [Logical ERD](16_ARCHITECTURE_DIAGRAMS.md#persistence-erd)
