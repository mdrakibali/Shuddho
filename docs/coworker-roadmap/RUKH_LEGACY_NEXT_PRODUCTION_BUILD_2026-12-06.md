# Rukh legacy Next production build

- Objective: make the existing legacy Next app's build produce a usable production server while preserving the current React 18 Writing/Coworker surfaces and the Next app's React 19 requirement.
- Base: five-package integration #1060, `418b123351d95c334f7d8b315016f16f0d860cfc`.
- Branch: `fix/rukh-legacy-next-build-20261206`.
- Reproduction: a clean `npm ci`, shared-package build and actual `next build` compile/typecheck, then fail React error 31 while prerendering `/500`. The workspace resolves React/DOM 19.2.6, while the hoisted Next package resolves React/DOM 18.3.1. The generated error page uses the workspace JSX runtime and Next's different server renderer. The existing `build` script only runs TypeScript and therefore hides this production failure.
- Interfaces: reuse npm workspaces, the existing Next build/start commands, and the current CI workspace checks. No new framework, provider, database, model or capability flags.
- Acceptance: a test using the actual Next error-page renderer accepts the app's English/Bangla React elements; clean install, real Next build and local production HTTP readbacks succeed; the unchanged Writing/Coworker frontend checks retain their React 18 behavior. CI must run the real build and a local startup/readback regression.
- Failure behavior: missing or incompatible runtime/build must fail the command. No ignored build errors, forced dependency installation or replacement error page.
- Boundaries: local build and loopback HTTP only. No hosted deploy, provider request, telemetry, private source, schema change, pilot admission or activation.
- Rollback: revert this bounded source change through review; no hosted state is changed.
- External prerequisites: current-head independent maintainer review and effective governance, then the separately approved staging and qualification evidence.

## Verification

### Source correction

The lock now places Next and its dependency closure inside the legacy web workspace, beside its existing React/DOM 19.2.6. Other applications, Tiptap and the test renderer keep React/DOM 18.3.1. No package version, registry URL or integrity value changes: all 211 unique artifact identities are retained, all 193 common lock entries remain equal, and the 45 removed/55 added locations are the Next closure plus ten duplicate optional artifacts. Eight are Next's automatically generated SWC compatibility entries; the remaining two are nested WASM dependencies. No lock integrity was edited manually and no peer check was forced or ignored.

The root override experiment did not change the installed layout and was removed. The successful lock regeneration used native npm's scoped nested install:

```sh
npm uninstall next --workspace @shuddho/web --package-lock-only --ignore-scripts --no-audit --no-fund
npm install next@15.5.29 --workspace @shuddho/web --install-strategy=nested --save-prefix='^' --package-lock-only --ignore-scripts --no-audit --no-fund
```

Normal **default `npm ci`** reproduces the committed layout; it needs no nested-install option. Preserve this workspace boundary when updating Next. The normal workspace test now exercises the actual Next error-page renderer with the app JSX runtime, so a later rehoist fails visibly.

The `build` command now runs `next build`. The local production test starts the real Next CLI on loopback, checks English/Bangla HTML, nonempty linked JS/CSS, the public 404, and the generated internal 500 page; it stops its own child. CI runs both the real workspace build and startup test. The Dockerfile uses the lock with all workspace manifests, builds shared types first, and disables Next telemetry. Independent review found the inherited root Docker ignore excluded `apps`; a Dockerfile-specific allowlist now supplies only this build's inputs and excludes local dependencies, builds, environment files and keys. CI must build and start the actual image, verify the same bilingual output/error artifact, and clean up its owned container/image even on failure.

### Observed local checks (Node 24.22.3 / npm 11.19.1)

| Check | Observed result |
| --- | --- |
| Original direct `next build` at #1060 | Exit 1: React error 31 during `/500` prerender, after successful compile/typecheck |
| New actual Next renderer regression, before correction | 1 failed, zero skipped |
| Clean default `npm ci` after the final lock correction | Exit 0; subsequent build does not repatch the lock |
| `npm run test --workspace @shuddho/web` | TypeScript passed; renderer 1 passed, zero failures/skips |
| `npm test` | Exit 0: proxy/API-script 26, Next renderer 1, web-editor 359, standalone Coworker 4, Writing 37 all passed with zero skips; API, shared and Bangla NLP commands also passed |
| `NEXT_TELEMETRY_DISABLED=1 npm run build` | Exit 0 for every workspace, including real Next production generation and all three Vite applications |
| `npm run test:production --workspace @shuddho/web` | 1 passed, zero failures/skips; actual server, linked JS/CSS, English/Bangla HTML, 404 and generated 500 output inspected |
| `npm ls react react-dom --all` | Exit 0; Next/app use 19.2.6, existing Writing/Coworker/test-renderer peers remain 18.3.1 |
| CI-scope/frontend-boundary pytest modules | 13 passed, zero failures/errors/skips |
| Workflow YAML, exact container-step Bash syntax, `git diff --check` | Passed |

The first startup test incorrectly expected the internal `/500` prerender to be a public App Router route and failed 404-versus-500. The test now reads the generated internal artifact and separately asserts the actual public 404; production behavior was not changed to satisfy that invalid expectation. Original failed outputs remain part of the execution record. Build-size warnings remain warnings. Docker is not installed on the local executor, so no local image pass is claimed; the new mandatory CI step must provide actual image evidence.

Original logs are under `verification/` in the execution workspace: `next-red-418b.log`, `next-renderer-red.log`, `next-override-*.log`, `next-nested-resolve.log`, `next-all-js-tests.log`, `next-final-{clean-install,renderer,root-build,production}.log`, and `next-ci-contracts.{log,xml}`. The published PR records the immutable source/tree, exact commands and terminal CI. Existing #1060 CI is ancestor evidence and does not qualify this new head.

### Package 01A recheck before this slice

Main remains `ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808` and still lacks the retry observer's `asyncio` import. Running the existing seven regression cases from #1060 against a disposable main worktree reproduced **7 failed / 47 deselected / zero skips** with the same observer `NameError` (16.98 seconds). The unchanged #1060 source passed **7 / 47 deselected / zero skips** (21.09 seconds). Both use the normal `AgentRuntime.execute_step` path, real repositories/native exports and simulated paid inference. They assert two attempts/one task identity/one retry/one final receipt, native English/Bangla contents, replay without another tool/export, and no false success for exhaustion, cancellation, deadline or terminal interference. Reuse #1033's already-integrated import correction; no duplicate runtime patch is part of this branch.

```sh
uv run --frozen --extra coworker pytest -q -rs tests/test_agent_v3_decision_recovery.py -k document_retry --junitxml=retry-green-418b.xml
uv run --frozen --extra coworker pytest -q -rs tests/test_pr_ci_scope.py tests/test_frontend_backend_only.py --junitxml=next-ci-contracts.xml
```

| Level | Status |
| --- | --- |
| Implemented | Bounded dependency placement, actual build/start checks and container recipe |
| Repository verified | Local checks passed; required exact published-head CI/image and independent maintainer review pending |
| Staging verified | No |
| Production qualified | No — SOURCE_ONLY / NO-GO |
| Activated | No |

Independent automated source review checked the complete lock delta, runtime identities, startup cleanup and CI collection. Its Docker context and failed-start cleanup findings were corrected before publication. This is not a submitted human maintainer approval. No new dependency security score, hosted freeze, restored private-data proof, provider measurement, protected holdout judgment or pilot decision is inferred from this build repair.

## Preserve current upstream source before CI

The first published [PR #1061](https://github.com/rumman52/Shuddho/pull/1061) head is `4b3edd810188872206dd8a34b163ab6c074be3a3`, tree `bf248fefa17a8f9fd32178d155c3323bbe956630`, byte-identical to locally tested `bd2fc7d000b97acaa1defe3037bbcb76a761018c`. Its base advanced during publication, so that initial head had a progress-log conflict and no Actions run; no CI pass is claimed for it.

Preserve both freshly reviewed existing inputs in this same bounded branch:

- #1060 `a3f231103770520c381f6e41d0be07fc542797dd`: the deterministic deadline-regression correction. Its production helper stays blob `bf796023a92b3d52e6947f07c3d72b902bd1a695`; the actual body stream still consumes time and bytes before the original 100 ms deadline. Existing real HTTP cancellation and Bangla response cases remain intact.
- #1058 `80e43f66c785fde44b1266b05ea6e5c792e57e64`: the existing reviewed empty-TXT download fix from #1054 `00e6b85b2fb7374dc2272720e51ad6d1c5ca59cf`, through #1056/#1057. Reuse that source and its five regressions. The exact zero-byte download now matches upload/read/execution behavior while owner authentication, returned-size checks and rejection of invalid or empty non-TXT metadata remain unchanged. Writing's integrated client methods are preserved.

Normal merges conflict only in the progress prefixes and appended integration-task sections. Keep both complete sides and all common history; no production or test conflict requires a replacement implementation. The Next repair's executable, test, lock and workflow blobs remain unchanged. #1058/#1060 readiness changed externally; preserve it and do not treat readiness as an independent approval.

Fresh checks on combined pre-documentation tree `2ee80aef0f59d1b036175d9e08b314e03c87421e`:

```sh
npm run test --workspace @shuddho/web-editor
npm run build --workspace @shuddho/web-editor
npm run build --workspace @rukh/editor
```

The actual esbuild/frontend runner passed **365 tests / zero failures, cancellations or skips**, in 6.709 seconds. Both TypeScript/Vite builds passed; the existing Writing chunk-size warning remains. Original logs are `verification/next-current-upstream-frontend.log`, `verification/next-current-upstream-editor-build.log` and `verification/next-current-upstream-writing-build.log` in the task workspace's parent scratch directory. Subsequent edits only record this evidence. An independent read-only review found no blocker in either inherited correction. The synchronized published head still needs its own mandatory CI and actual Docker image result; earlier local, original-branch and ancestor results retain their own identities. Exact publication/CI readbacks belong in this PR's evidence ledger without advancing source solely to add run results.

## Follow-up — standalone workspace prerequisites (6 December 2026)

- Parent: published #1061 at `f4f46cdcd8ad3b254b4e0dc33bc89b55f2b26744`, including the current integration, deterministic frontend deadline regression and exact empty-TXT download correction.
- Branch: `fix/rukh-legacy-standalone-build-20261206`; target the existing #1061 branch. Final published revision/tree and exact CI outcomes will be recorded in the child draft PR.
- Objective: `npm run build --workspace @shuddho/web` must work immediately after a clean installation without an undocumented prior shared-package build.
- Reuse: retain #1061's dependency lock, real renderer test, production test, Docker context and all CI checks unchanged. A parallel local implementation was not published after this existing source was discovered.

### Demonstrated failure and bounded fix

On exact #1061 source `4b3edd810188872206dd8a34b163ab6c074be3a3`, a disposable fixture's standalone workspace build exited **1** with `Cannot find module '@shuddho/shared'` at `components/Editor.tsx:3:33` after generated shared and Next output were removed. No shared output or BUILD_ID was created. Explicitly building shared first made the same source/lock build all four pages and pass the existing production test (**1 passed, 0 skipped**).

The follow-up adds `prebuild: npm run build --workspace @shuddho/shared` to the legacy workspace. Docker now invokes only `npm run build --workspace @shuddho/web`, exercising that same public build contract. The image context already excludes shared `dist`, so the existing mandatory image build verifies the prerequisite from a clean state. No new test harness, duplicate Docker job, dependency change, runtime feature, provider or release permission is introduced.

### Follow-up verification

A new isolated worktree began with neither `packages/shared/dist` nor `apps/web/.next`. On Node **24.22.3** / npm **11.19.1**:

| Command or check | Observed result |
| --- | --- |
| `npm ci --no-audit --no-fund` | Exit 0; 187 packages; committed lock unchanged |
| `NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 npm run build --workspace @shuddho/web` | Exit 0; automatic shared prebuild, compile/typecheck, 4/4 pages and production BUILD_ID |
| `npm run test:production --workspace @shuddho/web` | 1 passed, 0 failed/skipped; actual page, JS/CSS assets, public 404 and generated 500 artifact |
| `npm test` on refreshed parent | Exit 0; 433 named tests (26 root, 1 Next renderer, 365 primary frontend, 4 Coworker, 37 Writing), zero failures/cancellations/skips; gateway, Bangla NLP and shared assertions also pass |
| `npm run build --workspace @shuddho/web-editor --workspace @rukh/coworker --workspace @rukh/editor` | Exit 0 for all three TypeScript/Vite builds; existing chunk-size warnings remain |
| Existing lock, CI, renderer/production tests and Docker context | Byte-identical to #1061 |

An earlier aggregate `npm run build` passed for every workspace. After #1061 advanced with its reviewed client correction, the final parent was adopted and the complete root tests plus all three affected Vite builds were repeated. The legacy, API, extension and shared build inputs are unchanged from that successful aggregate run. The newer deadline and empty-file work remain the published parent's source, not duplicate fixes in this child.

The two-line production correction and retained source contracts received independent agent review without a blocking finding. That review is not submitted maintainer approval. The known generated Next declaration-file delta is excluded from the commit. Local Docker is unavailable; actual Node 22 Alpine build/start evidence must come from this child's existing CI job. This verifies build/start and HTTP output, not browser hydration, provider behavior or hosted qualification.

Original follow-up evidence: `/tmp/rukh-pr1061-fresh-standalone-build-red.log`, `/tmp/rukh-pr1061-fresh-standalone-build-result.json`, `/tmp/rukh-legacy-followup-install.log`, `/tmp/rukh-legacy-followup-standalone-build.log`, `/tmp/rukh-legacy-followup-production-test.log`, `/tmp/rukh-legacy-followup-all-js-{test,build}.log`, and `/tmp/rukh-legacy-followup-current-{js-test,frontend-build}.log`. The earlier published checks above retain their original source identity.

**Levels at publication:** implemented and locally verified; final-head GitHub CI/image verification pending; staging verification absent; production qualification **NO**; activation **NO**. The current-head maintainer review, effective governance and authentic operator evidence requirements remain. No hosted deployment, paid operation, provider inference, telemetry capture, holdout access or pilot admission occurs.
