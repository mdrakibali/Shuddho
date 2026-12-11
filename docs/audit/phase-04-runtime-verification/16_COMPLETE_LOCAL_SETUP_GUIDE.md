# 16 — Debian local setup guide

**প্রথম পছন্দ Profile A।** Clean clone বা isolated checkout ব্যবহার করুন। Audit committed HEAD lock দিয়ে হয়েছে। বিদ্যমান `.env` copy করবেন না; API dotenv loader unset নাম পূরণ করে। Source checkout-এ existing lock edits থাকলে preserve করে installation disposable copy-তে করুন। [Environment baseline](01_ENVIRONMENT_BASELINE.md) · [Install evidence](03_DEPENDENCY_INSTALLATION.md)

## Shared prerequisites

- Debian 13 x86_64, Node 22.23.5/npm 10.9.9, system Python 3.13.5 ও uv 0.7.22 দিয়ে audit হয়েছে। Manifest অনুযায়ী Node `>=22.0.0` ও Python `>=3.11,<3.15`। Existing per-user Node installation থাকলে সেই bin dir PATH-এ আগে দিন। uv executable PATH-এ রাখুন, অথবা CI pin অনুযায়ী অনুমোদিত wheel isolated directory-তে extract করুন। এই setup-এর জন্য sudo বা global package install দরকার হয়নি। [Node engines](../../../package.json#L5) · [Python manifest](../../../pyproject.toml#L6) · [CI uv pin](../../../.github/workflows/ci.yml#L48)
- Repo root থেকে versions inspect ও locked install। Public registry access অথবা matching caches দরকার। `npm ci` replaces target node_modules; use a new checkout where no user processes rely on it. `uv` uses system Python। Coworker extra separate under Profile C.

```bash
node --version
npm --version
python3 --version
uv --version
npm ci --no-audit --no-fund
UV_PYTHON_DOWNLOADS=never uv lock --check --python /usr/bin/python3
UV_PYTHON_DOWNLOADS=never uv sync --frozen --python /usr/bin/python3 --group dev --group ci-runtime-imports
```

Sandbox esbuild spawn `EPERM` or localhost `listen EPERM` → native child/socket permission issue for that isolated execution। Platform SWC or Python wheel cache miss → use matching locked package caches or authorized registry access, do not regenerate lock। [Install](03_DEPENDENCY_INSTALLATION.md)

## Profile A — Minimal writing assistant · PASS

**Terminal 1** — repo root, Python writing API। If 18080 occupied, pick another free localhost port and use it consistently in all commands।

```bash
env SHUDDHO_ENABLE_LLM=false SHUDDHO_LLM_ON_CHECK=never \
  SHUDDHO_DETECTOR_ENABLED=false SHUDDHO_CORRECTOR_ENABLED=false \
  SHUDDHO_COWORKER_ENABLED=false SHUDDHO_LOG_RAW_TEXT=false \
  .venv/bin/python -m uvicorn services.api.shuddho_api.app:app --host 127.0.0.1 --port 18080
```

**Terminal 2** — Vite direct to Python। This bound/strict command avoids root alias port drift।

```bash
cd apps/web-editor
env VITE_API_BASE_URL=http://127.0.0.1:18080 VITE_COWORKER_ENABLED=false \
  ../../node_modules/.bin/vite --host 127.0.0.1 --port 15173 --strictPort
```

**Terminal 3** — canaries and browser। HTTP requests bounded।

```bash
curl --fail --max-time 5 http://127.0.0.1:18080/health
curl --fail --max-time 5 http://127.0.0.1:18080/health/deep
curl --fail --max-time 5 http://127.0.0.1:18080/api/llm/debug
curl --fail --max-time 8 http://127.0.0.1:18080/api/check \
  -H 'Content-Type: application/json' \
  --data '{"text":"আমি  বাংলা লিখি ।","language":"bn","options":{"includeLLM":false}}'
curl --fail --max-time 5 -o /dev/null http://127.0.0.1:15173/writing
```

Open `http://127.0.0.1:15173/writing` (or root writing entry), type sample and choose **Check Text** then **Apply** for spacing। Expect two local suggestions, status 200, LLM not used, and textarea change on Apply। Backend-only fallback runs Terminal 1 + canary without npm/Vite। Optional gateway :4000 not needed; stock Node server listen is hostless, the audit used a loopback-bounded launcher. `npm run dev:all` is an alternative pair on :8000 plus Vite output port, uses `python` on PATH and does not launch the worker or gateway. [Startup evidence](05_SERVICE_STARTUP_VERIFICATION.md) · [Writing](07_WRITING_ENGINE_RUNTIME.md)

Stop Terminal 2 then Terminal 1 with Ctrl+C and confirm Uvicorn shutdown. Keep captured logs free of user text. Profile supports local deterministic writing and no account/document persistence, live AI review or agent tasks.

### ঐচ্ছিক gateway ও legacy shells

Profile A-এর API চালু রেখে repo root থেকে Node gateway smoke চালানো যায়। নিচের loopback launcher stock server-এর একই app ও document-sync wiring ব্যবহার করে। Audit-এ upstream port :8000 ছিল; বিদ্যমান Profile A :18080 ব্যবহার করলে এই variant। npm run dev:api ও dev:gateway উভয়ই @shuddho/api-এর hostless bind entry ব্যবহার করে। [Entry L7](../../../apps/api/src/server.ts#L7)

```bash
npm run build --workspace @shuddho/api
PORT=4000 SHUDDHO_PYTHON_API_URL=http://127.0.0.1:18080 node --input-type=module <<'JS'
import { createServer } from 'node:http';
import { createApp } from './apps/api/dist/app.js';
import { attachDocumentSync } from './apps/api/dist/ws/document-sync.js';
const app = createApp();
const server = createServer(app);
attachDocumentSync(server, app.locals.documents);
server.listen(Number(process.env.PORT), '127.0.0.1');
JS
```

অন্য terminal থেকে `curl --fail --max-time 5 http://127.0.0.1:4000/health` এবং Profile A-এর synthetic POST port :4000-এ ব্যবহার করুন। Gateway test শেষে ওই terminal-এ Ctrl+C। Legacy Next shell-এর জন্য root-এ `NEXT_TELEMETRY_DISABLED=1 npm run build --workspace @shuddho/web`, তারপর apps/web থেকে `NEXT_TELEMETRY_DISABLED=1 node node_modules/next/dist/bin/next start --hostname 127.0.0.1 -p 3000`। `http://127.0.0.1:3000`-এ shell response পর্যবেক্ষণ করা হয়েছে। এর browser writing journey যাচাই বাকি। [Startup](05_SERVICE_STARTUP_VERIFICATION.md)

## Profile B — Writing with AI · MOCK VERIFIED

Start with Profile A prerequisites। Use an approved isolated provider account only for future live testing. In API Terminal 1 replace explicit off/never overrides with profile-specific env. Keep detector/corrector off, Coworker off, localhost binding and short synthetic text. Shell placeholders below describe credential inputs; leave placeholder keys unset during offline tests।

| Backend environment | DeepSeek | Gemma |
|---|---|---|
| SHUDDHO_ENABLE_LLM | true for separately authorized live run | true for separately authorized live run |
| SHUDDHO_LLM_ON_CHECK | manual | manual |
| SHUDDHO_LLM_PROVIDER | deepseek | gemma |
| Provider backend credential | DEEPSEEK_API_KEY from approved secret entry | GOOGLE_API_KEY from approved secret entry |
| Optional model | DEEPSEEK_MODEL supported by authorized account, keep repo default unless approved | GEMMA_MODEL supported by authorized account |
| Browser | Profile A Vite, same VITE_API_BASE_URL | same |

Verify `/api/llm/debug` configured state without printing secrets। For this audit the validation command is the mocked provider subset in Profile D। Real Deep AI Review can invoke paid infrastructure; run only during separately approved qualification and test local fallback first। UI language/spans, timeout and warning paths have mock evidence। Stop frontend/API as in A। [LLM evidence](08_LLM_INTEGRATION_VERIFICATION.md)

## Profile C — Coworker and Personal Agent · PARTIAL, complete chain BLOCKED

### C1 — Disposable local SQLite + anonymous boundary

Requires base dependencies, Coworker extra, fresh SQLite file and local storage directory. Pick a free port such as 46587 for this short test, use synthetic HTTPS issuer (`.test` reserved), no live identity. Type the following in a dedicated Terminal 1 where the scoped exports are temporary.

```bash
UV_PYTHON_DOWNLOADS=never UV_PROJECT_ENVIRONMENT=.venv-coworker uv sync --frozen \
  --python /usr/bin/python3 --group dev --group ci-runtime-imports --extra coworker
demo_state="$(mktemp -d /tmp/rukh-coworker-smoke.XXXXXX)"
export SHUDDHO_COWORKER_ENABLED=true SHUDDHO_COWORKER_ENV=development
export SHUDDHO_COWORKER_DATABASE_URL="sqlite:///${demo_state}/coworker.sqlite3"
export SHUDDHO_AUTH_ISSUER=https://identity.example.test/auth/v1
export SHUDDHO_COWORKER_STORAGE=local SHUDDHO_COWORKER_LOCAL_STORAGE="${demo_state}/files"
export SHUDDHO_TEMPORAL_ADDRESS=127.0.0.1:7233 SHUDDHO_TEMPORAL_TLS=false
export SHUDDHO_ENABLE_LLM=false SHUDDHO_DETECTOR_ENABLED=false SHUDDHO_CORRECTOR_ENABLED=false
export SHUDDHO_LLM_ON_CHECK=never SHUDDHO_LOG_RAW_TEXT=false
.venv-coworker/bin/python -m services.coworker.migrate
.venv-coworker/bin/python -m services.coworker.migrate --check
.venv-coworker/bin/python -m uvicorn services.api.shuddho_api.app:app --host 127.0.0.1 --port 46587
```

Terminal 2: `curl --fail --max-time 5 http://127.0.0.1:46587/health` then `curl -sS --max-time 5 -o /dev/null -w '%{http_code}\n' http://127.0.0.1:46587/api/v1/me` → 200 health, 401 me। This check was executed with equivalent allowlisted env and newly created state. Missing DSN fails at import, initial blank DB migration check fails. Teardown Ctrl+C Terminal 1 and close dedicated shells; review disposable state before deleting. [SQLite evidence](06_DATABASE_AUTH_VERIFICATION.md)

### C2 — Configured PostgreSQL, Temporal and test identity · unverified recipe

Run only in explicitly approved, new local project। Need Docker + Compose and images, test Supabase project/issuer and public browser key, approved synthetic accounts, ports :5433 (Postgres), :7233/:8233 (Temporal/client UI), :8000 (API), :15173 (Vite)। Compose overrides database URL/storage/Temporal to its project network and runs migration after PG is healthy; worker shares local files volume। Environment must be prepared in a disposable checkout; Compose expects root `.env.coworker` based on `.env.coworker.example` (restrict file permissions, credentials offline/in private terminal). Use `SHUDDHO_AUTH_ISSUER=https://<approved-test-host>/auth/v1`, `SHUDDHO_AUTH_AUDIENCE=authenticated`, `SHUDDHO_ENABLE_LLM=false`, `SHUDDHO_LLM_ON_CHECK=never`, log raw text false, `SHUDDHO_ALLOWED_ORIGINS=http://127.0.0.1:15173` and explicit feature flags per journey। For core agent qualification only, align API/worker work/artifact/runtime/agent flags per config dependencies. Keep planner, external actions, connectors, research, sandbox/browser, push, recurring work off until independently qualified. Test identity requires sanctioned redirects at localhost, no managed production issuer. [Compose L5–56](../../../infra/compose.coworker.yml#L5) · [Settings L229](../../../services/coworker/config.py#L229) · [Full env matrix](02_ENVIRONMENT_VARIABLE_MATRIX.md)

Terminal 1 — repo root, verify environment targets and new isolated Compose project ID, then start stack (port collision → stop setup and choose new reviewed mappings; do not kill listener)।

```bash
docker compose -p rukh-coworker-qualification -f infra/compose.coworker.yml up --build
```

Terminal 2 — after migration exit 0 and API/worker ready, start Vite with approved public values (substitute the two placeholder inputs privately, published VITE vars must never contain backend secrets)।

```bash
cd apps/web-editor
env VITE_COWORKER_ENABLED=true VITE_API_BASE_URL=http://127.0.0.1:8000 \
  VITE_COWORKER_API_BASE_URL=http://127.0.0.1:8000 \
  VITE_SUPABASE_URL='https://<approved-test-host>' \
  VITE_SUPABASE_PUBLISHABLE_KEY='<test-publishable-key>' \
  ../../node_modules/.bin/vite --host 127.0.0.1 --port 15173 --strictPort
```

Terminal 3 — `curl --fail --max-time 5 http://127.0.0.1:8000/health`, check unauthenticated /api/v1/me returns 401, Temporal UI `http://127.0.0.1:8233` and worker poll queue (default shuddho-documents-v1); browser `http://127.0.0.1:15173/coworker` then test identity sign-in and single safe local task to receipt। /writing is editor entry. Standalone apps can also be served by Terminal 2 command from apps/editor on :5175 and apps/coworker on :5174 using corresponding allowed origins/redirects. For standalones those startup/HTTP shells alone were verified। For approved isolated host worker instead of Compose, install coworker extra and invoke `.venv-coworker/bin/python -m services.coworker.worker` with matching local DB, storage, queue, namespace and flags (development TLS false only for local server) and confirm its logs/poll. Dockerfile profile uses Python 3.11 with fonts/Pango for native exports. [Worker](10_TEMPORAL_WORKER_VERIFICATION.md) · [Dockerfile](../../../Dockerfile.coworker#L1)

If login is unconfigured, check both browser VITE_SUPABASE inputs and issuer/audience; never enter personal credentials in demo। If task remains pending verify database revision, API/worker same queue/release flags and actual worker poll before changing settings। If fonts are missing, compare native font prerequisites in Dockerfile. Profiles requiring actual providers, managed private S3, connector credentials, approval and recurring workflows need separate qualification. Shutdown own Vite then own Compose via Ctrl+C and `docker compose -p rukh-coworker-qualification -f infra/compose.coworker.yml down` only for the newly created project; volumes preserved by default. [Agent evidence](09_AGENT_RUNTIME_VERIFICATION.md)

## Profile D — Safe automated tests · selected suites verified

Use isolated checkout, locked installs, empty production env, no paid keys, test-only temp state. Review [actual results + targets](13_AUTOMATED_TEST_RESULTS.md) for coverage and exact logs. Run from root.

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q -rs \
  tests/test_frontend_backend_only.py tests/test_suggestion_validation.py \
  tests/test_normalizer.py tests/test_rule_engine.py tests/test_rule_modules.py tests/test_spell_engine.py \
  tests/test_deepseek_provider.py tests/test_llm_pipeline.py tests/test_gemma_only_runtime.py
npm test --workspace @shuddho/web-editor
npm test --workspace @rukh/editor
npm test --workspace @rukh/coworker
npm test --workspace @shuddho/web
npm test --workspace @shuddho/shared
npm test --workspace @shuddho/nlp
```

Python API/Coworker selected fixture suites also passed via temporary socket-guard script. For reproducing in a reviewed disposable shell, write the following to a temporary file such as `<scratch>/pytest_no_egress.py`, use `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, then `.venv/bin/python <scratch>/pytest_no_egress.py -q -rs tests/test_api_app.py` and `.venv-coworker/bin/python` with Coworker target list. This in-process guard complements any network isolation; no managed service should be reachable or configured.

```python
import socket
import sys
import pytest

def deny_network(*args, **kwargs):
    raise OSError("Offline fixture run: outbound sockets and DNS disabled")

socket.socket.connect = deny_network
socket.socket.connect_ex = deny_network
socket.getaddrinfo = deny_network
sys.exit(pytest.main(sys.argv[1:]))
```

Browser roundtrip-এর জন্য existing Playwright ও system Chrome লাগে। নিম্নের launcher repo root থেকে Playwright load করে, browser sandbox সক্রিয় রাখে, service worker বন্ধ করে এবং loopback ছাড়া network route abort করে। Existing test-এর fixture route synthetic auth/storage handle করে। Temporary file হিসেবে `<scratch>/roundtrip-guard.mjs`-এ রাখুন।

```js
import { createRequire } from "node:module";
import { resolve } from "node:path";

const require = createRequire(resolve("package.json"));
const { chromium } = require("playwright");
const launch = chromium.launch.bind(chromium);
chromium.launch = async (options) => {
  const browser = await launch({ ...options, chromiumSandbox: true, timeout: 15000 });
  const newContext = browser.newContext.bind(browser);
  browser.newContext = async (contextOptions) => {
    const context = await newContext({ ...contextOptions, serviceWorkers: "block" });
    await context.route("**/*", (route) => {
      const { hostname } = new URL(route.request().url());
      return ["127.0.0.1", "localhost", "[::1]"].includes(hostname)
        ? route.fallback()
        : route.abort();
    });
    return context;
  };
  return browser;
};
```

```bash
SHUDDHO_TEST_BROWSER=/usr/bin/google-chrome timeout --signal=INT --kill-after=5s 90s \
  node --import <scratch-path>/roundtrip-guard.mjs --test apps/web-editor/test/writing-roundtrip-browser.test.mjs
```

Command-এ `<scratch-path>` প্রকৃত absolute path দিয়ে বদলান। Dedicated environment অনুমোদিত না হওয়া পর্যন্ত `SHUDDHO_TEMPORAL_TESTS` ও `SHUDDHO_TEST_POSTGRES_URL` unset রাখুন। প্রথমটি SDK test server harness চালায়। Extension-এর জন্য `npm run build:extension` চালানোর পর manifest-এর script paths যাচাই করুন। [Browser ফল](12_FRONTEND_EXTENSION_SMOKE_TESTS.md) · [BUILD-004](15_RUNTIME_ISSUE_REGISTER.md#build-004--extension-bundle-paths-and-url)
