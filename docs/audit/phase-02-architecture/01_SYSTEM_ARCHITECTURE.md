# 01 — System architecture

## উদ্দেশ্য ও পরিধি

বর্তমান execution boundary, component ownership ও dependency চিহ্নিত করা হয়েছে। Snapshot main 1b3ea3b39dcf7559c8fe9d69fa82eca01923015e। Phase 01 থেকে commit, cached upstream ও pre-existing lock diff একই। Architecture classifications source এবং checked-in configuration-এর ভিত্তিতে প্রযোজ্য।

**Hybrid architecture** সবচেয়ে যথাযথ। Writing ও Coworker একটি FastAPI composition root-এ চলা modular monolith। Coworker-এর durable execution একই repository/schema-নির্ভর Temporal worker-এ চলে। Browser, sandbox এবং renderer নির্দিষ্ট process boundary-তে কাজ করে। Node gateway একটি পৃথক compatibility application, এবং তার প্রধান writing provider Python API। Vite app wrappers আলাদাভাবে build করা যায়, কিন্তু shell ও internal source শেয়ার করে। এই dependency-গুলোর জন্য পুরো product-কে independently owned microservices বলা যথাযথ হবে না। [FastAPI app ও mount L284–367](../../../services/api/shuddho_api/app.py#L284) · [Coworker Container L50](../../../services/coworker/container.py#L50) · [Worker L521–569](../../../services/coworker/worker.py#L521) · [Node Orchestrator L46–85](../../../apps/api/src/services/orchestrator.ts#L46) · [Shell L12–38](../../../apps/web-editor/src/WorkspaceShell.tsx#L12)

| Subsystem | দায়িত্ব, owner ও operation boundary | Status এবং confidence |
|---|---|---|
| Web surfaces | Vite shell route resolve ও lazy load করে। Writing state browser-এ, Coworker UI server-owned records project করে। Next surface Node gateway ব্যবহার করে। Chrome MV3 আলাদা client। [Application matrix](02_APPLICATION_ARCHITECTURE.md) | Source Verified · উচ্চ |
| Writing | Local normalization, Bangla spelling/rules, optional ML, exact-span validation, configured LLM। Feedback/prefs SQLite এবং review jobs process memory। [Analysis L87–161](../../../services/analysis/shuddho_analysis/pipeline.py#L87) · [App L342–367](../../../services/api/shuddho_api/app.py#L342) | Source Verified · উচ্চ, ML/LLM conditional |
| Coworker control plane | FastAPI /api/v1-এ principal/cohort, domain APIs, ownership, outbox writes। SQLAlchemy metadata ও private file storage। [API L81–102](../../../services/coworker/api.py#L81) · [Container L50–171](../../../services/coworker/container.py#L50) | Feature Flagged · উচ্চ |
| Worker execution | DB outbox থেকে Temporal StartWorkflow → registered workflow → activity → repositories, provider ও object store। Task/run/action state UI DB projection থেকে আসে। [Dispatcher L251](../../../services/coworker/worker.py#L251) · [Event stream L2251](../../../services/coworker/api.py#L2251) | Feature Flagged · উচ্চ; restart/replay runtime অযাচাইকৃত |
| External boundaries | Supabase Auth/JWKS, LLM providers, Tavily, OAuth connectors, S3-compatible object storage, browser ও sandbox worker control। DB owner/authority checks services-এ। [Auth L38–99](../../../services/coworker/auth.py#L38) · [Storage L96](../../../services/coworker/storage.py#L96) · [Communication matrix](12_SERVICE_COMMUNICATION.md) | Source Verified বা Feature Flagged · উচ্চ; provider availability অযাচাইকৃত |
| Configured deployment | Vercel shell static assets এবং /backend rewrite। Render staging blueprint API ও worker চালানোর target। Local Compose-এ Coworker এবং legacy stack পৃথক। [Vercel L1–20](../../../vercel.json#L1) · [Render L1–17](../../../infra/render.staging.yaml#L1) · [L150–159](../../../infra/render.staging.yaml#L150) | Configuration Only · উচ্চ |

## প্রচলিত request model

Writing browser → FastAPI → in-process local pipeline → ঐচ্ছিক LLM HTTP → exact-span merge ও client-side stale revision guard। Coworker browser → bearer API → owner-scoped DB → worker ও Temporal → tool activity → metadata/bytes → REST বা SSE। Direct conversation reply, local draft, health ও writing checks-এর execution path Temporal-এর বাইরে। [Lifecycle A–K](05_REQUEST_LIFECYCLES.md) · [Background processing](08_WORKFLOW_ARCHITECTURE.md)

## ঝুঁকি ও পরবর্তী যাচাই

Co-mounted modules একই startup blast radius ভাগ করে। Independently built frontend-গুলোর reciprocal imports আছে। DB/outbox ও Temporal-এর মধ্যে explicit acknowledgment ও reconciliation দরকার। Diagram-এ implemented edges, feature gates এবং deployment declarations দেখানো হয়েছে। CI, hosted identity, provider-side effect ও runtime behavior audit চালিয়ে যাচাই করা হয়নি। Phase 03-এ representative journeys ও recovery fixtures যাচাই করা প্রস্তাবিত। [Issue register](14_ARCHITECTURE_ISSUE_REGISTER.md) · [System context থেকে data flow diagrams](16_ARCHITECTURE_DIAGRAMS.md)
