# RUKH-03 — stop superseded Fly workspace preparation

- **Objective and user-visible behavior:** if the owner, project or local draft changes during a private workspace sync, stop preparing that obsolete snapshot before the next upload or project link. Keep the current editor contents and require an explicit retry.
- **Dependency tasks and current evidence:** extends the private Fly flow in [PR #1040](https://github.com/rumman52/Shuddho/pull/1040), including its immutable workspace, separate review/apply and bounded test contracts. Current main is `ae31abda84f08293773bb78d9dea4cfad8122def`.
- **Base branch/SHA:** `feat/fly-private-workspace-review`, `e6122b95b4747a38549925a6ff5edab7d62294ca`.
- **Work branch/PR:** `fix/rukh-fly-sync-scope-20261206`; the draft PR records the immutable published head and exact-head CI.
- **Existing interfaces to reuse:** `FlyWorkspace.syncCodeWorkspace`, its existing `currentScope`, owner-bound `CoworkerClient`, private document uploads, project resource links and exact workspace readback.
- **Exact files:** `apps/web-editor/src/coworker/FlyWorkspace.tsx`, its existing `test/fly-workspace.test.tsx` module, this contract and `PROGRESS.md`.
- **New interface/schema/compatibility:** none. Existing endpoint bodies, immutable digests, idempotency contracts and authentication remain unchanged.

## Reproduction and acceptance

The original sync checked its captured owner/project/draft only after the whole file-preparation loop. A draft edit queued while the catalog read awaited still allowed an obsolete source upload. An edit queued during the project read still allowed the source to be attached to the project. The final workspace write was already fenced, but preparation mutations occurred before that fence.

Four real React component regressions pause the catalog or project read, change either the draft or owner, and then release the read. Against the unchanged parent they produced **4 failures, 282 passes, zero skips**: one unwanted upload in each catalog case and one unwanted project link in each project case. This is a stale-operation defect; the existing `CoworkerGate` token getter independently rejects a different authenticated owner, so these component tests do not establish a cross-owner authentication vulnerability.

The correction rechecks the original scope after each asynchronous preparation/readback boundary, before proceeding with further work. The same guard also stops lost-response reconciliation after the editor scope has changed. It preserves the existing exact readback and never retries a workspace write to reconcile an uncertain response.

| Scenario | Required observation |
| --- | --- |
| Draft changes during catalog read | No source upload, project link or workspace sync; newer text stays in the editor |
| Owner changes during catalog read | No subsequent preparation upload, project link or workspace sync |
| Draft changes during project read | The already completed private upload is retained; no new project link or workspace sync; newer text stays in the editor |
| Owner changes during project read | No subsequent project link or workspace sync |
| Normal pinned import, sync, review, apply and test | Existing Fly component and shared client regressions continue passing |

## Verification

```bash
npm ci --ignore-scripts
npm run test --workspace @shuddho/web-editor
npm run build --workspace @shuddho/web-editor
git diff --check
```

Local GREEN: **286 passed, zero failures/cancellations/skips**; TypeScript/Vite build and diff check passed. The existing mandatory frontend job collects the changed component module. Exact published-head CI and independent maintainer approval remain required; local component tests use simulated HTTP responses and do not prove hosted API, browser or sandbox isolation.

## Boundaries

- No backend authorization, repository imports, provider scopes, execution budgets, approval decisions or capability flags change. GitHub imports remain read-only.
- An upload or link already accepted before the scope changes is not undone. The guard stops subsequent preparation and protects the current editor; it is not a distributed rollback mechanism.
- The parent PR's framework test counts remain explicitly unverified. This slice does not qualify a test profile, worker, generated code, reviewed skill or staging deployment.
- No paid model call, deployment, provisioning, external send, production activation or release approval is performed.
- **External prerequisites:** the release operator must supply the matching frozen API/worker/schema and approved controlled staging inputs. An independent maintainer must review the exact source head.
- **Rollback:** revert this bounded frontend change. No data/schema migration is required.

## Completion evidence

| Level | Status | Evidence |
| --- | --- | --- |
| Implemented | Yes | Scope checks at asynchronous boundaries; four reproduced regressions |
| Locally verified | Passed | 286 frontend cases, production build and whitespace check |
| Repository-verified | Pending exact-head CI/review | See the draft PR checks |
| Staging-verified | Not established | Matching operated candidate unavailable |
| Production-qualified | Not established | No release decision |
| Activated | No | No flags or deployments changed |

- **Review findings:** independent read-only source review found no blocking issue. The reviewer separately bundled the actual Fly workspace component module and ran all 13 cases, with zero failures or skips. This is agent source review, not a submitted human GitHub approval.
- **Next exact action:** inspect exact-head CI and independent review, preserving the parent Fly branch and separate backend deadline correction.
