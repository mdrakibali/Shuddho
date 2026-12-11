# 04 — Build ও type-check results

## চালানো build commands

Committed lock, clean dotenv state, Node 22.23.5 ও npm 10.9.9 ব্যবহার করেছি। Audit env-এ npm_config_offline=true, NEXT_TELEMETRY_DISABLED=1 এবং NEXT_IGNORE_INCORRECT_LOCKFILE=1 ছিল। Shell build-এ VITE_COWORKER_ENABLED=false এবং extension packaging পরীক্ষায় alternate base http://127.0.0.1:18080 দিয়েছি। [root scripts L18–33](../../../package.json#L18) · [Workspace tooling audit](../phase-03-code-quality/12_BUILD_TOOLING_AUDIT.md)।

| Application or package | Command | Exit · elapsed | Output / result |
|---|---|---|---|
| @shuddho/api + @shuddho/config, @shuddho/observability, @shuddho/shared, @shuddho/nlp | npm run build --workspace @shuddho/api | 0 · 11.19 s combined | BUILD VERIFIED tsc dependencies and API dist/server.js. [Sequence L9](../../../apps/api/package.json#L9) |
| @shuddho/web-editor | npm run build:web-editor | 0 · 16.00 s | BUILD VERIFIED tsc --noEmit + Vite dist/ + rollout JSON; max shown JS chunk 622.09 kB, warning >500 kB। |
| @rukh/editor | npm run build:editor | 0 · 12.91 s | BUILD VERIFIED tsc + Vite dist/, shown main JS 298.95 kB। |
| @rukh/coworker | npm run build:coworker | 0 · 13.65 s | BUILD VERIFIED tsc + Vite dist/, warning 809.27 kB main JS। |
| @shuddho/chrome-extension | npm run build:extension | 0 · 1.85 s | BUILD VERIFIED compilation; **FAIL packaged artifact** missing manifest paths and alternate API base still resolves default. [Extension evidence](12_FRONTEND_EXTENSION_SMOKE_TESTS.md) |
| @shuddho/web | npm run build --workspace @shuddho/web | 0 · 25.86 s | BUILD VERIFIED .next/BUILD_ID, native SWC present, static / and frontend type/lint validity checks as built-in Next. Generated next-env.d.ts changed in disposable copy only; original untouched. |
| @rukh/auth, @rukh/coworker-client, @rukh/design-system | Source exports participate in app builds | — | No separate build script; successful consuming workspace type/bundle paths observed। [Public interfaces](../phase-03-code-quality/11_SHARED_PACKAGE_BOUNDARIES.md) |
| Docker images / root build | Not run | — | Docker executable unavailable. Individual workspace builds already establish equivalent selected build coverage; legacy image context conflict remains SOURCE VERIFIED. |

Standalone lint script পাওয়া যায়নি। Download করতে পারে এমন npm runner ব্যবহার করিনি। Compiled package outputs audit copy-তে মিলিয়েছি। Chunk sizes Vite build warning থেকে নেওয়া; browser performance মাপা হয়নি। [Test results](13_AUTOMATED_TEST_RESULTS.md) · [Runtime matrix](14_RUNTIME_VERIFICATION_MATRIX.md)
