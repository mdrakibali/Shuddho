# Rukh 01B — Writing round trips

## Task contract

- **Objective and user-visible behavior:** a Writing draft can return to its intended private conversation and project with the exact immutable source version. A valid older artifact can open directly in a fresh tab, recover its producing conversation/project, and become a separate edited copy. Interrupted same-tab handoffs reuse accepted upload, conversation, and message identities.
- **Dependency and source evidence:** the existing project resource API, project revision checks, conversation request keys, task/Agent provenance, workspace manifest, and authenticated artifact content API are present on main. Root refreshed main to `6eed8b6206e48e69e6acb2df120baa18dea9e9c2`. This slice has no dependency on changing runtime retry or reviewed-brief semantics.
- **Base branch/SHA:** `main`, `6eed8b6206e48e69e6acb2df120baa18dea9e9c2`.
- **Work branch:** `fix/rukh-01b-writing-roundtrip-20261206`. Local implementation commit is supplied in the handoff; publication and any stacked PR head are recorded by the coordinating review. No remote branch or PR was created by this slice.
- **Existing interfaces reused:** `ProjectRepository.link` and its `expected_revision`; `createConversation` and `appendConversationMessage` request keys; existing Document/DocumentVersion, Artifact, Task, AgentRun, ConversationMessage and ProjectResource records; existing PostgreSQL Account lock and private object storage; the receiving `ConversationWorkspace` ownership/project-link guard.

## Reproduction and scope

The original Writing send path uploaded a draft, created a conversation, appended a message, and navigated with a project query parameter without linking that conversation to the project. The receiving workspace correctly rejected that destination. The original artifact query searched only the twelve displayed recent artifacts. Save verification could accept a filename-only document listing, and save followed by handoff uploaded another copy.

The first real FastAPI regression run recorded **12 failures and 6 passes**. The first focused editor run recorded **12 failures and 7 passes**, including eight actual App interactions and four persistence cases. These were behavioral assertions; the browser launch failure is not counted as a product RED result.

Additional test-first review findings were reproduced and repaired:

| Reproduction | Observed failure | Repair |
| --- | --- | --- |
| Completed content PUT with different bytes | HTTP 200 instead of 409 | Validate the replay body before returning the existing version; identical replay avoids another object write. |
| Concurrent identical/different keyed HTTP requests on SQLite | One accepted request and one HTTP 503 from the unique race | Roll back and re-read the deterministic document identity once; compare the complete immutable binding. PostgreSQL continues using its owner row lock. |
| Deleted or expired saved copy after tab reload | An implicit second upload replaced the original saved identity | Preserve the saved identity, revalidate it, and fail explicitly until the draft/source is reviewed. |
| Text edited during a delayed save or handoff | New text falsely marked Saved; stale handoff continued | Check the current document generation between stages and before status/navigation. |
| Direct account replacement A → B | A's text remained visible and was written under B's draft key | Bind restoration/persistence to the restored owner, reset the editor instance, and reject stale asynchronous results. |

## Implementation and compatibility

`apps/editor/src/handoff.ts` holds the shared save/handoff sequence. It validates owned origin records, keeps a reviewed project identity/name/description snapshot, links the document and conversation with optimistic revisions, and checks those authoritative links and the exact document version again before appending and before navigation. An unrelated stale revision gets one refetch/retry. A changed target, removed link, or ambiguous accepted-then-removed link produces an explicit conflict.

`App.tsx` preserves upload/create/message keys in owner-scoped session storage before side effects and checkpoints accepted stages. Duplicate sends and same-tab reloads reuse those identities. A saved copy carries document ID, version ID and SHA-256. Restoring or sending it performs a direct owned metadata read; a prior Saved label is not authority. New edits during an outstanding operation remain unsaved, and stale operations cannot navigate or overwrite the active draft's status. New-document and account changes reset the nested Writing editor's local text state.

Artifact opening uses an owned direct lookup, independent of recent-list size. Server metadata selects the original message from the producing Agent run's established `conversation:<message_id>` identity and verifies the live owned message/run and pinned project/conversation links. Direct tasks with no conversation provenance return a null origin. Deleted, foreign, expired, or inconsistent origins are rejected. Supplied URL conversation/project hints must agree with authoritative metadata; omitted hints are recovered from it. The canonical route remains `/writing?artifact_id=<id>`.

### Additive interfaces

| Interface | Contract |
| --- | --- |
| `GET /api/v1/artifacts/{id}` | Owned, unexpired task-output metadata, `task_id`, and `origin: {conversation_id, project_id}`. No object key or signed storage URL is exposed. |
| `GET /api/v1/documents/{id}` | Existing owned document/version metadata with deletion/lifetime checks, excluding the object key. |
| `POST /api/v1/documents`, optional `Idempotency-Key` | Same owner/key/filename/size/SHA-256 reuses one live immutable version and one storage charge. Changed or unavailable bindings conflict. Unkeyed calls remain independent. |
| `CoworkerClient.artifact/document/conversation` | Direct authenticated metadata reads with existing URL validation, fresh tokens, redirect refusal, and timeouts. |
| `CoworkerClient.upload(file, key?)` | Optional persisted upload key; exact file bytes are still hashed and sent. |
| `WorkspaceError.code` | Additive optional server error code for distinguishing a revision conflict from other failures. |

No database migration, new ledger, workflow, authority, provider registration, external action, or capability flag is introduced. The existing conversation/project gates still apply. Standalone writing remains available with Coworker disabled; unavailable backend conversation/project capability produces an explicit API error. The Bangla/local analysis, exact-span checks, DeepSeek diagnostics and Gemma adapter were not changed.

## Acceptance and verification

The actual React App cases cover project-only and existing-conversation starts, exact saved-version reuse, old artifact opening without recent tasks, incorrect origin hints, lost upload/create/link/message responses, repeated completed sends, removed links, optimistic revision recovery/conflict, unavailable artifact origin, deleted/expired restored copies, edits during a request, and direct owner replacement. Only the external auth/API boundaries are substituted. The FastAPI cases exercise real routes, migrated persistence, owner checks and dispatch provenance. SQLAlchemy scheduling hooks align the SQLite race without substituting repository behavior.

| Command/evidence | Result |
| --- | --- |
| `npm ci --prefer-offline --no-audit --no-fund` | Completed; 190 packages installed. |
| `uv sync --locked --extra coworker` | Completed; 73 packages installed. |
| `npm run test --workspace @rukh/editor` | 32 passed, 0 failed, 0 skipped; 21 actual App interaction cases. |
| `npm run test --workspace @shuddho/web-editor` | 265 passed, 0 failed, 0 skipped, including local/Bangla/exact-span coverage and two new client API cases. |
| `uv run --locked --extra coworker pytest -q -rs tests/test_writing_roundtrip.py tests/test_writing_assistant_v1.py tests/test_coworker_projects.py --junitxml=…` | 32 passed, 0 failed, 0 skipped in 62.13 seconds; 22 are the new Writing API cases. |
| PostgreSQL 18.7, `pytest -q -rs tests/test_writing_roundtrip_postgres.py --junitxml=…` | 2 passed, 0 skipped. Six identical concurrent initializations produce one document/version/audit/storage charge; conflicting concurrent bytes produce one accepted binding and one conflict. |
| `python -m scripts.mandatory_test_gate … --required-module tests.test_writing_roundtrip_postgres` | Passed; 2 collected, zero skips/failures/errors. |
| `npm run build --workspace @rukh/editor` and `npm run build --workspace @shuddho/web-editor` | Both final production builds passed. The standalone editor emits its existing nonfatal bundle-size warning. |
| Independent review of three race fixes | Separate concurrent signed HTTP gate and actual App probes passed; no unresolved finding in reviewed scope. |
| `git diff --check` | Passed. |

The workflow now explicitly collects both Writing backend modules with the mandatory JUnit gate and preserves their XML evidence. The existing `browser-qualification` job runs the new seven-case public `/writing` → `/coworker` suite alongside its current browser checks. These browser cases run the real React routes and receiving project guard with an HTTP fixture; they complement the real backend tests and the Package 01C API/runtime/native-output journey.

### Local browser blocker

`node --test apps/web-editor/test/writing-roundtrip-browser.test.mjs` could not start Chromium locally: the available `/usr/bin/chromium` is a wrapper whose underlying binary is absent, and the Playwright cache is empty. The normal supported `npx playwright install chromium --only-shell` request returned HTTP 403, “Site Unavailable.” No alternate download route was used. No browser passes, visual qualification, or exact-head hosted CI are claimed from that attempt. The existing hosted CI job already installs Chromium; it must execute the new suite on the published head.

### 6 December follow-up — visible handoff recovery errors

Fresh review of [PR #1038](https://github.com/rumman52/Shuddho/pull/1038), head `dadcf705d2fea3bda57a956afe4ab1a6dc107718` (tree `74c3c7b63cf722918e393ff41234238037615d65`), found a user-visible recovery defect. [Its actual Chromium job](https://github.com/rumman52/Shuddho/actions/runs/47557188380/job/145790051683) ran all seven Writing route cases: five passed and two failed waiting for visible lost-response/project-conflict alerts. Handoff errors were stored in `libraryError`, whose alerts were inside the closed Recent files panel and the hidden Documents dashboard. The original React assertions counted those hidden alerts.

The bounded correction gives handoff errors their own state and exposes an alert beside the active editor's Send control. A retry clears that operation's previous error; editing, opening another source/artifact, creating a new draft, or changing owner clears stale handoff feedback. The existing owner fence still rejects asynchronous results from the previous account. Save errors keep their existing visible path. No handoff identity, source validation, project revision check, message append, or navigation rule changes; the seven browser cases retain their original assertions.

| Fresh command/evidence | Result |
| --- | --- |
| `node --test apps/editor/test/editor-roundtrip.test.mjs`, visibility regressions before the correction | 7 failed, 19 passed, 0 skipped; every failure observed empty accessible alert text. |
| Same focused App suite after the correction | 26 passed, 0 failed, 0 skipped. |
| `npm run test --workspace @rukh/editor` | 37 passed, 0 failed, 0 skipped, including the 26 App cases. |
| `npm run build --workspace @rukh/editor` and `npm run build --workspace @shuddho/web-editor` | Both passed; the existing standalone-editor bundle-size warning remains nonfatal. |
| `git diff --check` | Passed. |

The focused cases now exclude alerts under hidden/ARIA-hidden ancestors and closed details panels. They require visible lost-response, changed-project, and interrupted-draft feedback; recovery still produces one upload, conversation, and message. Changed-project handoff still appends no message and performs no navigation. New cases also cover successful retry, edit/new-document/owner error resets, and visible save failure with immutable-version reuse on retry. The owner-reset case resumes that owner's existing draft, so it does not rely on the New document reset.

The local system Chromium wrapper and the supported isolated Playwright installation were tried again; the binary remains missing and the download returned HTTP 403. These startup failures are not product RED or browser qualification. The existing PR must receive this correction and pass the unchanged actual Chromium suite on its new exact head; the stacked 01C PR must inherit that parent correction before its own fresh qualification. This follow-up does not claim hosted GREEN, independent human approval, staging evidence, or activation.

## Boundaries, rollback, and remaining owner action

- Existing authentication, owner/version checks, private storage, upload bounds and timeouts are retained. Uploaded bytes and artifact content remain untrusted source data, never permission for external work.
- Handoff recovery storage is scoped to an authenticated owner and the current browser tab. Closing/clearing that storage ends that client recovery record; artifact provenance remains recoverable server-side in a fresh tab.
- A copy accepted just before the user edits can remain as a private historical document. The current text is not marked saved, and the interrupted handoff is not silently continued with the old text.
- Rollback is a source revert; there is no migration or new runtime ledger to reverse. Newly created documents, conversations, messages and resource links use the existing formats.
- Exact-head hosted checks, the combined Package 01 journey and the eligible operated staging repeat belong to the coordinating review/Package 02. This slice did not push, create a PR, merge, deploy, enable a capability, send a message, or call a paid provider.

## Completion levels

| Level | Status | Evidence |
| --- | --- | --- |
| Implemented | Yes | This bounded 01B source/test/CI/documentation change. |
| Repository-verified | Local focused checks complete; hosted exact-head/browser check pending | Commands above and final handoff identify the committed tree. |
| Staging-verified | No | No staging deployment or operated repeat. |
| Production-qualified | No | Outside this implementation slice. |
| Activated | No | No flag or deployment changes. |

**Next exact action:** review/publish the committed 01B tree, inspect the mandatory Writing and Chromium results on that exact head, then run the combined 01A/01B/01C journey before any separate staging qualification claim.
