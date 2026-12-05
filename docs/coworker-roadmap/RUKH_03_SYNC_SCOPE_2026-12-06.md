# RUKH-03 — stop superseded Fly workspace preparation and imports

- **Objective and user-visible behavior:** if the owner, project or local draft changes during a private workspace sync, stop preparing that obsolete snapshot before the next upload or project link. If a repository import outlives its originating owner/project/draft/repository, keep the current editor contents and require an explicit retry.
- **Dependency tasks and current evidence:** extends the private Fly flow in [PR #1040](https://github.com/rumman52/Shuddho/pull/1040), including its immutable workspace, separate review/apply and bounded test contracts. Current main readback is `ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808`.
- **Base branch/SHA:** `feat/fly-private-workspace-review`, refreshed first to `175d451bfaf16c5c98a718f439fcaecdfbee12d2`, then `a5b7c2f85df7284aabdb88ca1c695828b5429abd` after the parent's independent worker changes. The original sync correction was based on `e6122b95b4747a38549925a6ff5edab7d62294ca`.
- **Work branch/PR:** existing [#1041](https://github.com/rumman52/Shuddho/pull/1041), `fix/rukh-fly-sync-scope-20261206`; local import continuation `fix/rukh03-import-origin-20261206`. The draft PR records the immutable published head and exact-head CI.
- **Existing interfaces to reuse:** `FlyWorkspace.syncCodeWorkspace`, `importRepositoryFiles`, the real `FlyRepositoryPanel` controls, existing `currentScope`, owner-bound `CoworkerClient`, private document uploads, project resource links and exact workspace readback.
- **Exact files:** `apps/web-editor/src/coworker/FlyWorkspace.tsx`, its existing `test/fly-workspace.test.tsx` module, this contract and `PROGRESS.md`.
- **New interface/schema/compatibility:** none. Existing endpoint bodies, immutable digests, idempotency contracts and authentication remain unchanged.

## Reproduction and acceptance

The original sync checked its captured owner/project/draft only after the whole file-preparation loop. A draft edit queued while the catalog read awaited still allowed an obsolete source upload. An edit queued during the project read still allowed the source to be attached to the project. The final workspace write was already fenced, but preparation mutations occurred before that fence.

Four real React component regressions pause the catalog or project read, change either the draft or owner, and then release the read. Against the unchanged parent they produced **4 failures, 282 passes, zero skips**: one unwanted upload in each catalog case and one unwanted project link in each project case. This is a stale-operation defect; the existing `CoworkerGate` token getter independently rejects a different authenticated owner, so these component tests do not establish a cross-owner authentication vulnerability.

The correction rechecks the original scope after each asynchronous preparation/readback boundary, before proceeding with further work. The same guard also stops lost-response reconciliation after the editor scope has changed. It preserves the existing exact readback and never retries a workspace write to reconcile an uncertain response.

### Delayed repository imports

The child repository panel retains its import callback while downloading selected files. The callback previously captured `currentScope` only when the download completed, while retaining older files and repository values from its render. This allowed late source to replace newer edits or a newly selected project's draft. Repository changes were also absent from the final integrity fence.

Standard local merge `d457333157c42fbf49153582e37904688d718b73` has parents `0454bf9831e8c9dad4764ad42c656a19acd74f2a` and `175d451bfaf16c5c98a718f439fcaecdfbee12d2`. All original sync source/tests and both parents' progress sections were preserved. Test-first commit `505124a49568d83f6e0f5e0ce86040636fc4a1f7` then reproduced **4 failures / 291 passes / zero skips** through the actual child refresh/select/import controls: draft or project changes during download, and repository changes during download or SHA verification. An earlier harness run had two additional completion-wait failures after an owner remount; those were corrected to observe the real remount behavior and are not additional production defects. Both original logs are retained for review.

Implementation `6c8ffcad7af7a9e83ca84be5e8f80f1e3c5c7e2d` captures owner, project, the draft object and repository from the callback's originating render. It checks that identity at entry, after each awaited SHA verification, and before updating editor state. Newer files and their provenance survive; a discarded import reports a retryable panel error. Existing integrity checks, pinned source metadata, sync guards and read-only GitHub access remain intact. Owner changes use the existing workspace remount boundary; this does not establish a cross-owner authentication vulnerability.

| Scenario | Required observation |
| --- | --- |
| Draft changes during catalog read | No source upload, project link or workspace sync; newer text stays in the editor |
| Owner changes during catalog read | No subsequent preparation upload, project link or workspace sync |
| Draft changes during project read | The already completed private upload is retained; no new project link or workspace sync; newer text stays in the editor |
| Owner changes during project read | No subsequent project link or workspace sync |
| Draft/project changes while the child downloads files | No obsolete file insertion or restored old bytes; current and originating drafts remain intact |
| Repository changes during download or SHA verification | No file from the old binding is inserted, even when owner/project/draft are unchanged |
| Draft/project changes during SHA verification | Existing post-await protection remains effective |
| Authenticated owner remounts during download or SHA verification | New owner's stored draft remains intact; the old child's notice is absent from the replacement workspace |
| Current scope completes a real child import | Append the verified file with exact repository/path/branch/commit/blob/source hash; preserve existing bytes and perform no upload or sync |
| Normal pinned import, sync, review, apply and test | Existing Fly component and shared client regressions continue passing |

## Verification

```bash
npm ci --ignore-scripts
npm run test --workspace @shuddho/web-editor
npm run build --workspace @shuddho/web-editor
git diff --check
```

Original sync GREEN: **286 passed, zero failures/cancellations/skips**. Final import continuation GREEN: **295 passed, zero failures/cancellations/skips**, including the eight download/integrity scope cases and unchanged-scope positive control; TypeScript/Vite build and diff check passed. Dependencies were reused from the independently owned worktree; no reinstall was necessary. The existing mandatory frontend job collects the changed component module. Exact published-head CI and independent maintainer approval remain required; local component tests use simulated HTTP responses and do not prove hosted API, browser or sandbox isolation.

The final standard merge of parent `a5b7c2f85df7284aabdb88ca1c695828b5429abd` preserved the reviewed frontend source/tests exactly and passed the full **295-case** suite and production build again. Parent worker changes are retained without modification; this UI validation does not qualify their isolated runtime.

## Boundaries

- No backend authorization, import endpoint, provider scope, execution budget, approval decision or capability flag changes. GitHub imports remain read-only.
- An upload or link already accepted before the scope changes is not undone. The guard stops subsequent preparation and protects the current editor; it is not a distributed rollback mechanism.
- The parent PR's framework test counts remain explicitly unverified. This slice does not qualify a test profile, worker, generated code, reviewed skill or staging deployment.
- No paid model call, deployment, provisioning, external send, production activation or release approval is performed.
- **External prerequisites:** the release operator must supply the matching frozen API/worker/schema and approved controlled staging inputs. An independent maintainer must review the exact source head.
- **Rollback:** revert this bounded frontend change. No data/schema migration is required.

## Completion evidence

| Level | Status | Evidence |
| --- | --- | --- |
| Implemented | Yes | Existing sync guards plus origin-bound imports; four additional reproduced races |
| Locally verified | Passed | 304 frontend cases on the final combined-parent tree, production build and whitespace check |
| Repository-verified | Pending exact-head CI/review | See the draft PR checks |
| Staging-verified | Not established | Matching operated candidate unavailable |
| Production-qualified | Not established | No release decision |
| Activated | No | No flags or deployments changed |

- **Review findings:** the original sync change had independent read-only review with no blocking issue and a separate 13-case component run. A different agent reviewed import implementation `6c8ffcad7af7a9e83ca84be5e8f80f1e3c5c7e2d`, its nine real-child cases and the initial merge ancestry, with no blocking finding and no duplicated test run. The final parent refresh preserves those frontend blobs. These are agent source reviews, not submitted human GitHub approvals.
- **Next exact action:** publish the reviewed tested continuation to existing #1041 under an expected-head lease, then inspect exact-head CI and independent maintainer review. Preserve the parent worker-isolation diagnostics and separate backend deadline correction; neither is resolved by this UI patch.

## Final combined-parent synchronization — 6 December 2026

A fresh direct PR readback found #1041 head `489bb40afa4abbca05c9a88970d7276f4a8a0211` dirty against its advancing parent. The normal merge uses that published head as first parent and combined #1050 `323e1a28f6bb79bf40dd5106081155cec8c1e37f` as second parent. It retains both complete progress histories. The FlyWorkspace source and component test blobs are exactly `df481ff3d3f324c5bdba5e175510af56765540c6` and `1a500ceb283de15635dfd9f6a2c9efa63e244198`, unchanged from the reviewed UI head. All runner, lifecycle, stdio, image, policy, shared-client, workflow and schema files are inherited unchanged from the combined parent. The PR is retargeted onto `fix/rukh-fly-runner-context-20261206` so reviewers see the same four bounded task paths.

Executed on the merged tree, with the unchanged dependency lock and existing installed dependencies:

```bash
npm run test --workspace @shuddho/web-editor
npm run build --workspace @shuddho/web-editor
git diff --check 323e1a28f6bb79bf40dd5106081155cec8c1e37f
```

The frontend suite passed **304 tests**, zero failures, cancellations or skips, in 6.56 seconds; TypeScript and the Vite production build passed. Original command logs are `verification/pr1041-final-integration-tests.log` and `verification/pr1041-final-integration-build.log`; the sealed publication packet is `verification/pr1041-final-integration/`. These checks retain all thirteen existing import/sync cases and the parent's stdio UI coverage; no new test or behavior was added merely to resolve this merge. Independent automated integration review found no blocker: all 258 UI-parent and 265 combined-parent progress sections remain, the source/test blobs match, and the inherited files are unchanged. This is not human maintainer approval. Exact published-head CI remains required. Backend and actual-image evidence belongs to the unchanged #1050 parent and is not reclassified as a new run on this UI head. Hosted staging, qualification, approval and activation boundaries remain unchanged.
