# 03 — Dependency installation

## JavaScript

- **PASS (committed HEAD)**। Existing npm cacache API দিয়ে matching cache entries isolated cache-এ copy করেছি। User cache অপরিবর্তিত। 237 registry tarball URLs, 180 cached, 57 absent primarily platform-optional or unneeded for this install; omission breakdown inferred, not individually exercised। Ran npm ci --offline --cache <audit-cache>/npm --no-audit --no-fund --foreground-scripts --logs-max=0 with Node 22.23.5/npm 10.9.9 in disposable checkout। [npm manifests](../../../package.json#L5) · [Lock baseline](../phase-03-code-quality/06_NPM_DEPENDENCY_AUDIT.md)
- First sandbox attempt exit 1 at esbuild@0.25.12 postinstall, spawnSync native version check EPERM। Approved exact offline retry exit 0, npm reported added 190 packages in 9s and postinstall completed। Verified nested Next SWC GNU x64 15.5.29, Next 15.5.29, Rollup GNU x64 4.60.4, Playwright 1.62.1 and esbuild 0.25.12। এই Linux profile-এর retry-এ peer dependency বা native compile failure দেখা যায়নি। npm update ও npm audit fix চালানো হয়নি।
- Clean installation committed SHA-এর lock থেকে হয়েছে। User checkout-এর আগে থেকে modified lock এই test-এর বাইরে। Prior A15 eight optional SWC entries still missing in original working lock; impact of clean install from that specific file untested. Same committed audit lock hash before/after 01fb70841787f312c477eab5d2b92cbfe0b74498f0c8c2039f325df544ac79cb. [Baseline](01_ENVIRONMENT_BASELINE.md) · [Build results](04_BUILD_TYPECHECK_RESULTS.md)

## Python

| Step | Command / configuration | Result |
|---|---|---|
| uv bootstrap | python3 -m pip --isolated download --no-deps --only-binary=:all: --index-url https://pypi.org/simple uv==0.7.22 -d <audit-tools> and extract only uv binary from wheel | Sandbox registry attempt exit 1 with no matching distribution reachable. Approved download exit 0, 18.7MB wheel, executable reports uv 0.7.22. No global install. |
| Lock | uv lock --check --offline --python /usr/bin/python3 | PASS exit 0, resolved 105 records (2ms reported). |
| Frozen lightweight | uv sync --frozen --python /usr/bin/python3 --group dev --group ci-runtime-imports | Offline empty cache exit 1 (h11 wheel unavailable). Approved public-registry sync exit 0, 49 installed, prepare 14.56s and install 48ms reported. .venv Python 3.13.5. |
| Frozen Coworker | UV_PROJECT_ENVIRONMENT=<audit>/src/.venv-coworker uv sync --frozen --python /usr/bin/python3 --group dev --group ci-runtime-imports --extra coworker | PASS exit 0, 73 installed, 24 extra packages prepared (34.52s reported), 40ms install. Temporal SDK 1.32.0, psycopg and Office libraries installed. Server not provisioned. |
| ML isolation | No --extra ml, Python writing app detector/corrector flags disabled | PASS lightweight startup; Torch/SentencePiece/checkpoints not installed/downloaded by audit. No model inference from them. |

UV_CACHE_DIR and UV_PYTHON_DOWNLOADS=never limited audit to its cache and system Python. No environment file edited. Audit uv.lock hash 0e731b57bd7a51b5fa872df3a15a60b917fa17cc597a88f9a9dd89d7ff5716cc before and after. Registry access শুধু uv tool ও locked Python packages download-এ ব্যবহৃত হয়েছে। কোনো provider call হয়নি। [README development](../../../README.md#development) · [Pyproject L19–52](../../../pyproject.toml#L19) · [CI tool pin L48](../../../.github/workflows/ci.yml#L48)
