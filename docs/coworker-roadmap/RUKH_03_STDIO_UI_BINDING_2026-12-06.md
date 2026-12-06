# Package 03: bind Fly test actions to the current reviewed snapshot

## Bounded contract

- **Objective:** prevent a captured test action from submitting after the owner
  client, project, editor snapshot, test profile or selected case file changes;
  preserve a retry identity after an uncertain admission response; and display
  the actual server-admitted profile for queued and scrubbed execution history.
- **Base:** `7ca93e36da7566f36aa98d0ac5946d7e0aef6ef9`, the empty-source
  compatibility slice on selected #1052
  `a1e13d3ef3becfc6313f1f68feb88c19c5e76e99`.
- **Work branch:** `fix/rukh-fly-stdio-ui-binding-20261206`.
- **Dependency:** the coordinated backend follow-up adds server-derived
  `test_profile` and `stdio_plan` to execution DTOs and preserves safe stdio
  identity through cancellation, expiry and source scrubbing. It must be
  integrated before this UI is qualified against a live API. This frontend
  commit does not implement an evaluator or modify backend authority.
- **Reused interfaces:** the existing project-bound Fly test admission,
  cancellation/history APIs, `python_stdio_v1`, exact reviewed JSON case-file
  picker, original stdio receipt v2 and private repair/review/apply flow.
- **Files:** `FlyCodePanel.tsx`, its actual React tests, additive DTO types in
  `client.ts`, this contract and `PROGRESS.md`.

## Reproduction and changed behavior

Read-only probes mounted the actual #1052 React component from blob
`26389c2c8abdb86aed763adace38d64b2398007e`. Five cases failed: captured
callbacks each issued a POST after changing the selected profile, local draft
or project; an uncertain case A → B → A sequence assigned a new key to the
original A admission; and a prepared stdio execution with `result={}` displayed
`python_unittest`. These probes exercised actual event handlers and API call
observations, not source-string assertions. They do not establish a cross-owner
authorization vulnerability: the existing owner-bound token getter remains in
place.

The permanent React suite reproduced these failures and the adjacent exact
receipt-binding failures before the production patch. The component now checks
the current owner client and project scope at invocation, including unmount,
and checks the live saved revision, workspace digest, editor digest, local edit
state, profile and case identity immediately before test admission. A late
response cannot install a result or success notice after that snapshot changes.
The operation lock and current capability/pending checks still prevent duplicate
in-flight submissions.

Uncertain admissions are retained in an in-memory map keyed by project,
workspace revision/digest, applied proposal, profile, case path, immutable case
version and case digest. Returning to an earlier binding reuses its original
key. Switching owner client or project clears this map. A confirmed matching
admission removes only its own key, so an intentional later run can receive a
new identity. A lost response, changed local snapshot or mismatching receipt
does not consume the unresolved key. This is same-mounted-workspace recovery;
it does not add cross-reload persistence.

Before confirmation, the returned execution must match the selected project,
revision, workspace digest, explicitly supplied proposal and test profile.
When the client omits a proposal, the server may recover its owned applied
proposal for that exact snapshot; the limited UI proposal list is not complete
authority for rejecting that inferred link.
The admission's documented top-level `session_id` must be present; execution
DTOs do not carry a separate session ID. A stdio admission additionally must match the selected case path,
immutable version, SHA-256, entrypoint, ordered case IDs and declared count.
Its plan digest must be a valid SHA-256. The backend remains responsible for
deriving that canonical plan digest from owned immutable bytes.

## Additive DTO and receipt compatibility

```ts
type FlyTestProfile = "python_unittest" | "python_stdio_v1";
type FlyStdioPlan = {
  case_manifest_path: string;
  case_manifest_sha256: string;
  plan_sha256: string;
  entrypoint: string;
  case_manifest_version_id: string;
  case_ids: string[];
  declared_cases: number;
};
// Additions to the existing execution DTO:
test_profile?: FlyTestProfile | null;
stdio_plan?: FlyStdioPlan | null;
```

An explicit null profile means unknown history and is displayed as
`Unavailable profile`. It is not guessed from the currently selected option.
Only an absent field on an old unverified unittest DTO retains legacy fallback.
Queued, running, cancelled and expired stdio rows use the server-admitted
profile even when the result body is empty.

`Passed` still requires the original server verification flag, trusted stdio
supervisor marker, exact executor contract, valid positive counts, zero skips,
matching snapshot/attempt, exact per-case observations and a zero exit result.
It now also requires the explicit admitted stdio profile and agreement between
the result and its safe case-plan metadata. Null or missing stdio metadata
cannot authorize a pass. Reserved per-case exit125 represents launcher
infrastructure failure and cannot receive the `Verified cases` label, including
in historical or malformed failed DTOs. Existing unittest reports remain
`Completed — unverified`; omitted/default request behavior remains unittest.

The selected raw UTF-8 stdio ABI, English/Bangla examples, case content review,
oracle exclusion, repair oracle protection and separate review/apply controls
are preserved. The earlier alternative JSON-equality prototype is not introduced.

## Acceptance and repository verification

| Scope | Observed result |
| --- | --- |
| Five original actual React probes on exact #1052 | 5 failed, 0 passed, 0 skipped |
| Permanent focused tests before the production change | 76 total: 50 passed, 26 failed, 0 skipped |
| Same focused scope after the production change | 76 passed, 0 failed, 0 skipped |
| Initial complete frontend suite, including four additional compatibility cases | 324 passed, 0 failed/cancelled/skipped, 6.47 seconds |
| Independent-review reproduction with actual API admission shape | 2 failed, 0 passed, 0 skipped |
| Complete frontend suite after the real-DTO repair | 326 passed, 0 failed/cancelled/skipped, 6.49 seconds |
| Independent-review inferred-proposal reproduction | 2 failed, 0 passed, 0 skipped |
| Reserved launcher-exit125 UI reproduction | 1 failed, 0 passed, 0 skipped |
| Final complete frontend suite after all review repairs | 329 passed, 0 failed/cancelled/skipped, 6.64 seconds |
| TypeScript and Vite production build | Passed |

These scopes overlap and are not summed. The four added compatibility cases
cover explicit-null history, absent stdio metadata, owner-scoped retry reset and
case-version/digest A → B → A identity. The permanent test module also covers
profile/case switches, local edits, editor digest, parent busy, project/client
changes, unmount, delayed admission, all selected receipt-binding fields,
verified-result disagreement and intentional new runs after confirmation.

Independent review found that the first implementation incorrectly compared an
invented execution-level `session_id` with the real admission-level ID. The
existing frontend type and fixture had supplied that absent field. Two real-shape
React cases first failed for unittest and stdio, then the type, fixtures and guard
were corrected without expanding the backend schema. Both normal profiles now
accept the actual DTO, and a missing top-level admission session still fails
closed while retaining the uncertain key. The final full test/build results above
are after this repair; earlier green counts do not establish API compatibility.

The same review then confirmed that `run_tests` may recover a matching owned
applied proposal when it is absent from the limited browser list. Two actual
React cases reproduced rejection of that valid response. The guard now requires
exact proposal equality only when the client supplied one; a separate regression
rejects missing/wrong explicitly requested proposals and preserves the retry key
until the exact confirmation arrives. A further actual rendered-history case
reproduced an infrastructure exit125 being labelled verified; it now remains
reported, untrusted counts. These changes preserve the backend's selected stdio
contract and do not weaken the exact workspace or case-plan checks.

The full checks use the existing repository commands:

```bash
npm run test --workspace @shuddho/web-editor
npm run build --workspace @shuddho/web-editor
git diff --check
```

Focused tests bundle the actual `FlyCodePanel.test.tsx` and `client.test.ts`
modules with the repository's esbuild dependency and execute them with Node's
test runner. Evidence logs are `/tmp/master-stdio-ui-red.log`,
`/tmp/master-stdio-ui-green.log`, `/tmp/master-stdio-ui-full-test.log` and
`/tmp/master-stdio-ui-build.log`. The review reproduction and final checks are
`/tmp/master-stdio-ui-dto-red.log`, `/tmp/master-stdio-ui-dto-full-test.log` and
`/tmp/master-stdio-ui-dto-build.log`. Remaining review reproductions are
`/tmp/master-stdio-ui-inferred-proposal-red.log` and
`/tmp/master-stdio-ui-launcher-red.log`; final commands produced
`/tmp/master-stdio-ui-final-full-test.log` and
`/tmp/master-stdio-ui-final-build.log`. The original independent probes and exact
source metadata are under `/tmp/master-pr1052-ui-review/`.

## Boundaries, rollback and remaining prerequisites

The patch changes browser guards and safe execution metadata consumption. It
adds no credentials, provider call, network permission, worker capability,
budget, timeout, schema, default feature flag or qualified profile declaration.
Cancellation and server authorization remain authoritative. No deployment,
host-policy mutation, live inference, paid action or activation occurred.

An uncertain POST may already have committed on the server. Suppressing a stale
UI response does not cancel that execution; the preserved key permits a matching
retry in the same owner/project scope. A new tab still relies on server history
and existing API authority. This follow-up does not claim durable browser retry
storage, real browser acceptance, isolated-image qualification or operated
staging evidence.

Integrate with the coordinated backend DTO/lifecycle correction, then run the
existing frontend and browser gates on the exact published combined head.
Independent review and those CI results remain separate evidence. Revert this
bounded frontend slice to roll back; no persisted data migration is involved.

## Completion evidence

| Level | Status | Evidence |
| --- | --- | --- |
| Implemented | Complete in this source slice | Live guards, per-binding retry identities, safe profile labels and receipt checks |
| Repository-verified | Local frontend suite and build passed | 329 tests, zero skips; TypeScript/Vite build; exact published-head CI pending |
| Staging-verified | No | Combined API/browser and operated evidence remain separate prerequisites |
| Production-qualified | No | No release qualification or operator approval inferred |
| Activated | No | Existing default gates and empty qualified-profile declaration preserved |
