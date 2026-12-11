# 08 — TypeScript engineering

**Scope ও method।** Root/workspace tsconfig, runtime DTO consumers, shared interfaces, syntax-node counts ও test runner selection তুলনা করেছি। TS parser 5.9.3 grammar parse করেছে, compiler type checking হয়নি।

| Scope | Files | any keyword | Assertions | Non-null assertions | Line ts-ignore / ts-expect-error |
|---|---:|---:|---:|---:|---:|
| Product JS/TS family | 126 | 12 | 178 | 43 | 0 / 0 |
| Tests / test path | 73 | 39 | 261 | 114 | 0 / 0 |
| Scripts JS family | 8 | 0 | 0 | 0 | 0 / 0 |

Counts AST nodes, including as const, compatibility narrowing and declarations। Unsafe assertion count হিসেবে ব্যবহার করা যাবে না। Base strict, noUnusedLocals/Parameters, ES2022/Bundler resolution, skipLibCheck। Legacy Next config noUnusedLocals false। Vite wrappers include sibling source and exclude tests; esbuild test transpile typecheck নয়। [Base L3–19](../../../tsconfig.base.json#L3) · [Next tsconfig L1](../../../apps/web/tsconfig.json#L1) · [Editor tsconfig L15–25](../../../apps/editor/tsconfig.json#L15) · [Runner L58–69](../../../apps/web-editor/test/run-tests.mjs#L58)

| Boundary | Healthy implementation | Confirmed gap / risk |
|---|---|---|
| Coworker REST | Trust-configured base, current owner token, safe error envelope and HTTP status checks। | json<T> casts response; typed actions do not decode nested preview, UI dereferences payload.kind. A malformed successful body can fail render. Server exact approval/hash remains separate and unchanged. TS-001. [Transport L583–614](../../../apps/web-editor/src/coworker/client.ts#L583) · [Actions L1081–1089](../../../apps/web-editor/src/coworker/client.ts#L1081) · [UI L491](../../../apps/web-editor/src/coworker/ActionWorkspace.tsx#L491) |
| Events & artifacts | parseProgress, SSE fields, download MIME/size/hash and UTF-8 explicit bounds। | Preserve these checks when splitting client routes. Error path fixtures for mismatch/reconnect under Phase 04. [Progress L517–525](../../../apps/web-editor/src/coworker/client.ts#L517) · [SSE L651–690](../../../apps/web-editor/src/coworker/client.ts#L651) · [File L1379–1404](../../../apps/web-editor/src/coworker/client.ts#L1379) |
| Writing/extension | Canonical suggestion adapter validates selected top-level values, current writing resolves exact original spans including Unicode cases. | Nested alternatives accepted by array+cast; card reads fields. Extension canonical as any accepts missing suggestions as empty and malformed array can fail. Separate Phase 02 A07 offsets issue. [Adapter L59–89](../../../apps/web-editor/src/lib/suggestionAdapter.ts#L59) · [Card L103–125](../../../apps/web-editor/src/components/SuggestionCard.tsx#L103) · [Extension L89–125](../../../apps/chrome-extension/src/analyzer.ts#L89) · [Span tests L27–40](../../../apps/web-editor/src/lib/suggestionTransaction.test.ts#L27) |
| Legacy WS | Shared validator checks outer envelope। | Nested operation assertion, Node store assumes shape. Legacy Phase 02 scope A08; external exposure unknown. [Shared WS L125–129](../../../packages/shared/src/index.ts#L125) · [WS consumer L41](../../../apps/api/src/ws/document-sync.ts#L41) · [Store L12](../../../apps/api/src/services/documents.ts#L12) |
| Public types / aliases | @shared root fixture/contract paths reused; source and compiled exports intentional by profile। | Cross-app TS scope and façade reverse import makes types change trigger multiple builds. Type-only @tiptap/pm depends on transitive resolution. [Package boundaries](11_SHARED_PACKAGE_BOUNDARIES.md) · [Npm dependency audit](06_NPM_DEPENDENCY_AUDIT.md) |

**Recommendations ও limits।** Add runtime decoders first to mutation-adjacent data (actions preview, suggestion alternatives, extensions); type-only assertions around already-validated values can remain। Use negative fixtures to verify bounded error and safe fail; then compile all impacted entry points. No malformed provider/network response generated in this audit. [TS-001](16_TECHNICAL_DEBT_REGISTER.md)
