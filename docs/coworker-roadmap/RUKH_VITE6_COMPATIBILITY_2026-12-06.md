# Rukh Vite 6 application compatibility — 6 December 2026

- Objective: remove the remaining Vite/esbuild dependency findings while preserving all three real React applications, their development servers, production previews, workspace imports and bilingual local writing.
- Base: #1064 `c1094dd3356881da2b9684b8330ab3d191803cd4`, tree `149adb2c982c0c89859a2b5336eb002cac0d86a9`.
- Branch: `fix/rukh-vite6-app-compatibility-20261206`, one bounded child slice.
- Existing interfaces: the web-editor, Coworker and Writing Vite configurations; React 18 and plugin-react 4.7.0; shared/auth/client packages; `/backend` rewrite; rollout manifest; existing browser qualification job.
- Gap: the exact parent audit reports Vite 5.4.21 and esbuild 0.21.5 as the two remaining affected entries. Current tests/builds do not establish all three applications' real development and built-preview behavior across the Vite major boundary.
- Intended correction: raise all three Vite floors to 6.4.6 using native npm (the reviewed 6.4.4 minimum resolved to the newer compatible patch). Its esbuild range is ^0.25.0, its Node engine accepts the existing Node 22 CI, and the existing React plugin explicitly supports Vite 6. Preserve the app-local Next/PostCSS/React boundary. No forced audit fix or unrelated framework upgrade.
- Acceptance: meaningful development-server security regressions pass; clean install, existing root JavaScript tests and all workspace builds pass; actual Chromium renders all three apps in both development and production-preview modes, including direct routes/reloads, real assets, anonymous Bangla/English input, exact proxy rewrites and served rollout-manifest identity; all existing browser/image/backend gates remain mandatory.
- Safety: only test-owned synthetic fixtures and loopback servers; no real private file is read. Browser contexts are anonymous and external requests are blocked. Use owned process cleanup, bounded startup/execution/cleanup, nonzero cancellation and explicit six-case completion. Browser absence is a failure, never a skip.
- Exact paths: three app manifests, npm-generated lock, root test command and a focused Node security regression; two bounded browser-smoke files, existing CI workflow, this task and PROGRESS.
- Runtime/provider/schema/model/history/approval/budget/capability flags: unchanged. The local browser smoke does not authorize or qualify any hosted release.
- Rollback: revert this isolated dependency/test/CI slice through review, recognizing the original dependency findings. No hosted state changes.
- External prerequisites: none for source work. Local Chromium download is blocked and Docker is unavailable, so the existing authorized GitHub CI supplies mandatory real browser/image evidence. Independent maintainer review and governance/operator release gates remain.

## Primary evidence and compatibility review

The [Vite 5-to-6 migration guide](https://v6.vite.dev/guide/migration) and current package metadata were reviewed against the actual configurations. The applications use ordinary React SPA builds and their existing aliases/proxies; no SSR runtime API, Sass API, custom resolution condition or dynamic JSON migration is needed. The existing React plugin's peer range includes Vite 6. Native npm selected 6.4.6 and saved all three floors as ^6.4.6; its [official tagged changelog](https://github.com/vitejs/vite/blob/v6.4.6/packages/vite/CHANGELOG.md) records additional filesystem checking after query stripping in 6.4.5 and virtual-module ID escaping in 6.4.6. Engine/dependency contracts remain the same, so retain these newer fixes. The [esbuild CORS advisory](https://github.com/evanw/esbuild/security/advisories/GHSA-67mh-4wv8-2f99) patches 0.25.0. The [Vite filesystem boundary advisory](https://github.com/vitejs/vite/security/advisories/GHSA-rq7h-c2jc-7f22) includes the 6.4.4 patch. Windows-only editor-launch issues remain upstream advisory/audit evidence; Linux tests must not be represented as Windows execution.

## Required verification

```sh
node --test scripts/vite-dev-server-security.test.mjs
npm ci --no-audit --no-fund
npm test
NEXT_TELEMETRY_DISABLED=1 npm run build
npm run test:production --workspace @shuddho/web
npm ls vite esbuild react react-dom postcss --all
npm audit --package-lock-only --ignore-scripts --json
node scripts/vite-app-smoke.mjs --repo . --expected-revision "$GITHUB_SHA"
git diff --check
```

Record exact red/green counts, lock identities, actual audit residuals, browser receipts, required CI and unavailable local scopes before claiming verification.

## Reproduction and source correction

The final focused reproducer ran on Vite 5.4.21 / esbuild 0.21.5 with **two failures, zero passes/skips** (0.546 seconds). The actual esbuild server returned `Access-Control-Allow-Origin: *` for an unrelated origin. After Vite analyzed an in-project mirror import, its raw-file endpoint returned **200 and the outside synthetic marker**, despite a strict project-only allowlist. Both tests use newly created test-owned files, valid bilingual positive controls and owned loopback servers. They read no real private host file. The final helper normalizes platform separators without changing the reproduced Linux paths; no Windows execution is claimed.

Native resolution used:

```sh
npm install 'vite@^6.4.4' --workspace @shuddho/web-editor --workspace @rukh/coworker --workspace @rukh/editor --package-lock-only --ignore-scripts --no-audit --no-fund
```

Npm selected **Vite 6.4.6** and saved all three manifest floors as **^6.4.6**. Review of the newer official patch metadata/changelog preceded acceptance. Its actual esbuild is **0.25.12**, with fdir **6.5.0**, picomatch **4.0.7** and tinyglobby **0.2.17**. The final lock retains **240 common entries exactly**, changes only three workspace Vite requirements plus Vite/esbuild and their two existing platform-binary records, and adds the three required helpers plus 24 esbuild optional-platform records. No entries are removed. Next's build restored its eight existing SWC compatibility records byte-for-byte. App-local Next 15.5.29 / React 19.2.6 and the scoped PostCSS 8.5.34 correction remain; other consumers retain React 18.3.1.

The same security checks now pass: unrelated-origin access header **absent**, outside-file status **403**, marker **not exposed**, with the legitimate local bundle and project import still usable. Both cases are part of mandatory root `npm test`; no additional production configuration or application rewrite was required.

Final lock SHA-256: `01fb70841787f312c477eab5d2b92cbfe0b74498f0c8c2039f325df544ac79cb`. Reviewed executable/test/CI tree before these evidence-only documentation additions: `97b2c9e41855b60f67ad0ab12f470369c1f4de0d`.

## Browser gate and actual local results

The existing browser job now builds all three real applications with explicit anonymous public settings and its own exact checkout revision. The added smoke covers six app/mode combinations using the actual Vite configs, verifies that each app resolves the very Vite package under test, exercises direct routes/reloads and React-derived bilingual state, checks actual loaded assets and the original backend rewrite, and compares the served rollout-manifest bytes. Existing navigation, Writing roundtrip, browser-worker and source-provenance checks are unchanged. All other jobs, job conditions and permissions are unchanged.

The owned supervisor requires an all-six completion acknowledgment **after cleanup** and a zero child exit. Startup, fetch, cleanup and total execution are bounded. Its three controlled failure checks passed: early zero exit rejected, actual Playwright launcher interruption removes a harmless separately grouped non-browser fixture, and a hung owned process group is terminated with its listener independently confirmed closed. Those controls are not browser rendering evidence. The final repository entrypoint was also run with an intentionally absent executable: **exit 1, zero cases**, an actual missing-Chromium failure and `releaseIdentityVerified: false`. It does not silently skip unavailable Chromium.

| Local check, Node 24.22.3 / npm 11.19.1 | Observed result |
| --- | --- |
| Default clean install and actual runtime dependency tree | Pass; final-lock clean installation repeats successfully |
| Root `npm test` | **453 named cases passed**, zero failures/cancellations/skips: 28 root (26 API/proxy + 2 security), 17 Next, 367 web-editor, 4 Coworker, 37 Writing; gateway/shared/Bangla assertions also pass |
| Final focused regressions after clean final-lock install | Security **2/2** (0.364 s), Next **17/17** (0.769 s), zero skips |
| Complete `NEXT_TELEMETRY_DISABLED=1 npm run build` | All workspaces pass, including actual Next and all three Vite 6 apps; existing Writing chunk-size warning remains |
| Real Next production server | **1/1**, zero skips (1.129 s); same 9,348-byte bilingual/editor/mobile CSS digest `9b91fb163ce8b21ec2c57b2c7376446ceba9acdf84b0a0ce789bdece347e8376` |
| CI scope/frontend boundary pytest modules | **13 passed**, zero skips (0.14 s) |
| Workflow YAML with duplicate-key rejection, added Bash blocks, JavaScript syntax, diff check | Pass; the first isolated project Python lacked optional PyYAML, so the parser check used the installed executor parser; no project dependency was added |
| Independent automated source/workflow review | No blocking issue; this supplies no submitted maintainer approval |
| Registry audit on the final lock | Exit 0; **zero known vulnerable package entries** at this observation |
| Actual Chromium six-case run / Docker | Not available locally; mandatory new-head GitHub CI must supply these results |

The local manifest explicitly records `source_revision: unknown`; it is not a frozen hosted identity. The browser gate checks the exact CI checkout instead. A clean registry audit is a bounded package-database observation, not proof of all release security requirements.

Original execution-workspace logs: `verification/vite-{security-final-red,final-security,all-js-tests,all-builds,next-production,final-lock-install,final-next-regression,final-runtime-tree,ci-contracts,missing-browser-check}.log`. Red output SHA-256: `243041e0301e62da591c22a5e761f95c544f28629c92d6aa16758b01bd2d6c81`. Full JS output SHA-256: `eba5b427a990c6565a1925b20135753a1d96849d41484f0f4dd9c222d0178f15`. Final audit SHA-256: `03c709f79fbb8fc799bade7d403a7003914d61ba645796a38ea2493256c1e577`.

The complete original final audit payload is retained below; the reported counts refer to registry entries, not independent runtime or holdout cases:

```json
{
  "auditReportVersion": 2,
  "vulnerabilities": {},
  "metadata": {
    "vulnerabilities": {
      "info": 0,
      "low": 0,
      "moderate": 0,
      "high": 0,
      "critical": 0,
      "total": 0
    },
    "dependencies": {
      "prod": 124,
      "dev": 98,
      "optional": 80,
      "peer": 0,
      "peerOptional": 0,
      "total": 273
    }
  }
}
```

Exact published head/tree, new browser artifact and terminal mandatory CI belong in this PR's evidence ledger. Parent #1064 checks retain their own source identity. No source-only result is converted into staging qualification, protected human judgment, provider evidence or release authority.

| Level | Status |
| --- | --- |
| Implemented | Bounded native dependency update, security regressions and mandatory real-app browser qualification |
| Repository verified | Local source/build/regression checks pass; actual six-case Chromium run and exact-head mandatory CI pending |
| Staging verified | No |
| Production qualified | No — SOURCE_ONLY / NO-GO |
| Activated | No |
