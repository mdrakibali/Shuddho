# 11 — Shared package public interfaces

**Scope ও method।** Package manifests, source exports, representative consumers and build outputs compare। Manifest private scopes, types and CSS/source export implications verified। Independent package installation/publish not exercised।

| Package/module | Intended public surface | Consumers, owner and boundary finding |
|---|---|---|
| @rukh/auth | source TS index, publicAuthConfig/getRukhAuthClient, Supabase dependency | CoworkerGate + Editor; share SDK client by config, preserve storage key. App-local test clone DUP-001. [Manifest](../../../packages/auth/package.json) · [Index L4–33](../../../packages/auth/src/index.ts#L4) |
| @rukh/coworker-client | source TS index re-export | app-internal CoworkerClient implementation/types; source graph reverse direction. [Manifest](../../../packages/coworker-client/package.json) · [Index L2](../../../packages/coworker-client/src/index.ts#L2) |
| @rukh/design-system | source index + tokens.css exports; TSX UI primitives | Wrapper Vite consumers and shell direct CSS. React peer omission/consumer compiler dependency. [Manifest L6](../../../packages/design-system/package.json#L6) · [Index](../../../packages/design-system/src/index.ts) |
| @shuddho/config | dist/index.js / types, tsc | Node runtime config compatibility and env defaults. Explicit per-package output target. [Manifest](../../../packages/config/package.json) · [Index](../../../packages/config/src/index.ts) |
| @shuddho/observability | dist/index.js / declarations | Node timing/scrub helpers, separate from Python telemetry. Interface small and runtime-specific. [Manifest](../../../packages/observability/package.json) · [Index L2](../../../packages/observability/src/index.ts#L2) |
| @shuddho/nlp | dist/index.js + declarations, @shuddho/shared dependency | Node compatibility orchestrator local provider; mock exported/tested. Preserve fast local fallback and independent Python authority. [Manifest](../../../packages/nlp/package.json) · [Index](../../../packages/nlp/src/index.ts) |
| @shuddho/shared | dist/index.js/types, canonical wire helpers, WS parsing | Legacy Next/Node depend on public package; no need for app-internal imports here. [Manifest](../../../packages/shared/package.json) · [WS parser L125](../../../packages/shared/src/index.ts#L125) |
| root shared/schemas | Python Pydantic models + root TS contracts alias | Writing FastAPI and Vite/extension TS compile alias; shared outside npm workspace manifests. Keep canonical transforms and Unicode behavior tested. [Python models](../../../shared/schemas/python_models.py) · [TS contracts](../../../shared/schemas/contracts.ts) |

## Recommended staged extraction

**MONO-001 / A03**। Move Coworker transport DTO validators/client implementation ownership behind existing @rukh/coworker-client export, one endpoint family at a time. Editor and Coworker use public export, shell uses same path. Preserve auth current-owner closure, trusted base, SSE and content readback. Package cannot import app internals after slice. Risk medium; independent builds, handoff/stream/workspace tests prerequisite.

**DUP-001**। Test public auth validator first and eliminate app clone only after exact config behavior captured. No client/session refactor needed. **DEP-001**। Use design token export from shell; document React/TSX consumer requirements and test peers for selected React version. **DUP-002**। Python pure helpers can live in dependency-light existing module after behavior parity; transport and workflow code remain owned by respective domains. [Duplication report](04_DUPLICATE_CODE_AUDIT.md)

Auth and design package reuse, small legacy packages and exclusive provider adapters are strengths. Benefits expected as reduced cross-app rebuild/test fan-out; runtime/standalone build changes unmeasured. [Monorepo matrix](01_MONOREPO_STRUCTURE_AUDIT.md) · [Register](16_TECHNICAL_DEBT_REGISTER.md)
