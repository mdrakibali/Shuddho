# 05 — Local service startup

## Sequence ও results

Isolated checkout ও process env allowlist দিয়ে localhost services চালিয়েছি। প্রথম socket bind-এর আগে EPERM হয়েছিল, অনুমোদিত rerun-এ bind হয়েছে। Root dev:all ও explicit Profile A দুটিই চালানো হয়েছে। [Commands in setup guide](16_COMPLETE_LOCAL_SETUP_GUIDE.md) · [Scripts L18–33](../../../package.json#L18)

| Service | Executed startup / port | Result and caveat |
|---|---|---|
| Root dev:all | npm run dev:all → npm run dev → Uvicorn :8000 and Vite | PARTIAL as an automatic check. :8000 healthy in 3.04s; Vite reported 5173 in use, then ready on localhost:5174; first shell probe at 5173 timed out. No Node gateway, standalone Editor/Coworker or Temporal worker spawned by this alias. |
| Python writing | python -m uvicorn services.api.shuddho_api.app:app --host 127.0.0.1 --port 18080 | PASS in explicit split run: ready in 2.03s, /health and /health/deep 200. LLM off, no detector/corrector loaded; backend_rules_and_spell_only. Graceful startup/shutdown log confirmed. |
| Vite web-editor | node_modules/.bin/vite --host 127.0.0.1 --port 15173 --strictPort in apps/web-editor | PASS shell HTTP and real Chrome writing. VITE_API_BASE_URL=http://127.0.0.1:18080 direct, so actual explicit smoke used no Vite proxy. |
| Editor & Coworker standalone | Same Vite CLI in each workspace, --host 127.0.0.1 --port 5175/5174 --strictPort | PASS startup/HTTP title, ~0.27/0.28s monitored after shell run. Actual sign-in/backend workflow not established on these standalone startup checks. |
| Node gateway | Built createApp()+attachDocumentSync() in inline Node HTTP launcher bound to 127.0.0.1:4000; SHUDDHO_PYTHON_API_URL=http://127.0.0.1:8000 | PASS /health and real POST /api/check → Python, 2 local suggestions. This reproduces app wiring using explicit bind; stock node server.ts listen(env.PORT) lacks host. No dev:api/dev:gateway wildcard listener invoked. [Node entry L7–11](../../../apps/api/src/server.ts#L7) |
| Legacy Next | node node_modules/next/dist/bin/next start --hostname 127.0.0.1 -p 3000 in apps/web | PASS production-build HTTP title Shuddho Draft Lab, 1.68s. Legacy dev hot-reload and browser interaction not tested. |
| Coworker API | .venv-coworker Uvicorn on 127.0.0.1:46587 after disposable SQLite migration check | PASS anonymous health and protected 401; startup missing DB fails explicitly. [DB/auth](06_DATABASE_AUTH_VERIFICATION.md) |
| Temporal worker | python -m services.coworker.worker entry reviewed; no local cluster provisioned | BLOCKED for live worker start/tasks. [Temporal](10_TEMPORAL_WORKER_VERIFICATION.md) |

IPv4 probes-এ listed ports bindable ছিল। Vite-এর log থেকে alternate port নিশ্চিত; 5173-এর IPv6 listener বা process ownership অজানা। Existing listeners untouched। Audit processes বন্ধ করে Uvicorn log-এ Application shutdown complete ও Next exit 0 পেয়েছি। Vite/Coworker ও gateway-এর TERM/nonzero exit shutdown পর্যায়ে এসেছে। [Environment](01_ENVIRONMENT_BASELINE.md)
