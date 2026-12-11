# 17 — Code quality scorecard

## Rubric ও coverage

Ordinal ০–৫। **০** usable practice absent with evidence, **১** blocking gaps dominate, **২** usable with recurring ownership/consistency gaps, **৩** healthy baseline with bounded gaps, **৪** consistent and verified across most covered paths, **৫** mature practice and reproducible verification demonstrated across scope। **Not Assessed** evidence insufficient। Scores engineering judgment from cited static evidence; no aggregate, runtime quality %, coverage or vulnerability score inferred.

| Category | Score | Strengths, weaknesses ও coverage | Confidence / improvement |
|---|---:|---|---|
| Monorepo organization | 3 | Six apps/seven packages, Python/JS runtime split; shared source ownership crosses wrappers। [Graph](01_MONOREPO_STRUCTURE_AUDIT.md) | উচ্চ static. Preserve npm workspace and explicit targets. |
| Package boundaries | 2 | Public auth/NLP/config exports; coworker client re-export and app-internal imports reduce independence। [Package matrix](11_SHARED_PACKAGE_BOUNDARIES.md) | উচ্চ. Move existing client ownership in bounded slices. |
| Module organization | 3 | Domain folders/helpers, centralized App/API/repos with broad responsibilities। [Organization](02_FOLDER_MODULE_ORGANIZATION.md) | উচ্চ evidence, medium benefit forecast. Extract one transactional/UI seam at a time. |
| Code readability | 3 | Typed states, named helpers, focused tests; deeply nested operator CLI and complex UI flows। [Metrics](03_CODEBASE_METRICS_COMPLEXITY.md) | মাঝারি. Use source-linked, tested branch extraction. |
| Maintainability | 2 | Clear guard layers, drift in validators/profiles/cleanup and duplicate context. [Duplication](04_DUPLICATE_CODE_AUDIT.md) · [Register](16_TECHNICAL_DEBT_REGISTER.md) | মাঝারি-উচ্চ. Prioritize tested consistency over broad consolidation. |
| TypeScript | 3 | Strict baseline, relatively limited any, meaningful artifact/SSE validators; generic casts leave critical nested REST/WS shape gaps। [TS audit](08_TYPESCRIPT_QUALITY_AUDIT.md) | উচ্চ. Add focused runtime decoders plus compile fixtures. |
| React | 3 | Abort/stale protections in writing and conversation; Browser/Sandbox polls and storage access gaps। [React audit](09_REACT_FRONTEND_ENGINEERING.md) | উচ্চ source, behavior timing unmeasured. |
| Python | 3 | Optional engines, typed repository errors, durable claim checks; cache/cleanup/timing exceptions and broad roles। [Python audit](10_PYTHON_CODE_QUALITY.md) | উচ্চ source. Target concurrency/failure fixtures first. |
| Dependency hygiene | 2 | Locks, intentional React profiles and optional ML; direct imports/peer gaps and pip/frozen asymmetry। [npm](06_NPM_DEPENDENCY_AUDIT.md) · [Python](07_PYTHON_DEPENDENCY_AUDIT.md) | উচ্চ declarations, clean installs unverified. |
| Build configuration | 2 | Scoped CI and workspace builds; legacy Docker context conflict, extension collection gap, rollout casing. [Build audit](12_BUILD_TOOLING_AUDIT.md) | উচ্চ configuration, no execution. |
| Error handling | 3 | Local fallback, sanitized typed errors, receipts; transport finalization/status differences. [Error audit](14_ERROR_HANDLING_AUDIT.md) | উচ্চ source. Assert primary error, terminal status, log safety. |
| Testability | 3 | Synthetic, history/replay and mandatory collection test source; manual enumeration and large in-process coordination. [Build](12_BUILD_TOOLING_AUDIT.md) · [CI L929](../../../.github/workflows/ci.yml#L929) | মাঝারি. Profile collection parity and deterministic race fixtures. |
| Documentation consistency | 3 | README/AGENTS, profiles & roadmap; brand/default command and dated descriptions can confuse. [DX audit](15_DEVELOPER_EXPERIENCE.md) | মাঝারি. Publish correct route/profile matrix. |
| Developer experience | 2 | Scoped aliases and strict types; dev:all wording, multiple install contexts and app dependencies lengthen onboarding. [DX audit](15_DEVELOPER_EXPERIENCE.md) | মাঝারি. Verify fresh setup in isolated sandbox. |
| Future extensibility | 3 | Typed tools, provider adapters, workflow history and additive schemas; application import ownership and centralized classes affect parallel work. [Shared boundaries](11_SHARED_PACKAGE_BOUNDARIES.md) · [Python](10_PYTHON_CODE_QUALITY.md) | মাঝারি. Incremental ownership and tested compatibility. |
| Vulnerability status / runtime performance / test coverage | **Not Assessed** | Manifest and existing fixture source support intent only; no advisory query, benchmark, runtime or coverage execution. | Later approval and exact evidence required. |

**Interpretation।** Most domains have workable ৩/৫ static baseline, isolated ownership/build/dependency hygiene call for focused ২/৫ improvements। Improve the measured gaps and re-score after Phase 04 demonstrates runtime and reproducibility। [Strategy](18_REFACTORING_STRATEGY.md)
