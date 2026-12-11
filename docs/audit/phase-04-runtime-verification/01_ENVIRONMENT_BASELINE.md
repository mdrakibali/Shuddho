# 01 — Environment baseline

## Snapshot ও operating boundary

মূল checkout /home/rakib/Documents/personal-projects/Shuddho, main commit 1b3ea3b39dcf7559c8fe9d69fa82eca01923015e। Cached origin/main comparison 0/0। Phase 03-এর আগের modified package-lock.json অক্ষত (tracked diff SHA-256 d83e43a5b88d51b72d999625185da960c018f178d489065145c5c3d7816a4e92)। Phase 01–03 reports এবং staged status আলাদাভাবে record। Runtime-এ HEAD-এর committed lock দিয়ে disposable git archive, /tmp/rukh-phase04.feA22R/src ব্যবহৃত। Real .env, user logs, Git metadata বা ML checkpoint অন্তর্ভুক্ত করা হয়নি। [Phase 01 baseline](../phase-01-discovery/01_REPOSITORY_BASELINE.md) · [Phase 03 audit](../phase-03-code-quality/06_NPM_DEPENDENCY_AUDIT.md)

| Check | Actual evidence | Implication |
|---|---|---|
| OS / arch | Debian GNU/Linux 13 (trixie); Linux 6.12.116+deb13-amd64, x86_64 | Linux GNU native dependency relevant; Windows/macOS untested। |
| Node/npm | PATH-এ অনুপস্থিত; ~/.nvm/versions/node/v22.23.5/bin/node → v22.23.5; paired npm 10.9.9। v24.18.0 directory-ও আছে; ব্যবহার হয়নি। | Repo Node >=22। Audit PATH process-only। [package.json L5](../../../package.json#L5) |
| Python/pip | /usr/bin/python3 → 3.13.5; pip 25.1.1। python command default PATH-এ absent; audit venv supplies alias। | >=3.11,<3.15। CI 3.11 এবং tested 3.13 আলাদা। [pyproject L9](../../../pyproject.toml#L9) |
| uv | Initially absent from known PATH; pinned uv 0.7.22 wheel bootstrapped in disposable directory। | Tool globally installed হয়নি। [Dependency install](03_DEPENDENCY_INSTALLATION.md) |
| Docker / local cluster | docker, podman, postgres, pg_ctl, temporal not found on inspected PATH; /usr/lib/postgresql binaries not found। | Legacy container, Postgres server and real Temporal worker BLOCKED। SDK install separately PASS। |
| Browser | /usr/bin/google-chrome → 157.0.8103.50। Playwright from lock 1.62.1; Chromium managed cache absent at inspected path। | Existing Chrome with sandbox enabled used, temporary isolated contexts। |
| Disk / RAM | Repo mount ~42G free, /tmp tmpfs ~3.6G free at start; 15Gi RAM, 3.4Gi reported available; swap ~full। | Sequential builds limited resource pressure। No resource benchmark। |
| Pre-existing installs | Repository node_modules ~124M, user npm content cache ~902M. Standard repo .venv/venv absent; system metadata lacked FastAPI/Uvicorn/pytest etc। | User installs untouched; audit used committed lock + verified cache copies। |
| Ports and sandbox | ss netlink and socket creation EPERM in default audit sandbox. Approved IPv4 probe found 3000/4000/5173/5174/5175/5432/5433/7233/8000/8233 bindable at that moment. Vite default localhost later reported port 5173 busy and selected 5174; exact address/process ownership unverified। | No unrelated process stopped। Explicit strict IPv4 ports 15173/18080 used for browser run। [Startup](05_SERVICE_STARTUP_VERIFICATION.md) |

Checks run with controlled process PATH and environment, lock checks and Git metadata only. Sandbox limitations tracked as ENV-001; their approved reruns distinguished from app failures. [Runtime issues](15_RUNTIME_ISSUE_REGISTER.md)

Context recovery-তে root AGENTS.md, প্রযোজ্য shuddho-engineering skill ও Coworker roadmap, agent metadata, deployment/test configuration এবং Phase 01–03-এর audit index, progress ও reports মিলিয়েছি। নতুন nested AGENTS.md বা active Git hook পাওয়া যায়নি। Network approval শুধু নির্দিষ্ট locked artifact download ও নিরাপদ localhost/native execution-এর জন্য ব্যবহার হয়েছে।

Shutdown শেষে /proc inspection-এ audit directory-সংশ্লিষ্ট live process শূন্য ছিল। Disposable archive, cache, logs এবং synthetic data সরানোর আগে committed package-lock.json ও uv.lock hashes পুনরায় মিলিয়েছি। ওই copy-তে Next-এর generated next-env.d.ts ছাড়া tracked source blobs অপরিবর্তিত ছিল। Original checkout-এ audited source/config পরিবর্তিত হয়নি। [Dependency hashes](03_DEPENDENCY_INSTALLATION.md) · [Progress](../AUDIT_PROGRESS.md#phase-04-checkpoint)
