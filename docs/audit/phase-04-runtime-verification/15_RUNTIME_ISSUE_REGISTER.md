# 15 — Runtime issue register

এই register-এ code/artifact failure, environment blocker ও prior finding-এর runtime confirmation আলাদা status পেয়েছে। Severity প্রযোজ্য profile ও demo scope অনুযায়ী। Command disposable HEAD copy বা synthetic input-এর জন্য।

### BUILD-004 — Extension bundle paths and URL

| Field | Evidence |
|---|---|
| Severity / status / confidence | High for extension · **FAIL** bundle validity · উচ্চ। TypeScript build নিজে 0। |
| Reproduction / preconditions | Locked npm install; run `SHUDDHO_EXTENSION_API_BASE_URL=http://127.0.0.1:18080 npm run build:extension`। dist/manifest.json-এর service_worker ও content_scripts js path এবং dist/popup.html থেকে referenced scripts resolve করুন। Built `dist/apps/chrome-extension/src/config.js` ESM হিসেবে import করে `getDefaultApiBaseUrl()` পড়ুন। |
| Expected / actual | Declared files resolve ও configured API URL থাকে। JSON MV3 valid, build exit 0, local host permission extended; dist/src/{background,content,popup}.js missing; output dist/apps/chrome-extension/src। Getter :18080-এর জায়গায় :4000। |
| Cause | TypeScript emit path manifest/popup layout থেকে আলাদা; same token global replacement default detection-এর comparison literal-ও বদলায়। [TS config L8](../../../apps/chrome-extension/tsconfig.json#L8) · [Manifest L13](../../../apps/chrome-extension/manifest.json#L13) · [Popup](../../../apps/chrome-extension/src/popup.html) · [Builder L13](../../../scripts/build-extension.mjs#L13) · [Config L4](../../../apps/chrome-extension/src/config.ts#L4) |
| Impact and proposed qualification | Installable demo blocked; extension-only impact। Correct output/path contract and replace config sentinel unambiguously। Accept build in a clean temp copy only after declared files exist, overridden URL is returned, Chrome test profile loads MV3, and synthetic local request reaches chosen origin। Medium regression risk for module loading/extension update, preserve permissions and default. Related Phase 03 BUILD-002 scripted test discovery; distinct from BUILD-001 legacy Docker। |

### START-001 — Root dev port drift

| Field | Evidence |
|---|---|
| Status / severity | **PARTIAL**, Medium developer impact, উচ্চ confidence for observed output। 5173 occupancy cause unverified। |
| Reproduction | `npm run dev:all` under Profile A, probe 127.0.0.1:8000/health and expected Vite port 5173। Root starts only writing pair। On a separately owned listener at 5173, Vite default auto-increment can also be observed। |
| Expected / actual | Fixed documentation URL reachable or clear startup stop। API healthy, console `Port 5173 is in use, trying another one...`, selected `localhost:5174`, initial fixed-port check timeout। Process intentionally stopped after capture। |
| Evidence / improvement | Root scripts and Vite startup default। Use explicit verified ports and treat first busy port as actionable condition। Acceptance both advertised URLs probe and any port conflict surfaced before demo। Small change, low risk if old aliases remain usable। [Root L18](../../../package.json#L18) · [Startup](05_SERVICE_STARTUP_VERIFICATION.md) |

### NLP-001 — Local correctedText preview

| Field | Evidence |
|---|---|
| Status / severity | **PARTIAL**, Medium, উচ্চ confidence for response difference। Contract impact depends on client use। |
| Reproduction | Profile A, POST /api/check text `আমি  বাংলা লিখি ।`, language bn, includeLLM:false। Compare direct analyze handler output for same text and Chrome Apply। HTTP 200, 2 local suggestions। |
| Expected / actual | Consistent preview semantics for deterministic suggestions across clients। Canonical correctedText unchanged, analyze corrected_text applied locally; Chrome Apply works for selected suggestion। Root source has explicit branch for rebuilding qualifying AI preview; final fallback uses original text। |
| Impact / follow-up | Consumers that use correctedText alone may display original text despite findings। Keep valid suggestions and exact spans, decide contract and test local/AI/timeout cases together। Medium risk to client assumptions, use compatibility regression fixtures। Related A12 preview/assessment, independent of its long-text cap concern। [Analyze L470](../../../services/api/shuddho_api/app.py#L470) · [Preview L647](../../../services/api/shuddho_api/app.py#L647) · [Writing evidence](07_WRITING_ENGINE_RUNTIME.md) |

### Prior confirmations এবং environment blockers

| ID · Status · Severity / confidence | Preconditions and repro | Expected / actual, evidence, consequence | Next, acceptance and risk |
|---|---|---|---|
| A01 · runtime evidence added · High / উচ্চ | Direct `check_canonical`, LLM disabled, global always, includeLLM=false। | Requested true despite explicit false; attempted=false & used=false, 2 local findings। Runtime policy divergence reproduced; no external execution. [Decision L542](../../../services/api/shuddho_api/app.py#L542) · [Phase 02 A01](../phase-02-architecture/14_ARCHITECTURE_ISSUE_REGISTER.md) | Clarify explicit-off vs global precedence before provider demo। Mock transport must see zero calls when intent denied and diagnostics match. Medium API compatibility risk। |
| ENV-001 · recovered · Informational / উচ্চ | Run npm ci --offline or selected tests in initial sandbox। | Installed native executable spawnSync EPERM, JS listen EPERM, Python TestClient timeout; approved exact scope reruns exit 0। Application dependency and test gates pass under valid runtime permissions। [Install](03_DEPENDENCY_INSTALLATION.md) · [Tests](13_AUTOMATED_TEST_RESULTS.md) | Use reviewed constrained environment supporting local spawn/thread/socket, keep outbound deny for tests. Re-run selected suites unchanged; low risk when approvals and isolation apply। |
| DB-001 · BLOCKED hosted auth/PG · High if live Coworker is required / উচ্চ | Enable Coworker with empty DB; with approved disposable SQLite migrate+start। | Empty DSN exit 1 `SHUDDHO_COWORKER_DATABASE_URL is required`; fresh SQLite migration check exit 1 then migration/check 0 and anonymous 401। No qualified live identity or PG here। [DB evidence](06_DATABASE_AUTH_VERIFICATION.md) · [Config L235](../../../services/coworker/config.py#L235) | Provide isolated two-user test identity plus new PG test database and migrations. Acceptance sign-in/logout, cross-owner deny, refresh/restart and object readback। Medium integration risk; never reuse production credentials। |
| WF-001 · BLOCKED · High if durable Coworker is required / উচ্চ | Select real Temporal/replay test modules with default flags। | 42 skipped; client library present, no isolated Temporal server, worker or actual restart/replay demonstrated। [Worker](10_TEMPORAL_WORKER_VERIFICATION.md) | Start reviewed isolated cluster with matching queue, verify worker poll, cancellation, checkpoint/replay and one result. Medium rollout risk; fake dispatch evidence remains scoped। |
| LLM-001 · BLOCKED live · Informational for A / উচ্চ | No provider key approved, check /api/llm/debug and offline provider tests। | GET 200 unavailable; DeepSeek/Gemma mocks pass, live configuration/access unknown। [LLM](08_LLM_INTEGRATION_VERIFICATION.md) | Qualify provider only separately with approved credentials and budget, select explicit fallback. Acceptance structured result and transparent failure without losing local findings। |
| A15 · SOURCE VERIFIED checkout difference · Informational / উচ্চ for diff | Compare unstaged package-lock.json and HEAD; npm ci used HEAD copy। | Eight platform optional dependency objects absent in pre-existing mutable lock; tested HEAD install passes. Dirty lock impact unverified। [Baseline](01_ENVIRONMENT_BASELINE.md) · [Phase 02 A15](../phase-02-architecture/14_ARCHITECTURE_ISSUE_REGISTER.md) | Validate intended lock on supported host matrix when authorized, preserve user work; local result applies to tested lock, low risk। |

Google Fonts blocked subrequests and the anonymous modal locator timeout are recorded as smoke limits in [Frontend tests](12_FRONTEND_EXTENSION_SMOKE_TESTS.md)। No collection of production availability, deployed service identities or privileged actions.
