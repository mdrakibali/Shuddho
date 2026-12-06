# Rukh compatible editor and build dependency patches — 6 December 2026

- Objective: remove the remaining currently patchable editor/runtime and build dependency findings within existing compatible ranges, preserving Bangla/English writing, local fallbacks and the newly repaired Next production runtime.
- Base: published #1061 `f4f46cdcd8ad3b254b4e0dc33bc89b55f2b26744`, tree `1fa0448dac1bff5ddcd79e1a2ef71e6f779dcabb`. Its own CI `47630426530` is running; parent results are not this slice's CI.
- Work branch: `fix/rukh-editor-dependency-patches-20261206`; a separate bounded review change.
- Existing interfaces: Tiptap 2 and ProseMirror editor APIs; existing npm workspace lock/install; existing frontend runner and browser qualification; actual Next renderer/build/start/container checks.
- Exact intended paths: the two editor package manifests, root lock, `apps/web-editor/test/dependency-security.test.mjs`, its existing runner, this task, and PROGRESS.
- Schema, product API, credentials, model/provider selection, egress, grants, approvals, capability gates, worker/history behavior and hosted resources: unchanged.
- Acceptance: real attribute merging must reject inherited executable attributes from an own JSON `__proto__` key, retain bilingual text and normal class/style merging, keep the original input/global prototype intact, preserve app-local Next/React 19 and existing React 18 consumers, pass clean default install, existing frontend/browser/build checks and the real Next production checks. Audit results must come from the resulting lock, with residual findings recorded honestly.
- Initial evidence: read-only `npm audit --package-lock-only --ignore-scripts --json` exits 1 with 13 entries (0 critical, 8 high, 4 moderate, 1 low). Base lock blob `bc78abf47e974a50be7a734a3f7f5ad3a02ae4e3`, SHA-256 `935400238ee9122e9e103375c802b631324f778e115778a6b85df50b16b68670`. Actual unsafe-attribute regression must fail on the installed baseline before changing dependencies.
- Compatible repair scope: Tiptap core 2.27.3; ProseMirror view 1.42.3 and its compatible model closure; markdown-it 14.3.3/linkify-it 5.0.2; Nano ID 3.3.18; source-map-js 1.2.2; Browserslist 4.28.7/baseline-browser-mapping 2.11.0; Babel core 7.29.6; the range-selected root PostCSS copy at a patched 8.x version. These are minimum verified patch versions; record npm's actual selected versions and complete bounded closure before publication. Raise both directly consumed core floors; do not add transitive packages as artificial root dependencies.
- Out of this slice: Next's exact PostCSS 8.4.31 pin and the Vite 5/esbuild 0.21 major migration. Each needs separate compatibility review; npm's major-upgrade suggestion is not evidence of compatibility. Do not use `audit fix --force` or override peer constraints.
- Rollback: revert this isolated source/lock change through review, recognizing that the previous versions retain the recorded findings. No runtime capability or deployment is activated.
- External prerequisite: none for repository patching. Exact-head CI and independent maintainer review remain required; hosted release qualification still depends on the existing operator/input gates.

## Source and advisory evidence

Primary maintainers describe the [Tiptap attribute issue](https://github.com/ueberdosis/tiptap/security/advisories/GHSA-cp6q-959q-f8rh), [ProseMirror paste issue](https://github.com/ProseMirror/prosemirror-view/security/advisories/GHSA-c8x8-7fp4-3x9w), [Markdown parsing issue](https://github.com/markdown-it/markdown-it/security/advisories/GHSA-gfr2-rv44-r23c), [link scan issue](https://github.com/markdown-it/linkify-it/security/advisories/GHSA-v245-v573-v5vm), [Browserslist cache issue](https://github.com/browserslist/browserslist/security/advisories/GHSA-c83g-rgw3-j3cx), [Babel source-map issue](https://github.com/babel/babel/security/advisories/GHSA-4x5r-pxfx-6jf8), and [PostCSS source-map issue](https://github.com/postcss/postcss/security/advisories/GHSA-fxqj-rqcc-2cmp). Tiptap's maintainer page names the 3.x patch; the registry audit names the 2.27.3 backport boundary, which must be verified by the real installed behavior rather than inferred from version naming.

The fresh original audit is `verification/qualification-refresh-20261206/npm-audit-remaining.json`, SHA-256 `41c017d7ac1a0adf7942ae18f50fa19d0b3afaca4cb178df0c5656478a9fa5dd`. Independent registry/parent-range metadata is `remaining-dependency-metadata.json` in that directory, SHA-256 `d8f57548a3363e7cd97e2a1851da5f156513892f7d9164b67d60504ed24f6c46`. These paths refer to the task workspace's parent scratch directory. They classify dependencies and compatible candidates; they do not establish exploitability in a deployed service or a successful patched build.

## Required verification

```sh
node --test apps/web-editor/test/dependency-security.test.mjs
npm ci
npm test
NEXT_TELEMETRY_DISABLED=1 npm run build
npm run test:production --workspace @shuddho/web
npm ls react react-dom --all
npm audit --package-lock-only --ignore-scripts --json
git diff --check
```

Required published-head CI includes application, frontend, browser, Coworker and disposable PostgreSQL 18 jobs because the root lock changes. Inspect original output and runtime/image receipts; no ancestor pass or skipped suite is substituted.

## Completion evidence

| Level | Status |
| --- | --- |
| Implemented | Compatible generated dependency patch and actual security regression complete |
| Repository verified | Local checks below pass; exact published-head CI and independent maintainer review pending |
| Staging verified | No |
| Production qualified | No — SOURCE_ONLY / NO-GO |
| Activated | No |

## Observed reproduction and patch

Before changing dependencies, `node --test apps/web-editor/test/dependency-security.test.mjs` reported **one failed / one passed / zero skipped**. The actual installed Tiptap helper returned the inherited inert event-handler canary from the JSON prototype key; the bilingual class/style control passed. With core 2.27.3 installed, the same two tests pass, retain the original input, and leave the global prototype unchanged. The maintainer's 3.x advisory therefore is not the only basis for crediting the 2.x backport: the actual previously failing behavior is verified.

Native npm commands generated both manifest floors and the lock; no integrity or dependency entry was edited manually:

```sh
npm install '@tiptap/core@^2.27.3' --workspace @shuddho/web-editor --workspace @rukh/editor --package-lock-only --ignore-scripts --no-audit --no-fund
npm update prosemirror-view prosemirror-model markdown-it linkify-it nanoid source-map-js browserslist baseline-browser-mapping @babel/core postcss --package-lock-only --ignore-scripts --no-audit --no-fund
npm ci --no-audit --no-fund
```

Npm chose the current compatible releases within the existing parent ranges:

| Family | Actual selected version |
| --- | --- |
| Tiptap core | 2.27.3; both direct editor floors raised to `^2.27.3` |
| ProseMirror view / model | 1.44.1 / 1.25.13 |
| markdown-it / linkify-it | 14.3.3 / 5.0.2 |
| Nano ID / source-map-js | 3.3.20 / 1.3.0 |
| Babel core and its compatible internal closure | 7.29.17 |
| Browserslist / baseline-browser-mapping | 4.29.6 / 2.11.42, with its generated compatibility-data/update closure |
| Root PostCSS | 8.5.34 |

The final lock retains **214 common entries unchanged**. Thirty-one package versions change inside the selected families and their dependency closures, alongside the two workspace core floors. Npm moves the unchanged Next-pinned PostCSS 8.4.31 from `apps/web/node_modules/next/node_modules/postcss` to `apps/web/node_modules/postcss`; Next still resolves that exact old version, and its remaining finding is not declared fixed. The production Next build restores its eight same-version SWC compatibility entries through Next's normal lockfile patcher. Next 15.5.29 remains app-local with React/DOM 19.2.6; the other consumers retain React/DOM 18.3.1. The renderer regression and `npm ls react react-dom --all` pass after the clean install.

Final lock blob: `db9125626c2865f19b2931967a775e29c0eeb6bd`; SHA-256: `6fb4c0c3e9a81b8f5d2ae180a3a71447737b05ec7ffdb46ad8311842d805fab4`. The manifest/lock are the implementation; installed directories are not committed.

## Actual local results and remaining gates

- The unchanged unsafe-attribute regression changes from **1 failed / 1 passed** to **2 passed**, zero skips.
- Clean default installation semantics with only audit/funding output disabled: exit 0.
- Full `npm test`: exit 0, including **367 web-editor, 4 Coworker, 37 Writing, 1 actual Next renderer, and 26 API/proxy cases**, with zero failures/cancellations/skips in those suites. The two focused security cases are included in the 367 and are not an additional total. Existing shared/Bangla/API commands also pass.
- `NEXT_TELEMETRY_DISABLED=1 npm run build`: exit 0, including the actual Next static production build and all three Vite applications. Existing non-failing chunk-size warnings remain.
- `npm run test:production --workspace @shuddho/web`: **1 passed / zero skipped**, actual server, English/Bangla HTML, served JS/CSS, public 404 and internal error-page artifact; 0.834 seconds for the runner.
- `npm ls react react-dom --all` and `git diff --check`: exit 0. Generated Next environment declarations are restored and excluded.
- Fresh audit: exit **1**, with **4 remaining entries: 0 critical, 2 high, 2 moderate, 0 low**. Only `vite`, `esbuild`, `next` and `postcss` remain. This is a reduced finding set, not a clean audit. Result SHA-256: `43ed3ff4757fdb70d6cd3165837d280d0d7e26a27ee9dee95ba723f682a57c2c`.
- Local browser execution is unavailable: the official Playwright Chromium archive returned HTTP 403; the installed `/usr/bin/chromium` wrapper points at a missing binary. Do not credit a local browser pass. The existing GitHub browser job is available and mandatory on the published head. Local Docker also remains unavailable; actual image qualification belongs to CI.

Original logs in the task workspace's parent `verification/` directory are `editor-security-red.log`, `editor-security-green.log`, `editor-security-core-lock.log`, `editor-security-transitive-lock.log`, `editor-security-clean-install.log`, `editor-security-all-js-tests.log`, `editor-security-all-builds.log`, `editor-security-next-renderer.log`, `editor-security-next-production.log`, `editor-security-react-tree.log`, `editor-security-audit.json` and `playwright-chromium-install.log`. The local web-editor build manifest explicitly says `source_revision=unknown`; it is not a frozen release identity.

Next dependency-ready work is separately qualifying the version-scoped Next/PostCSS override and the Vite 6 migration. Do not infer a hosted freeze, human judgment, metered provider outcome, production qualification or activation from this source patch. Exact published source/tree, PR and CI outcomes belong in the corresponding PR/evidence ledger after publication.

Independent automated source review found no blocking issue. It checked the seven intended paths, the complete generated lock delta and parent ranges, actual Next/editor resolutions, original red/green output, mandatory test collection, build/start results and audit/hash accuracy. This is not a submitted human maintainer approval. The reviewer performed no source mutation or extra test run; the original observed logs retain their provenance.

## Adopt the existing standalone-build prerequisite before publication

A final GitHub refresh found [PR #1062](https://github.com/rumman52/Shuddho/pull/1062), `7deef6fc533338f637d458a07a24b2727f9c88b7`, on top of the same #1061 parent. Its existing two-line production correction makes the web workspace own its shared-package prebuild and removes Docker's redundant explicit shared command. Reuse that reviewed source as this PR's publication base; do not duplicate its implementation. A normal merge conflicted only in PROGRESS, where both complete prefixes and the common history are preserved. The inherited production files and Next task match #1062 exactly; relative to that base, this dependency patch still changes only the seven intended paths.

On combined pre-record tree `9ad753b15e696f36a3ee502537e912b3ed7d65fb`, a second clean `npm ci --no-audit --no-fund` succeeded and retained the exact final lock hash above. Both task-owned generated directories (`packages/shared/dist` and `apps/web/.next`) were then removed. `NEXT_TELEMETRY_DISABLED=1 npm run build --workspace @shuddho/web` automatically compiled shared and generated all four Next pages. The actual attribute regression passed **2/2**, renderer **1/1**, and production server **1/1** (1.151 seconds), all with zero skips. The earlier full JavaScript/frontend results retain their original scope; inherited changes only affect the standalone build prerequisite, which this fresh run exercises directly.

Original additional logs are `editor-security-final-clean-install.log`, `editor-security-standalone-build.log`, `editor-security-final-regression.log`, `editor-security-final-renderer.log` and `editor-security-final-production.log` in the same verification directory. Generated Next declarations are restored again. Independent review found no blocker in the inherited lifecycle/Docker change or preservation of both histories. Final published-head CI, including the clean image entrypoint, remains required.
