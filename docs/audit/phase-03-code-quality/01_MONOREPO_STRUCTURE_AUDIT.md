# 01 — Monorepo structure audit

**উদ্দেশ্য ও পদ্ধতি।** ছয় npm apps, সাত workspace package এবং Python distribution-এর ownership ও dependency direction যাচাই করেছি। Manifest-এর সঙ্গে TypeScript syntax tree-এর literal import/export/dynamic import এবং runtime entry মিলিয়েছি। Phase 02-এর A03/A08/A13 একই register-এ cross-reference করা হয়েছে। [Phase 02 application matrix](../phase-02-architecture/02_APPLICATION_ARCHITECTURE.md) · [Root manifest L8–33](../../../package.json#L8)

## Responsibility matrix

| Area | Ownership এবং downstream | Team boundary |
|---|---|---|
| apps/web-editor | Vite shell, WritingAssistant, Coworker UI, REST client, state adapters। | Principal frontend implementation owner। Shell release editor/Coworker wrappers-এর source টানে। [Shell L12](../../../apps/web-editor/src/WorkspaceShell.tsx#L12) |
| apps/editor | Writing wrapper, owner library, session draft, persistence ও handoff। | পৃথক entry/config; consumes writing engine UI ও coworker client internals। [App L4–12](../../../apps/editor/src/App.tsx#L4) |
| apps/coworker | Standalone bootstrap, navigation ও styles। | CoworkerGate ও workspace components web-editor-এ। [App L1](../../../apps/coworker/src/App.tsx#L1) · [Main L3](../../../apps/coworker/src/main.tsx#L3) |
| apps/web + apps/api | Legacy Next.js editor ও Node-native gateway/WS। | Legacy হলেও Docker/CI maintained। TS package APIs-এর direct consumers। [Web deps L14](../../../apps/web/package.json#L14) · [API deps L13](../../../apps/api/package.json#L13) |
| apps/chrome-extension | MV3 capture/overlay/background ও independent package output। | Writing transport shared by endpoint; local DTO/offset mapping independently maintained। [Manifest L6](../../../apps/chrome-extension/manifest.json#L6) · [Analyzer L51](../../../apps/chrome-extension/src/analyzer.ts#L51) |
| packages/*, shared/ | npm public surfaces এবং cross-language writing contracts/fixtures। | JS ownership partly clear। Root shared/schemas TypeScript alias workspace package exports-এর বাইরে। [Vite aliases](../../../apps/web-editor/vite.config.ts) · [Package matrix](11_SHARED_PACKAGE_BOUNDARIES.md) |
| services/api, services/analysis + local engines, ml/ | Python composition, writing orchestration, deterministic engines, optional ML/training। | Service layers in-process। Optional packages/checkpoints profile-specific। [API L327–353](../../../services/api/shuddho_api/app.py#L327) · [Python packaging L48–65](../../../pyproject.toml#L48) |
| services/coworker | API, repositories, domain services ও Temporal definition। | API ও worker আলাদা entry; same package/ORM schema/release contract। [Container L50](../../../services/coworker/container.py#L50) · [Worker L521](../../../services/coworker/worker.py#L521) |
| scripts/, tests/, infra/ | Release/qualification, CI fixtures, image/local runtime configuration। | Operator and runtime-facing scripts breadth আলাদা করে metric-এ রাখা হয়েছে। [CI L436](../../../.github/workflows/ci.yml#L436) · [Compose L4](../../../infra/compose.coworker.yml#L4) |
| data/, artifacts/, docs/ | Checked-in data/checkpoint metadata, lexicon, plans/evidence। | Asset, runtime code ও audit docs-এর আলাদা lifecycle। Data/checkpoint contents metric-এর বাইরে। [Phase 01 map](../phase-01-discovery/04_CODEBASE_MAP.md) |

## Source graph

```mermaid
flowchart LR
  V["web-editor shell"] --> E["editor wrapper"]
  V --> C["coworker wrapper"]
  E --> V
  C --> V
  R["coworker-client"] --> V
  V --> R
  E --> A["auth and design-system"]
  C --> A
  V --> A
  L["Legacy Next"] --> S["shared"]
  G["Node gateway"] --> S
  G --> N["nlp / config / observability"]
  V --> P["FastAPI via HTTP"]
  G --> P
  X["Extension"] --> H["Configured writing HTTP endpoint"]
```

Graph app/package aggregation দেখায়। Aggregated cycle থেকে initialization-time module cycle প্রতিষ্ঠিত হয় না। Python-এর lazy reverse edges পূর্বের A13-তে আছে। [Phase 02 register](../phase-02-architecture/14_ARCHITECTURE_ISSUE_REGISTER.md)

| Relative source direction | Literal statements | Examples ও impact |
|---|---:|---|
| coworker → web-editor | 6 | Gate, styles, theme; wrapper compiles implementation source। [Main L4–10](../../../apps/coworker/src/main.tsx#L4) |
| editor → web-editor | 10 | Writing App, navigation, APIs, styles, types; handoff import includes direct app type। [App L5–10](../../../apps/editor/src/App.tsx#L5) · [Handoff L1](../../../apps/editor/src/handoff.ts#L1) |
| web-editor → coworker | 5 | Lazy wrapper, shared styles এবং navigation consumers। [Shell L7–12](../../../apps/web-editor/src/WorkspaceShell.tsx#L7) · [Navigation L3](../../../apps/web-editor/src/coworker/WorkspaceNavigation.tsx#L3) |
| web-editor → editor | 2 | Lazy App plus stylesheet entry। [Shell L13](../../../apps/web-editor/src/WorkspaceShell.tsx#L13) · [Main L4](../../../apps/web-editor/src/main.tsx#L4) |
| web-editor → design-system | 1 relative | CSS import bypasses package token export। [Shell L8](../../../apps/web-editor/src/WorkspaceShell.tsx#L8) |
| coworker-client → web-editor | 1 | Package re-export implementation path। [Index L2](../../../packages/coworker-client/src/index.ts#L2) |

**Strengths ও risks।** Workspace scripts ও package names build targeting দেয়। Runtime profiles, Python imports ও source sharing useful। Opposed source directions change/review fan-out বাড়ায়, especially parallel frontend ownership। Dependency graph npm declarations-এর চেয়ে বড়। Normalize barrel/alias directions in bounded changes once three Vite route and build smoke paths are verified। Full build, independent publishability ও runtime cycles অযাচাইকৃত। Local issue index হলো [MONO-001, BUILD-001, DEP-001](16_TECHNICAL_DEBT_REGISTER.md)।
