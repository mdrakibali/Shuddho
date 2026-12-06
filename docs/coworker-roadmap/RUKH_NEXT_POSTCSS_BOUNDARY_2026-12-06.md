# Rukh Next PostCSS boundary qualification — 6 December 2026

- Objective: prevent untrusted CSS source-map annotations from reading unrelated files while preserving Next's actual CSS plugins, minifier, bilingual output and production build/start.
- Base: #1063 `3942db56bd5a279ade0647cf76618a7a59bcaf9b`, tree `7bc333b7d860ba2573bb5bef4835e3ab9789d0e5`; CI is running and remains evidence for that source only.
- Work branch: `fix/rukh-next-postcss-boundaries-20261206`, a separate reviewable slice.
- Existing interfaces: app-local Next 15.5.29, its actual PostCSS resolution, default `lazyPostCSS` plugin pipeline and `CssMinimizerPlugin`; the existing renderer/build/start/container checks.
- Exact paths: root package manifest/lock, the web workspace test command, two Node regression files, the existing production-server test, this task and PROGRESS.
- Intended implementation: a version-scoped `next@15.5.29` override selecting PostCSS 8.5.34. No global PostCSS override, Next major upgrade, peer override or forced audit repair.
- Acceptance: Next's own resolved package rejects traversal, absolute/no-from, relative/no-from, symlink and non-map annotations before reading synthetic targets; legitimate adjacent, explicit and inline maps still work; map:false performs no annotated reads; bilingual mappings, inserted-sibling traversal and closing-style escaping remain sound. The real Next plugin/minifier pipeline must preserve the actual stylesheet and an explicit bilingual previous map, followed by the actual production build/start and clean image gate.
- Reproduction: independent synthetic probes on the compatible working lock observed Next's 8.4.31 at **7 passed / 7 failed** across 14 cases, while the root 8.5.34 control passed 14/14. The existing actual Next CSS pipeline passed 2/2. Port the same functional assertions into mandatory tests, force Next-rooted resolution, and repeat the red before applying the override. A green root control is not proof that Next uses it.
- Filesystem boundary: only newly created test-owned fixtures containing synthetic Bangla/English markers are read or written. Observe reads before importing PostCSS; the adjacent-map positive control proves the observer is connected. No real private file, provider, storage object, credential or hosted resource is touched.
- Runtime authority/schema/model/approvals/budgets/egress/flags/history: unchanged. Preserve app-local Next/React 19 and the React 18 consumers; keep telemetry disabled during Next builds/checks.
- Rollback: revert this isolated override/test change through review, recognizing that the old package retains the demonstrated boundary failures. No capability activation or hosted migration occurs.
- External prerequisites: none for source qualification. Exact-head CI, independent maintainer review and the existing operator/release gates remain separate.
- Out of scope: Vite/esbuild major migration, browser hydration qualification and hosted release acceptance.

## Target selection and primary evidence

The [maintainer source-map advisory](https://github.com/postcss/postcss/security/advisories/GHSA-fxqj-rqcc-2cmp) identifies 8.5.23 as a patch boundary. Further [official changes](https://github.com/postcss/postcss/blob/main/CHANGELOG.md) repair resolved-path symlink checks, plugin traversal and source maps around closing-style escaping. The scoped target is 8.5.34 rather than the earlier audit minimum. Source review found unchanged PostCSS8 entry points, exported paths, Next-used APIs and Node engine support; that review alone does not establish runtime compatibility.

Independent source-review receipt SHA-256: `c06f17d2e696e6454d9144f060c50b8f754fbb8652506ee3a6f3c9512d03796f`. Original synthetic probe ledger SHA-256: `5a4533b80ca3e9a841d470aa560bd3034897b80179e01957e52236efaa77fbe9`. Original probes record parent f4f46cdcd and working lock SHA-256 `6fb4c0c3e9a81b8f5d2ae180a3a71447737b05ec7ffdb46ad8311842d805fab4`; they are not mislabeled as final-commit CI.

## Required verification

```sh
node --test --test-concurrency=1 apps/web/test/postcss-boundaries.test.mjs apps/web/test/next-postcss-pipeline.test.mjs
npm ci --no-audit --no-fund
npm test
NEXT_TELEMETRY_DISABLED=1 npm run build --workspace @shuddho/web
npm run test:production --workspace @shuddho/web
npm ls react react-dom postcss --all
npm audit --package-lock-only --ignore-scripts --json
git diff --check
```

The root manifest/lock require full mandatory CI, including real browser and image checks. Inspect served CSS contents as well as HTTP status. Preserve failed baseline output, source identity and actual residual findings; no skipped scope or ancestor pass receives final-head credit.

## Completion evidence

### Reproduced failure and bounded correction

On the original Next-rooted PostCSS 8.4.31, the adopted repository command ran **16 cases: 9 passed, 7 failed, zero skips** (1.101 seconds, exit 1). The five untrusted annotated-file cases failed, as did async inserted-sibling ordering and closing-style escaping. The allowed-map controls and the two real Next pipeline cases passed. The original output is `verification/postcss-repository-red.log`, SHA-256 `710b4cdbc16ee9dfb60df53c9e91562dcd37950530ccd332cb9df6eed3529f5d`.

Adding the root override and ordinary package-lock install/update initially left Next on the old package. `npm ls` correctly reported the overridden edge as invalid. Independent Arborist readback confirmed the override had reached the workspace; its existing child had not been re-resolved. Explicitly reinstalling the same parent through native npm repaired that edge:

```sh
npm install next@15.5.29 --workspace @shuddho/web --install-strategy=nested --save-prefix='^' --package-lock-only --ignore-scripts --no-audit --no-fund
```

The final lock only removes the old app-local PostCSS entry and reclassifies the already-present root 8.5.34 from development-only to a production dependency. **246 common package entries remain byte-identical.** Next's build restored its eight existing SWC compatibility entries byte-for-byte; the unrelated generated declaration-file change is excluded. All other package versions, URLs, integrities and placements remain unchanged. Default `npm ci` now resolves Next 15.5.29 to PostCSS 8.5.34 and its existing React/DOM 19.2.6. The other applications retain React/DOM 18.3.1. No manual lock integrity edits or peer bypass were used.

Final lock SHA-256: `07be31687e3d0bc1ce4365428c79bf1dc023fafa085b11be5d88ed88dfd5a9f3`. The reviewed executable/test tree before these evidence-only documentation updates is `8d502ec5d2b0a5617b4494ecd0c30ad87576a49e`.

### Observed local verification

On Node 24.22.3 / npm 11.19.1:

| Command or check | Actual result |
| --- | --- |
| Default clean `npm ci` | Exit 0; final installed resolution and final lock confirmed |
| `npm test` | Exit 0; 17 Next, 367 web-editor, 4 Coworker, 37 Writing and 26 API/proxy cases; zero failures/cancellations/skips; gateway/shared/Bangla assertions also pass |
| Actual standalone Next production build | Exit 0; automatic shared prebuild, compile/typecheck and all four pages generated |
| Existing real production-server test | 1 passed, zero skips; English/Bangla HTML, linked assets, 404 and generated 500 artifact checked |
| Served production CSS | 9,348 bytes; editor selector, Bangla font stack and mobile rule retained; SHA-256 `9b91fb163ce8b21ec2c57b2c7376446ceba9acdf84b0a0ce789bdece347e8376` |
| Second default clean install with the final lock | Exit 0; mandatory Next tests repeat 17/17, zero skips (0.769 s); actual production-server check repeats 1/1, zero skips (1.184 s), same CSS digest |
| `npm ls react react-dom postcss --all` | Exit 0; actual Next-rooted override is valid and renderer identities are preserved |
| Registry audit | Exit 1 with two remaining package entries: Vite high and esbuild moderate; PostCSS/Next findings removed, separate Vite migration remains |
| Independent automated review / `git diff --check` | No blocking source issue / pass; automated review supplies no maintainer approval |

The additional 16 cases are part of the 17-case Next total and must not be counted twice. Full local root-test output SHA-256: `d14e162d883f29b8f5826447c9639c9bbd82d671c18ecc10ec96cf5610a88e67`. Original logs are `verification/postcss-{all-js-tests,production-build,production-server,final-lock-install,final-lock-regression,final-lock-production,runtime-tree}.log` in the execution workspace. Final publication/tree and terminal required CI are recorded in the draft PR; ancestor #1063 and local Node 24 passes are not substituted for that head's Node 22/browser/image checks. Local Docker and Chromium remain unavailable. No hosted data, provider or release capability was changed.

| Level | Status |
| --- | --- |
| Implemented | Scoped dependency correction and mandatory functional/production CSS regressions |
| Repository verified | Local checks pass; exact published-head mandatory CI and independent maintainer review pending |
| Staging verified | No |
| Production qualified | No — SOURCE_ONLY / NO-GO |
| Activated | No |
