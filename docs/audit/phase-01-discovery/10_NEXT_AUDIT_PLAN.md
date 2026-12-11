# 10 — Next audit plan

## Phase 02 — Architecture and data flow

Phase 02 শুরু হবে ব্যবহারকারীর অনুমোদনের পরে। Phase 01-এর local commit ও pre-existing lock diff-কে comparison baseline হিসেবে ব্যবহার করুন।

1. **Entrypoints ও ownership** — Vercel shell, Vite standalone builds, legacy Next/gateway, Chrome extension এবং FastAPI API/worker boundaries একই map-এ রাখুন। Entry → actual import → API → store matrix করুন। [Application inventory](05_APPLICATION_INVENTORY.md)
2. **Writing contract** — Canonical request normalization, option/env precedence, local vs AI path, sync/async limits, Unicode spans ও corrected preview, errors এবং UI status trace করুন। [Observations O-02/O-03](09_INITIAL_OBSERVATIONS.md)
3. **Durability ও data ownership** — Writing SQLite, process-local job cache, Coworker PostgreSQL/object manifests/Temporal এবং legacy gateway state-এর lifecycle map করুন। API, worker, migration and replay version constraints সংযোগ করুন। [System flows](08_HIGH_LEVEL_SYSTEM_OVERVIEW.md)
4. **Identity ও capability boundaries** — JWT owner, account/workspace/project scopes, feature/cohort admission, model context, approvals, browser and sandbox dispatch-এর cross-service trust boundaries নথিভুক্ত করুন। Phase 04-এ deep security evaluation-এর handoff রাখুন।
5. **Deployment evidence map** — Configured targets, repo CI status ও hosted identity evidence-এর জন্য পৃথক fields রাখুন। Any external verification বা non-production execution-এর অনুমোদন Phase 02 kickoff-এ scope অনুযায়ী নির্ধারিত হবে।
6. **Phase 02 exit criteria** — Current architecture diagram, read/write ownership matrix, আট flow-এর end-to-end data sequence, version/flag boundaries, uncertainty ledger এবং Phase 03 test-evidence prerequisites source references-সহ সম্পূর্ণ হবে।

Phase 03-এ feature behavior ও quality যাচাই, Phase 04-এ security/reliability, Phase 05-এ deployment/release evidence এবং Phase 06-এ product reference comparison রাখা হয়েছে। Infrastructure cost optimization, Cloudflare integration ও provider migration এই discovery-তে scope-এর বাইরে। বিস্তারিত প্রতিযোগী গবেষণা Phase 06 pending।
