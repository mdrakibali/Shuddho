# Rukh AI repository audit

এই audit নতুন developer-কে checkout থেকে product, entry point, service ownership ও verification gap বুঝতে সাহায্য করে। Product name **Rukh AI**। Repository ও package-এ **Shuddho** নাম একই product-এর ইতিহাস বহন করে।

[Audit progress](AUDIT_PROGRESS.md) থেকে snapshot ও phase status দেখুন। প্রথম পাঠে [Executive summary](phase-01-discovery/00_EXECUTIVE_SUMMARY.md), [Application inventory](phase-01-discovery/05_APPLICATION_INVENTORY.md) ও [System overview](phase-01-discovery/08_HIGH_LEVEL_SYSTEM_OVERVIEW.md) পড়ুন।

## Phase 01 — Discovery

| Report | বিষয় |
|---|---|
| [00 Executive summary](phase-01-discovery/00_EXECUTIVE_SUMMARY.md) | Product ও প্রধান অজানা বিষয় |
| [01 Repository baseline](phase-01-discovery/01_REPOSITORY_BASELINE.md) | Git snapshot, tooling ও CI |
| [02 Project overview](phase-01-discovery/02_PROJECT_OVERVIEW.md) | Product journey ও system responsibility |
| [03 Documentation inventory](phase-01-discovery/03_DOCUMENTATION_INVENTORY.md) | Documentation থেকে source মিলানোর মানচিত্র |
| [04 Codebase map](phase-01-discovery/04_CODEBASE_MAP.md) | Directory, entry point ও dependencies |
| [05 Application inventory](phase-01-discovery/05_APPLICATION_INVENTORY.md) | npm workspaces, Python API ও worker |
| [06 Technology stack](phase-01-discovery/06_TECHNOLOGY_STACK.md) | Manifest, lock ও import evidence |
| [07 Initial feature inventory](phase-01-discovery/07_INITIAL_FEATURE_INVENTORY.md) | Feature status এবং তার ভিত্তি |
| [08 High-level system overview](phase-01-discovery/08_HIGH_LEVEL_SYSTEM_OVERVIEW.md) | Mermaid diagram ও আটটি request flow |
| [09 Initial observations](phase-01-discovery/09_INITIAL_OBSERVATIONS.md) | Evidence, confidence, impact ও follow-up |
| [10 Next audit plan](phase-01-discovery/10_NEXT_AUDIT_PLAN.md) | Phase 02-এর প্রস্তাবিত পরিধি |

## Phase 02 — Architecture and Data Flow

পরিদর্শিত architecture দ্রুত বোঝার জন্য [Executive summary](phase-02-architecture/00_EXECUTIVE_SUMMARY.md), [A–K request lifecycles](phase-02-architecture/05_REQUEST_LIFECYCLES.md) ও [Central diagrams](phase-02-architecture/16_ARCHITECTURE_DIAGRAMS.md) দিয়ে শুরু করুন।

| Report | বিষয় |
|---|---|
| [00 — Executive summary](phase-02-architecture/00_EXECUTIVE_SUMMARY.md) | Architecture verdict, প্রধান risks ও priorities |
| [01 — System architecture](phase-02-architecture/01_SYSTEM_ARCHITECTURE.md) | System classification, subsystem boundaries ও ownership |
| [02 — Application architecture ও ownership](phase-02-architecture/02_APPLICATION_ARCHITECTURE.md) | Application responsibility ও dependency matrix |
| [03 — Frontend architecture](phase-02-architecture/03_FRONTEND_ARCHITECTURE.md) | Routing, frontend state, auth ও client transport |
| [04 — Backend architecture](phase-02-architecture/04_BACKEND_ARCHITECTURE.md) | FastAPI, Node, API validation ও backend dependencies |
| [05 — Request lifecycles A–K](phase-02-architecture/05_REQUEST_LIFECYCLES.md) | A–K end-to-end request lifecycles |
| [06 — AI, NLP ও LLM architecture](phase-02-architecture/06_AI_NLP_LLM_ARCHITECTURE.md) | Bangla NLP, ML, provider policy ও exact spans |
| [07 — AI Agent architecture](phase-02-architecture/07_AGENT_ARCHITECTURE.md) | Planning, typed tools, receipts ও agent capability |
| [08 — Workflow ও background processing](phase-02-architecture/08_WORKFLOW_ARCHITECTURE.md) | Temporal, dispatcher, scheduling, retry ও recovery |
| [09 — Database, persistence ও data flow](phase-02-architecture/09_DATABASE_DATA_FLOW.md) | PostgreSQL, storage ও logical data ownership |
| [10 — Memory ও context architecture](phase-02-architecture/10_MEMORY_ARCHITECTURE.md) | Memory consent, retrieval, pins ও context shaping |
| [11 — Documents ও artifacts](phase-02-architecture/11_DOCUMENT_ARTIFACT_ARCHITECTURE.md) | Upload, render, private artifact ও editor handoff |
| [12 — Service communication matrix](phase-02-architecture/12_SERVICE_COMMUNICATION.md) | Protocol, auth, contracts ও dependency matrix |
| [13 — Runtime ও deployment topology](phase-02-architecture/13_RUNTIME_DEPLOYMENT_TOPOLOGY.md) | Local Compose, Vercel/Render ও runtime prerequisites |
| [14 — Architecture issue register](phase-02-architecture/14_ARCHITECTURE_ISSUE_REGISTER.md) | Evidence, severity, impact ও acceptance criteria |
| [15 — Architecture improvement options](phase-02-architecture/15_ARCHITECTURE_IMPROVEMENT_OPTIONS.md) | Preserve, incremental improvement ও larger refactoring |
| [16 — Architecture diagrams](phase-02-architecture/16_ARCHITECTURE_DIAGRAMS.md) | ৩৪টি Mermaid diagram, A–K sequences ও logical ERD |
| [17 — Next audit plan](phase-02-architecture/17_NEXT_AUDIT_PLAN.md) | Pending Phase 03 verification scope |

## Phase 03 — Monorepo, Code Quality, Dependencies and Debt

[Executive summary](phase-03-code-quality/00_EXECUTIVE_SUMMARY.md), [Technical debt register](phase-03-code-quality/16_TECHNICAL_DEBT_REGISTER.md) ও [Hackathon priorities](phase-03-code-quality/19_HACKATHON_PRIORITY_RECOMMENDATIONS.md) দিয়ে শুরু করুন।

| Report | বিষয় |
|---|---|
| [00 — Phase 03 executive summary](phase-03-code-quality/00_EXECUTIVE_SUMMARY.md) | Engineering verdict, principal findings ও priorities |
| [01 — Monorepo structure audit](phase-03-code-quality/01_MONOREPO_STRUCTURE_AUDIT.md) | Workspace ownership, source graph ও cross-app dependencies |
| [02 — Folder ও module organization](phase-03-code-quality/02_FOLDER_MODULE_ORGANIZATION.md) | Feature folders, module concentration ও test seams |
| [03 — Codebase metrics ও complexity](phase-03-code-quality/03_CODEBASE_METRICS_COMPLEXITY.md) | Tracked code counts, AST metrics ও ২০টি investigation file |
| [04 — Duplicate code audit](phase-03-code-quality/04_DUPLICATE_CODE_AUDIT.md) | Exact ও semantic overlap, intentional compatibility |
| [05 — Dead code ও unused module inventory](phase-03-code-quality/05_DEAD_CODE_INVENTORY.md) | Reachability ও removal candidates |
| [06 — npm dependency audit](phase-03-code-quality/06_NPM_DEPENDENCY_AUDIT.md) | npm lock, React split, PostCSS, native ও direct imports |
| [07 — Python dependency ও packaging audit](phase-03-code-quality/07_PYTHON_DEPENDENCY_AUDIT.md) | uv lock, optional profiles এবং packaging risk |
| [08 — TypeScript engineering](phase-03-code-quality/08_TYPESCRIPT_QUALITY_AUDIT.md) | Strictness, AST signals ও runtime DTO boundaries |
| [09 — React ও frontend engineering](phase-03-code-quality/09_REACT_FRONTEND_ENGINEERING.md) | React polling, storage, async state ও decomposition |
| [10 — Python engineering](phase-03-code-quality/10_PYTHON_CODE_QUALITY.md) | Python cache, concurrency, model loading ও cleanup |
| [11 — Shared package public interfaces](phase-03-code-quality/11_SHARED_PACKAGE_BOUNDARIES.md) | Package ownership ও public interfaces |
| [12 — Build system ও tooling](phase-03-code-quality/12_BUILD_TOOLING_AUDIT.md) | Scripts, Docker context, discovery ও rollout flags |
| [13 — Rukh rebranding inventory](phase-03-code-quality/13_RUKH_REBRANDING_INVENTORY.md) | Visible copy ও migration-sensitive identifiers |
| [14 — Error handling ও engineering consistency](phase-03-code-quality/14_ERROR_HANDLING_AUDIT.md) | Error contracts, fallback এবং finalization |
| [15 — Developer experience ও team workflow](phase-03-code-quality/15_DEVELOPER_EXPERIENCE.md) | Setup, profile এবং review workflow |
| [16 — Technical debt register](phase-03-code-quality/16_TECHNICAL_DEBT_REGISTER.md) | ২৩টি findings, evidence ও acceptance criteria |
| [17 — Code quality scorecard](phase-03-code-quality/17_CODE_QUALITY_SCORECARD.md) | ০–৫ rubric, static ratings ও confidence |
| [18 — Refactoring ও improvement strategy](phase-03-code-quality/18_REFACTORING_STRATEGY.md) | KEEP/FIX/EXTRACT ও approach trade-offs |
| [19 — ২৬ ডিসেম্বরের demo priorities](phase-03-code-quality/19_HACKATHON_PRIORITY_RECOMMENDATIONS.md) | P0–P3, demo scope ও validation ordering |
| [20 — Next audit plan](phase-03-code-quality/20_NEXT_AUDIT_PLAN.md) | Pending Phase 04 build, runtime এবং reliability checks |

## Phase 04 — Local Setup, Build and Runtime Verification

Status **Partial**। [Executive summary](phase-04-runtime-verification/00_EXECUTIVE_SUMMARY.md), [Local setup guide](phase-04-runtime-verification/16_COMPLETE_LOCAL_SETUP_GUIDE.md) ও [Runtime matrix](phase-04-runtime-verification/14_RUNTIME_VERIFICATION_MATRIX.md) দিয়ে শুরু করুন।

| Report | বিষয় |
|---|---|
| [00 — Executive summary](phase-04-runtime-verification/00_EXECUTIVE_SUMMARY.md) | স্বতন্ত্র runtime evidence, demo ও coverage verdict |
| [01 — Environment baseline](phase-04-runtime-verification/01_ENVIRONMENT_BASELINE.md) | Debian, Git snapshot, tool versions ও isolation |
| [02 — Environment variables](phase-04-runtime-verification/02_ENVIRONMENT_VARIABLE_MATRIX.md) | Service contracts, template variables ও sensitive inputs |
| [03 — Dependency installation](phase-04-runtime-verification/03_DEPENDENCY_INSTALLATION.md) | Locked npm ও uv, native prerequisites ও retry |
| [04 — Build ও type-check](phase-04-runtime-verification/04_BUILD_TYPECHECK_RESULTS.md) | ৬ application এবং ৭ package-এর build evidence |
| [05 — Service startup](phase-04-runtime-verification/05_SERVICE_STARTUP_VERIFICATION.md) | Actual ports, API health ও graceful shutdown |
| [06 — Database ও auth](phase-04-runtime-verification/06_DATABASE_AUTH_VERIFICATION.md) | Disposable SQLite, unauthenticated boundary ও hosted blockers |
| [07 — Writing engine](phase-04-runtime-verification/07_WRITING_ENGINE_RUNTIME.md) | Synthetic Bangla/Unicode, validation, suggestions ও Apply |
| [08 — LLM integration](phase-04-runtime-verification/08_LLM_INTEGRATION_VERIFICATION.md) | DeepSeek/Gemma fixtures, disabled mode ও live limits |
| [09 — Agent runtime](phase-04-runtime-verification/09_AGENT_RUNTIME_VERIFICATION.md) | Coworker shell, synthetic session, dispatch ও task state |
| [10 — Temporal worker](phase-04-runtime-verification/10_TEMPORAL_WORKER_VERIFICATION.md) | SDK/runtime distinction, ৪২ skip ও prerequisites |
| [11 — Memory, documents ও artifacts](phase-04-runtime-verification/11_MEMORY_DOCUMENT_ARTIFACT_TESTS.md) | Owner scope, native exports ও mock handoff |
| [12 — Frontend ও extension](phase-04-runtime-verification/12_FRONTEND_EXTENSION_SMOKE_TESTS.md) | System Chrome smoke, fixtures ও output failure |
| [13 — Automated tests](phase-04-runtime-verification/13_AUTOMATED_TEST_RESULTS.md) | Suite counts, commands, limits ও gated cases |
| [14 — Runtime matrix](phase-04-runtime-verification/14_RUNTIME_VERIFICATION_MATRIX.md) | Build, start, test ও runtime status by capability |
| [15 — Runtime issue register](phase-04-runtime-verification/15_RUNTIME_ISSUE_REGISTER.md) | Reproduction, severity, limitations ও acceptance |
| [16 — Local setup guide](phase-04-runtime-verification/16_COMPLETE_LOCAL_SETUP_GUIDE.md) | Debian profiles A–D, canaries, troubleshooting ও shutdown |
| [17 — Hackathon readiness](phase-04-runtime-verification/17_HACKATHON_RUNTIME_READINESS.md) | Verified primary/fallback, conditional P0/P1 gates |
| [18 — Next audit plan](phase-04-runtime-verification/18_NEXT_AUDIT_PLAN.md) | Blocked Phase 04 continuation ও proposed Phase 05 |
