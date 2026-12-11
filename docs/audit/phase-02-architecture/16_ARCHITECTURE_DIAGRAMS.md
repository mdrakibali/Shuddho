# 16 — Architecture diagrams

## Scope ও legend

সব diagram current source বা checked-in configuration। Source Verified direct edges, **[flag]** conditional executable surface, **[config]** declared topology। Dashed communication arrows conditional or asynchronous edges যেখানে label প্রাসঙ্গিক। Mermaid blocks sequence conceptual abstraction; concurrent/retry details related reports-এ। কোনো proposed future topology এখানে আঁকা হয়নি। Actual deployment, proxy behavior এবং restart ফল Unverified। [Evidence baseline](01_SYSTEM_ARCHITECTURE.md)

## System context, container ও components

### System context

```mermaid
flowchart LR
    U["Writer or signed-in owner"] --> V["Rukh Vite UI"]
    U --> N["Legacy Next UI"]
    U --> X["Chrome extension"]
    V --> R["Rukh FastAPI"]
    N --> G["Node compatibility gateway"]
    G --> R
    X --> B["Configured writing endpoint"]
    B --> G
    B --> R
    V --> S["Supabase Auth [flag]"]
    R --> L["DeepSeek / explicit Gemma [flag]"]
    R --> C["Coworker tools and integrations [flag]"]
    C --> P["Search / connected provider / isolated worker"]
```

[App matrix](02_APPLICATION_ARCHITECTURE.md) · [Routes L5](../../../apps/web-editor/src/appRoutes.mjs#L5) · [Extension config L4](../../../apps/chrome-extension/src/config.ts#L4)

### Container architecture

```mermaid
flowchart LR
    V["Browser · shell or standalone"] --> A["Uvicorn · FastAPI"]
    N["Next Node runtime"] --> G["Node gateway"]
    G --> A
    A --> F["Writing SQLite"]
    A --> D["PostgreSQL [flag]"]
    A --> O["Private local / S3 bytes [flag]"]
    D --> W["Coworker dispatcher · activity worker [flag]"]
    W <--> T["Temporal server and task queue [flag]"]
    W --> D
    W --> O
    W --> R["Parse/render subprocesses [flag]"]
    B["Browser and sandbox workers [flag]"] --> A
```

[FastAPI L327](../../../services/api/shuddho_api/app.py#L327) · [Worker L521](../../../services/coworker/worker.py#L521) · [Storage L200](../../../services/coworker/storage.py#L200)

### High-level components

```mermaid
flowchart TD
    SH["WorkspaceShell"] --> WR["Editor wrapper + WritingAssistant"]
    SH --> CW["Coworker wrapper + CoworkerGate"]
    WR --> WA["Writing API client"]
    WR --> CA["Authenticated Coworker client"]
    CW --> CA
    WA --> P["Writing app handlers"]
    P --> E["AnalysisPipeline + feedback + AI adapters"]
    CA --> CR["Coworker router + principal [flag]"]
    CR --> CO["Container repositories and services"]
    CO --> OR["SQL outboxes"]
    OR --> W["Dispatcher"]
    W --> TW["Temporal workflows"]
    TW --> AR["AgentRuntime / DocumentRunner / actions"]
```

[Shell L12](../../../apps/web-editor/src/WorkspaceShell.tsx#L12) · [Editor L121](../../../apps/editor/src/App.tsx#L121) · [Container L50](../../../services/coworker/container.py#L50)

## Internal communication

```mermaid
flowchart LR
    UI["React Coworker client"] -->|"Bearer JSON; upload bytes"| API["FastAPI /api/v1 [flag]"]
    API -->|"DB events over HTTP SSE"| UI
    API -->|"Write intent / committed state"| DB["Coworker DB"]
    W["Dispatcher"] -->|"Claim / delivered ack"| DB
    W -->|"StartWorkflow / Schedule"| T["Temporal SDK/server"]
    T -->|"Task queue activities"| W
    W -->|"Commit checkpoint / receipt"| DB
    W -->|"Put and bounded readback"| O["Private object store"]
    BW["Isolated workers"] -->|"Claim / lease / observe via worker API"| API
    API -->|"OAuth and connected reads"| EXT["Eligible providers [flag]"]
    W -->|"Approved action / search / inference"| EXT
```

[Communication matrix](12_SERVICE_COMMUNICATION.md) · [Worker L257](../../../services/coworker/worker.py#L257) · [Worker APIs L1703](../../../services/coworker/api.py#L1703)

## Deployment topologies

### Local development

```mermaid
flowchart LR
    DEV["npm run dev [config]"] --> V["Vite web-editor"]
    DEV --> A["Uvicorn :8000"]
    V --> A
    CC["Coworker Compose [config]"] --> PG["Postgres 16"]
    CC --> T["Temporal dev + history volume"]
    CC --> M["Migration job"]
    M --> PG
    CC --> CA["Coworker API"]
    CC --> CW["Coworker worker"]
    M -. readiness .-> CA
    M -. readiness .-> CW
    CA --> PG
    CW --> PG
    CW <--> T
    CA --> FS["Shared file volume"]
    CW --> FS
    LC["Legacy Compose [config]"] --> N["Next"]
    LC --> G["Node gateway"]
    N --> G
    G -. configured upstream .-> A
```

[Root scripts L18](../../../package.json#L18) · [Coworker Compose L4](../../../infra/compose.coworker.yml#L4) · [Legacy Compose L13](../../../infra/docker-compose.yml#L13)

### Configured deployment

```mermaid
flowchart LR
    C["Browser"] --> V["Vercel dist shell [config]"]
    V -->|"/backend rewrite"| R["Named writing API origin [config]"]
    subgraph S["Separate Render staging blueprint [config]"]
        A["API process · schema check"]
        W["Coworker worker · schema check"]
    end
    A --> PG["Configured PostgreSQL"]
    W --> PG
    W <--> T["Configured Temporal"]
    A --> O["Private S3-compatible store"]
    W --> O
    A --> I["Supabase issuer / JWKS"]
    A --> P["Configured writing/chat model"]
    W --> M["Configured draft / planner / research"]
```

Vercel rewrite ও staging blueprint independent declarations। Named writing origin থেকে staging API-তে edge দেখানো হয়নি। [Vercel L3](../../../vercel.json#L3) · [Render L1](../../../infra/render.staging.yaml#L1) · [L149](../../../infra/render.staging.yaml#L149)

## Data flow

```mermaid
flowchart LR
    U["Editor text / selected source"] --> A["Request validation"]
    A --> L["Writing local / optional AI suggestions"]
    L --> U
    U --> S["Owner document metadata or task intent"]
    S --> D["DB rows, source refs, outbox"]
    S --> O["Private file bytes"]
    D --> W["Workflow activity"]
    O --> W
    W --> O
    W -->|"Verified receipt + result metadata"| D
    D -->|"REST / SSE projection"| U
    O -->|"Authorized content / short-lived reference"| U
```

[Data ownership](09_DATABASE_DATA_FLOW.md) · [API files L2643](../../../services/coworker/api.py#L2643) · [Runner L300](../../../services/coworker/runner.py#L300)

## Frontend

### Component hierarchy

```mermaid
flowchart TD
    E["main.tsx + ErrorBoundary"] --> S["WorkspaceShell"]
    S --> H["RukhHome"]
    S --> C["apps/coworker App"]
    S --> W["apps/editor App"]
    C --> G["CoworkerGate"]
    G --> CW["CoworkerWorkspace"]
    CW --> CH["ConversationWorkspace"]
    CW --> FA["Files / Projects / Fly / agent / actions"]
    W --> WA["WritingAssistant"]
    W --> WL["Library + draft state + handoff"]
    WA --> TX["Textarea + highlight overlays"]
```

[Frontend state and owner paths](03_FRONTEND_ARCHITECTURE.md) · [Writing textarea L1474](../../../apps/web-editor/src/App.tsx#L1474)

### Frontend communication

```mermaid
flowchart LR
    W["WritingAssistant"] -->|"Debounce + abort"| A["Writing lib/api"]
    A -->|"JSON /api/check"| P["FastAPI writing"]
    C["Coworker panels / Editor library"] --> CD["CoworkerClient"]
    S["Supabase client"] -->|"Current owner bearer"| CD
    CD -->|"JSON / content / reply SSE"| Q["/api/v1"]
    CD -. task cursor SSE or polling .-> Q
    Q -->|"DB snapshots and events"| C
    E["Extension content"] -->|"Runtime message"| X["Extension background"]
    X -->|"HTTP"| Y["Configured API"]
```

[Client L583–635](../../../apps/web-editor/src/coworker/client.ts#L583) · [Task SSE L1510](../../../apps/web-editor/src/coworker/client.ts#L1510)

## Backend dependencies

```mermaid
flowchart TD
    A["FastAPI app.py"] --> W["Writing routes"]
    A --> C["Coworker mount [flag]"]
    W --> AN["AnalysisPipeline"]
    W --> AI["Review provider and validation"]
    W --> FS["FeedbackStore"]
    C --> O["AuthVerifier and owner admission"]
    C --> CR["Container"]
    CR --> DB["SQLAlchemy repositories"]
    CR --> IO["ObjectStore"]
    CR --> BR["Browser / sandbox / connector services"]
    G["Node createApp"] --> P["NlpOrchestrator"]
    P -->|"Canonical / compatibility HTTP"| W
    P -->|"Local fallback when enabled"| J["TypeScript NLP"]
```

[Backend report](04_BACKEND_ARCHITECTURE.md) · [Gateway Orchestrator L46](../../../apps/api/src/services/orchestrator.ts#L46)

## Request sequences A-K

প্রতিটি flow-এর source anchors ও error paths [lifecycle report](05_REQUEST_LIFECYCLES.md)-এ। A-তে manual/default policy ধরে local path দেখানো হয়েছে। K-তে confirmed incomplete guard label করা আছে।

### A — Bangla writing correction

```mermaid
sequenceDiagram
    participant C as WritingAssistant
    participant A as FastAPI /api/check
    participant L as Local pipeline
    participant D as Writing SQLite
    C->>C: Debounce and snapshot text
    C->>A: JSON text, profile, includeLLM false
    A->>D: Read prefs, dictionary, suppression
    A->>L: Normalize, rules, spell, optional ML
    L-->>A: Exact span checked candidates
    A-->>C: Canonical suggestions and status
    C->>C: Reject stale response or show highlights
    opt User applies or dismisses
        C->>C: Recheck text and update local state
        C->>A: Optional feedback
    end
```

### B — LLM-assisted writing

```mermaid
sequenceDiagram
    participant C as WritingAssistant
    participant A as FastAPI
    participant P as Review provider
    participant J as Process job pool
    C->>A: Deep AI Review via /api/check
    A->>A: Local result and provider policy
    alt Configured review allowed
        A->>P: Bounded text and structure prompt
        P-->>A: Structured output or failure
        A->>A: Validate exact spans and merge
    else Skipped or unavailable
        A->>A: Keep local result and diagnostics
    end
    A-->>C: Suggestions, assessment and provider status
    opt Separate async compatibility endpoint
        C->>A: POST /api/llm/review
        A->>J: Submit same review implementation
        C->>A: GET job status
        A-->>C: Status or expired
    end
```

### C — Authenticated conversation

```mermaid
sequenceDiagram
    participant C as ConversationWorkspace
    participant A as Coworker API
    participant D as Conversation tables
    participant P as Reply model
    C->>A: Bearer create or append message
    A->>D: Owner/idempotent message commit
    A-->>C: Persisted message and sequence
    opt Direct reply mode and capability
        C->>A: POST reply/stream expected sequence
        A->>D: Claim latest message and read bounded context
        A->>P: Eligible history and sources
        P-->>A: Reply chunks or error
        A->>D: Commit validated reply if claim current
        A-->>C: SSE frames and final state
        Note over C,A: Current client waits for full body before parsing
    end
```

### D — Agent execution

```mermaid
sequenceDiagram
    participant C as Coworker UI
    participant A as FastAPI
    participant D as PostgreSQL
    participant W as Worker
    participant T as Temporal
    C->>A: Reviewed dispatch or direct agent run
    A->>D: Check owner, version, idempotency; create run and outbox
    A-->>C: Run identity and queued projection
    W->>D: Claim undelivered run
    W->>T: Start versioned workflow with stable ID
    loop Bounded decision and step cycle
        T->>W: Activity task
        W->>D: Checkpoint, guard, tool receipt
        W-->>T: Decision or result
    end
    C->>A: Poll or stream status after event cursor
    A->>D: Read committed events and DTO
    A-->>C: Progress and final result
    opt Cancel
        C->>A: Owner cancel
        A->>D: Cancellation intent and fence
    end
```

### E — Artifact generation

```mermaid
sequenceDiagram
    participant W as DocumentRunner
    participant P as Parse and render processes
    participant O as ObjectStore
    participant D as Database
    participant A as Owner API
    participant C as UI
    W->>O: Load bound source bytes
    W->>P: Extract and later render structured draft
    P-->>W: Text and expected named export bytes
    W->>O: Put private outputs by digest
    W->>O: Read back and validate hashes
    W->>D: Recheck sources, commit artifacts and Task completion
    C->>A: Request owned artifact content or download
    A->>D: Validate owner, class and expiry
    A-->>C: Verified bytes or short-lived reference
```

### F — Editing and persistence

```mermaid
sequenceDiagram
    participant C as Editor Wrapper
    participant L as Browser draft state
    participant A as Coworker API
    participant D as Document metadata
    participant O as Private object bytes
    C->>A: List and open source or text artifact
    A->>D: Owner and exact version
    A->>O: Bounded digest-verified read
    A-->>C: Text or controlled download
    C->>L: Update owner-scoped session draft
    C->>A: POST metadata with SHA and idempotency
    A->>D: Reserve Document and version
    C->>A: PUT bytes for that reservation
    A->>O: Store validated content
    A->>D: Mark uploaded
    C->>A: Verify availability, manifest and exact metadata
    A-->>C: Saved pointer or explicit failure
```

### G — Memory

```mermaid
sequenceDiagram
    participant C as Coworker owner
    participant A as Memory API
    participant D as Memory repository
    participant W as Agent or drafting activity
    C->>A: Create or accept fact; update or delete
    A->>D: Validate owner/source and persist version
    C->>A: Submit reviewed version pins
    A->>D: Validate pin scope at admission
    W->>D: Recheck at use and select bounded facts
    D-->>W: Eligible context only
    opt V3 suggests memory
        W->>D: Store inert proposal
        C->>A: Explicit accept or reject
        A->>D: Recheck source before promotion
    end
```

### H — Human approval

```mermaid
sequenceDiagram
    participant C as Owner approval UI
    participant A as Coworker API
    participant D as Action ledger
    participant W as Dispatcher and activity
    participant T as Temporal
    participant P as Provider
    C->>A: Prepare or read exact preview
    A->>D: Store immutable binding and expiry
    alt Confirm exact preview
        C->>A: Approve preview hash
        A->>D: Queue owner-approved action
        W->>T: Start ApprovedActionWorkflow
        T->>W: Execute activity
        W->>D: Obtain durable claim and check authority
        W->>P: Registered provider mutation
        P-->>W: Receipt, definitive failure or uncertain
        W->>D: Commit or reconcile disposition
    else Reject or cancel
        C->>A: Owned cancel
        A->>D: Cancel eligible state
    end
    C->>A: Read status and receipt
```

### I — Recurring work

```mermaid
sequenceDiagram
    participant C as Automation UI
    participant A as Coworker API
    participant D as Automation repository
    participant W as Dispatcher and activities
    participant T as Temporal
    C->>A: Save reviewed schedule and scope
    A->>D: Owner, revision, desired schedule outbox
    W->>D: Claim schedule change
    W->>T: Create, update or pause Schedule
    T->>W: Occurrence activity at due time
    W->>D: Check revision, expiry and overlap
    alt Agent responsibility
        W->>D: Admit run and link occurrence
        D-->>W: Run outbox intent
        W->>T: Dispatch separate agent run
    else Reminder profile
        W->>D: Materialize notification intent
    end
    W->>D: Store eligible completion notification
    C->>A: Read inbox or receive opted-in push
```

### J — Authentication

```mermaid
sequenceDiagram
    participant C as Gate or Editor
    participant S as Supabase Auth
    participant A as Coworker API
    participant D as Account repository
    C->>S: Email or OAuth sign-in
    S-->>C: Session via SDK
    C->>C: Subscribe, persist, refresh scoped session
    C->>A: Protected request with latest matching bearer
    A->>S: Resolve configured JWKS as needed
    A->>A: Verify signature, issuer, audience, expiry and role
    A->>D: Resolve owner account and workspace
    A-->>C: Authorized response or safe rejection
    opt User signs out
        C->>S: Sign out SDK session
        C->>C: Clear owner view and token access
    end
```

### K — Browser extension

```mermaid
sequenceDiagram
    participant U as Editable field
    participant C as Content script
    participant B as Background service worker
    participant A as Configured writing API
    U->>C: Focus/input after settings check
    C->>C: Capture bounded text and debounce
    C->>B: Runtime message with profile and text
    B->>A: JSON check, optional tone
    A-->>B: Suggestions or error
    B-->>C: Runtime response
    C-->>U: Overlay or unavailable state
    opt User chooses a suggestion
        U->>C: Apply on current editable element
        C->>U: Replace using returned offsets
        C->>B: Optional feedback
    end
    Note over C,U: Current path lacks exact stale-text guard at apply
```


## Writing intelligence

### Main writing path

```mermaid
flowchart LR
    U["Writing or extension input"] --> A["JSON check handler"]
    A --> L["Local analysis"]
    L --> M["Canonical fallback and merge"]
    A -. optional configured AI .-> P["Review adapter"]
    P --> V["Structured output / span validation"]
    V --> M
    M --> R["Suggestions + preview + diagnostics"]
    R --> U
```

### NLP and optional ML pipeline

```mermaid
flowchart TD
    T["Original text"] --> N["Normalize and preserve offsets"]
    T --> R["RuleEngine over original text"]
    N --> S["SpellEngine + dictionaries"]
    T -. optional ML .-> D["Detector and corrector"]
    R --> C["CandidateGenerator"]
    S --> C
    D --> C
    C --> P["Prepare, rank and resolve conflicts"]
    P --> V["Validate exact text and enrich"]
```

### LLM provider abstraction

```mermaid
flowchart LR
    X["_run_ai_check"] --> C["resolve_llm_config"]
    C --> A["run_configured_provider"]
    A -->|"Default if eligible"| D["DeepSeek JSON adapter"]
    A -->|"Explicit Gemma"| G["Google Gen AI function-schema adapter"]
    A -->|"Unsupported, disabled or missing key"| E["Status and warnings"]
    D --> V["AIReviewResponse validation"]
    G --> V
    V --> R["Provider result"]
    E --> R
```

### Suggestion processing data flow

```mermaid
flowchart LR
    L["Local eligible suggestions"] --> M["Merge and original-span revalidation"]
    A["Validated AI edits if available"] --> M
    M --> P["Canonical preview and item DTO"]
    P --> S["Client snapshot match"]
    S --> V["Apply-time exact slice verification"]
    V --> W["Local text transaction + feedback"]
```

[AI/NLP evidence and limitations](06_AI_NLP_LLM_ARCHITECTURE.md) · [Pipeline L101](../../../services/analysis/shuddho_analysis/pipeline.py#L101) · [Preview L647](../../../services/api/shuddho_api/app.py#L647)

## Agent

### Execution lifecycle

```mermaid
flowchart TD
    I["Owned reviewed intent or direct request [flag]"] --> Q["Qualify / context and idempotency"]
    Q --> D["AgentRun + outbox"]
    D --> T["Temporal versioned workflow"]
    T --> P["Plan / decide from verified observations"]
    P --> X{"Decision"}
    X -->|"Next step"| S["Typed activity and receipt"]
    X -->|"Awaiting approval"| H["Timer + DB authority check"]
    H --> P
    S --> P
    X -->|"Complete"| V["Verify terminal receipts"]
    X -->|"Needs input / blocked"| B["Close current run"]
    V --> R["DB result and progress projection"]
    B --> R
```

### Agent components

```mermaid
flowchart LR
    G["Goal / conversation / direct API"] --> R["Agent router and admission"]
    R --> Y["AgentRepository"]
    T["Temporal activity"] --> A["AgentRuntime"]
    A --> Y
    A --> C["Context + memory policy"]
    A --> P["Deterministic or model planner"]
    A --> S["Typed ToolSpec registry"]
    S --> D["DocumentRunner (child task)"]
    S --> B["Browser/Sandbox brokers [flag]"]
    S --> X["Action ledger preattached handle [flag]"]
    D --> O["Private rendered artifacts"]
```

[Agent report](07_AGENT_ARCHITECTURE.md) · [V3 workflow L15](../../../services/coworker/workflow.py#L15) · [Runtime L639](../../../services/coworker/agent_runtime.py#L639)

## Workflow

### Workflow execution

```mermaid
flowchart LR
    A["Authenticated request / occurrence"] --> B["Metadata + outbox transaction"]
    B --> D["Dispatcher claim"]
    D -->|"Stable workflow ID"| T["Temporal queue and history"]
    D -->|"Ack after start/already started"| B
    T --> W["Versioned workflow and activities"]
    W --> R["Persist receipt / state / event"]
    R --> V["Owner REST or SSE"]
```

### Background worker architecture

```mermaid
flowchart TD
    F["FastAPI process"] --> J["Writing ThreadPool and map"]
    F --> C["Direct chat producer / reply claim"]
    F --> O["Coworker outboxes"]
    W["Coworker worker process"] --> D["Dispatcher tick and expiry sweep"]
    D --> O
    D --> T["Temporal schedules and workflows"]
    T --> A["Registered activities"]
    A --> P["Render/extract subprocess"]
    A --> S["Agent/draft/action state commit"]
    B["Dedicated browser/sandbox workers"] -->|"Owner-bound worker claim APIs"| F
```

### Task and run state transitions

```mermaid
stateDiagram-v2
    state "Document Task" as TaskFlow
    state TaskFlow {
        [*] --> TaskQueued
        TaskQueued --> TaskRunning
        TaskQueued --> TaskCancelled
        TaskRunning --> TaskCancelling
        TaskCancelling --> TaskCancelled
        TaskRunning --> TaskCompleted
        TaskRunning --> TaskFailed
        TaskRunning --> TaskNeedsInput
    }
    state "AgentRun" as RunFlow
    state RunFlow {
        [*] --> RunQueued
        RunQueued --> Planning
        Planning --> Running
        Running --> AwaitingApproval
        AwaitingApproval --> Running
        Running --> RunCompleted
        Running --> RunFailed
        Running --> RunCancelled
        Running --> NeedsInput
        Running --> Blocked
    }
```

চিত্রটি representative transitions দেখায়। Cancel/expiry additional active-state transitions সম্ভব। [Task cancel L1694](../../../services/coworker/repository.py#L1694) · [Task completion L2130](../../../services/coworker/repository.py#L2130) · [Agent states L28](../../../services/coworker/agent_repository.py#L28)

### Failure and recovery

```mermaid
flowchart TD
    A["Dispatcher claims DB intent"] --> S{"Start ack visible?"}
    S -->|"No / lost ack"| F["Lease recovery / same stable ID"]
    F --> D["Start or already-started result"]
    S -->|"Yes"| K["Mark dispatch"]
    D --> K
    K --> X["Activity"]
    X --> Q{"Result disposition"}
    Q -->|"Retryable work"| R["Temporal retry + checkpoint recheck"]
    R --> X
    Q -->|"Uncertain external outcome"| U["Reconcile action claim"]
    Q -->|"Terminal failure or expiry"| Z["Durable failure event"]
    Q -->|"Verified receipt"| V["Commit result and UI projection"]
```

[Workflow report](08_WORKFLOW_ARCHITECTURE.md) · [Action reconciliation L333](../../../services/coworker/actions.py#L333)

## Persistence ERD

Logical overview uses ORM entities. Exact table names have cw_ prefix. Dashed ERD lines indicate non-identifying relationships; labels distinguish app-validated reference and SQL FK. Decision, receipt ও context payload সংক্ষিপ্ত করে দেখানো হয়েছে; কেবল বিদ্যমান entity ব্যবহার করা হয়েছে।

```mermaid
erDiagram
    ACCOUNT ||..o| WORKSPACE : "owner FK unique"
    ACCOUNT ||..o{ PROJECT : "owns FK"
    PROJECT ||--o{ PROJECT_RESOURCE : "owner composite FK"
    ACCOUNT ||..o{ CONVERSATION : "owns FK"
    CONVERSATION ||..o{ MESSAGE : "owner composite FK"
    WORKSPACE ||..o{ DOCUMENT : "workspace FK"
    DOCUMENT ||..o{ DOCUMENT_VERSION : "document FK"
    WORKSPACE ||..o{ TASK : "workspace FK"
    TASK }o..o{ DOCUMENT_VERSION : "input_versions logical"
    TASK ||--o{ TASK_STEP : "task FK"
    TASK ||..o{ TASK_EVENT : "task FK"
    TASK o|..o{ ARTIFACT : "optional task FK"
    SANDBOX_EXECUTION o|..o{ ARTIFACT : "optional sandbox FK"
    WORKSPACE ||..o{ AGENT_RUN : "workspace FK"
    AGENT_RUN ||--o| AGENT_OUTBOX : "run PK and FK"
    AGENT_RUN ||..o{ AGENT_STEP : "run FK"
    AGENT_RUN ||..o{ AGENT_DECISION : "run FK"
    AGENT_RUN ||..o{ AGENT_CHECKPOINT : "run FK"
    AGENT_RUN ||--o{ AGENT_EVENT : "run and sequence"
    AGENT_STEP ||..o| TOOL_INVOCATION : "step FK unique"
    TOOL_INVOCATION ||--o| TOOL_RECEIPT : "invocation PK and FK"
    AGENT_RUN ||..o{ MEMORY_PROPOSAL : "run FK"
    WORKSPACE ||..o{ MEMORY_FACT : "workspace FK"
    MEMORY_FACT o|..o{ MEMORY_PROPOSAL : "accepted fact FK optional"
    ACCOUNT ||..o{ CONNECTION : "owner FK"
    ACCOUNT ||..o{ EXTERNAL_ACTION : "owner FK"
    PERSONAL_GOAL ||..o{ AUTOMATION : "goal FK"
    PERSONAL_GOAL ||--o{ GOAL_REVISION : "goal and revision"
    AUTOMATION ||--o{ AUTOMATION_REVISION : "automation and revision"
    AUTOMATION ||..o{ AUTOMATION_OCCURRENCE : "automation FK"
    AGENT_RUN o|..o{ AUTOMATION_OCCURRENCE : "optional run FK"
    AUTOMATION_OCCURRENCE o|..o| NOTIFICATION : "optional unique occurrence FK"
```

[Persistence model anchors](09_DATABASE_DATA_FLOW.md) · [Run models L1817](../../../services/coworker/models.py#L1817) · [Automation models L1502](../../../services/coworker/models.py#L1502)

## Memory and artifacts

### Memory lifecycle

```mermaid
flowchart LR
    U["Owned CRUD / approved proposal"] --> M["Versioned MemoryFact"]
    A["V3 candidate"] --> P["MemoryProposal"]
    P -->|"Explicit review and source check"| M
    M --> S["Owner/workspace/pin selection"]
    S --> B["Freshness / conflict / relevance / byte cap"]
    B --> C["Planner / document draft context"]
    U -->|"Delete or update"| R["Revoke / stale version guard"]
    R --> S
```

### Artifact lifecycle

```mermaid
flowchart LR
    D["Bound source version"] --> E["Verified extraction"]
    E --> F["Structured draft"]
    F --> R["Native render + manifest"]
    R --> O["Private digest-keyed bytes"]
    O --> V["Hash, size and source/readback verification"]
    V --> M["Artifact metadata + terminal task"]
    M --> A["Owner authorized download / text opening"]
    A --> S["Editor TXT copy optional"]
    S --> H["Verified version handoff"]
```

[Memory report](10_MEMORY_ARCHITECTURE.md) · [Document and artifact report](11_DOCUMENT_ARTIFACT_ARCHITECTURE.md)

## Validation boundary

Diagram node/edge names source/config references-এর সঙ্গে মিলিয়ে দেখা হয়েছে। ৩৪টি block-এর structure এবং sequence participant references static check পেরিয়েছে। Actual Mermaid render চালানো হয়নি। [Next verification](17_NEXT_AUDIT_PLAN.md)
