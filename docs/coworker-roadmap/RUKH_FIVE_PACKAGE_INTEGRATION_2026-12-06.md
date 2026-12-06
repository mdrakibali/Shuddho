# Rukh AI — combine and verify the five reviewed source packages

## Task contract

- **Objective:** Produce one reviewable source tree containing the selected work
  from all five packages. Verify the combined interfaces before an operator can
  select a real API/worker candidate. This is source integration, not a hosted
  freeze or permission to merge, deploy, spend, send, or activate a capability.
- **Starting main:** `ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808`.
- **Branch:** `integrate/rukh-five-package-source-20261206`.
- **Reproduced gap:** The selected branches had separate CI evidence but no
  combined tree. They modify shared `client.ts`, `client.test.ts`, `api.py`,
  `agent_repository.py`, frontend test collection, and the required CI workflow.
  The first standard merge reproduced conflicts in the upload interface, its
  tests, and the append-only progress history.
- **Smallest coherent resolution:** Preserve Writing's owned metadata methods
  and optional persisted upload key together with Fly's exact zero-byte TXT
  support. Retain both complete Writing regressions and all Fly client tests.
  Other executable changes merged normally. For each progress conflict, verify
  that both sides preserve the entire common history, then retain both prefixes
  and that history without rewriting previous evidence.
- **Acceptance:** Every selected source correction and mandatory CI gate remains
  present. The shared UI/API compiles; existing retry, Writing, conversation,
  private Fly, automation, economics and evidence regressions pass together.
  Required GitHub jobs and fresh controlled image evidence must name the final
  published head. Independent review must assess the resolved shared interfaces.
- **Preserved authority:** Ordinary chat stays tool-free. Explicit source/memory
  and owner/version/grant checks remain authoritative. GitHub imports stay
  read-only; exact review and private apply remain distinct. Existing budgets,
  outboxes, approval identities, uncertain-response reconciliation, old histories,
  local Writing fallback and explicit model rollback are unchanged.
- **Expected failures:** Stale or foreign resources, invalid/expired authority,
  zero tests, unsupported workers, cancellation, late results and inconsistent
  release evidence remain rejected. No package's historical image or CI receipt
  qualifies this new combined head.
- **Rollback:** Discard or revert this source integration to the recorded base;
  no hosted state or stored history is rewritten by this task.
- **External dependencies:** Independent maintainer review and effective GitHub
  governance; authentic Founder/C staging authority and protected infrastructure;
  matching API/persistent worker/schema/provider/model/queue/capability readbacks;
  operated, provider and protected human evidence. Those dependencies remain
  blocked and cannot be supplied by source tests.

## Selected immutable source inputs

| Package / existing work | Selected PR | Exact source head |
| --- | --- | --- |
| 01 retry, Writing and conversation stack | #1039 (includes #1033 and #1038) | `0b2e57e46f19b17ff999257ebfdfd6823b8cfc29` |
| 02 admitted task and exact uploaded source receipts | #1031 | `a551c78f9a100a56b984ee6dd4d3d829a442463a` |
| 03 reviewed Fly, lifecycle, functional cases and host policy | #1057 | `4438fa9539f20b4c0db42ea8c8a1fd97510113c3` |
| 04 bilingual automation output | #1032 | `c47556185c0ba7d42e8ebb9b8acf79bd9798ba0b` |
| 04 actual deadlines and completion notices | #1035 | `c40becbbc8101e39666400779884e2a2a3a6b959` |
| 04 goal-approved briefing sources | #1037 | `defef306a58fa6027fb3d702789287666b74a65e` |
| 04 cumulative planner budgets | #1045 | `7c13091f038afceae2980342d317ff114d5bf545` |
| 05 original economics-report evidence | #1034 | `9201fcf604111d2f115d222a0ef9ab3d8910b324` |
| 05 failed provider-attempt accounting | #1036 | `a3d0d5008d818a831b7b229b42dda1fe1c284818` |
| 05 live-evidence consistency and unchanged thresholds | #1043 | `50433bb44f8f2e3562eb21c8eab9f175c62e8e6d` |
| Current Runtime v3 freeze runbook | #1042 | `880b817223e477e5758a48220ac64554990cd97b` |
| Existing canonical input-blocked assessment | #1047 | `0ab2c1efe5170b338621fbaaf40218db524f21a2` |

The selected Fly head contains #1040, #1051, #1052, #1054, #1056, updated
#1050/#1041 and #1055. The alternative #1049 AppArmor prototype is not selected.
The existing #1047 assessment remains bound to its original assessed source and
missing rollout input; integrating that record creates no new release decision.

## Verification and evidence levels

The first combined executable/test tree is local
`961a82ba2ff7d41b9b5e3ee93566dc45b2bd8377`, tree
`5ebbe0d466c21e2253ceb41712937d6abe363c16`. Task/evidence documentation follows
that source commit. Results and exact published-head identities must be recorded
after observation, preserving any failed first attempts.

| Level | Disposition at task creation |
| --- | --- |
| Implemented | Selected source combined; independent interface review found no blocker |
| Repository verified | Combined focused checks and final published-head CI pending |
| Staging verified | No; approved matching hosted candidate is absent |
| Production qualified | No; canonical release prerequisites remain unresolved |
| Activated | No; no activation or provider operation is authorized or performed |

Use the existing frontend test/build scripts, affected Python modules and
mandatory-module gates. The existing required CI retains real PostgreSQL 17/18,
Temporal replay/recovery, worker drain/rollback, controlled sandbox image and
browser qualification. Local namespace substitution is not isolation evidence;
paid-live tests remain opt-in and must be reported separately if skipped.

## Independent preservation review

The independent read-only review of `961a82ba…` verified all 12 selected leaves
as ancestors and all 120 changed paths as exactly their selected union. The 113
paths touched by only one selected leaf match that leaf's blob byte-for-byte.
The seven shared paths were reviewed separately. Removing the two Writing test
additions reconstructs the complete #1057 client test file; the additions match
#1039 exactly. Writing and Fly API functions preserve their respective parent
ASTs. The goal-budget implementation is unchanged; its only additional Agent
repository change is the inherited lifecycle lock-order comment.

Every selected parent's named CI step remains, including all 184 referenced
pytest paths, 76 literal required-module gates and the goal-budget PostgreSQL
loop gate. The frontend runner collects 42 unique entries. All seven worker
image/host/cleanup/evidence steps are unchanged from #1057. All 11 progress merges
were independently reconstructed without loss. This review ran no product tests
and is not a submitted maintainer approval.

## Combined local checks

Full web-editor tests passed **359/359**, with zero failures, cancellations or
skips, in 6.868 seconds. The production TypeScript/Vite build passed; Vite took
2.63 seconds. Original logs are `/tmp/rukh-five-package-frontend.log` and
`/tmp/rukh-five-package-build.log`.

```bash
npm run test --workspace=@shuddho/web-editor
npm run build --workspace=@shuddho/web-editor
```

The focused backend invocation uses the existing installed Coworker environment
with `PYTHONPATH=.`. Import readbacks confirmed that Agent runtime, API and sandbox
modules resolve to this integration worktree. Its exact selected scope is:

```bash
PYTHONPATH=. /workspace/scratch/c4f9dfa351bb/Shuddho/.venv/bin/python -m pytest \
  tests/test_agent_v3_decision_recovery.py \
  tests/test_writing_roundtrip.py tests/test_conversation_reviewed_briefs.py \
  tests/test_rukh_reviewed_journey.py tests/test_staging_day2_execution.py \
  tests/test_automations.py tests/test_fly_repository_coding.py \
  tests/test_fly_repository_execution.py tests/test_fly_repository_worker.py \
  tests/test_fly_stdio_profile.py tests/test_fly_stdio_repository.py \
  tests/test_sandbox_admission_locking.py tests/test_task_economics_evidence.py \
  tests/test_runtime_v3_qualification_helpers.py \
  tests/test_live_evaluation_evidence.py tests/test_cohort_release_gate.py \
  -q -rs --tb=short --junitxml=/tmp/rukh-five-package-source.xml
```

The original output is `/tmp/rukh-five-package-source.log`. At this documentation
update that invocation is still running; no backend pass count or final-head CI
result is inferred from frontend success.

## Review follow-up: retain empty TXT source downloads

Continue the existing integration from published #1058 head
`60c0ceb4ab15d6a87b56bb7dad1f4d5ca48ba2f0`. The selected Fly stack now carries
the independently reviewed empty TXT download correction from #1054 through
#1056 and #1057. The canonical published #1057 input is
`7acc8c7889d7a63c5c237343fa282214300c9ae6`, tree
`abdfb76baab7fce280d9095190173e88fe9b949c`, verified identical to the reviewed
local input `6861e704722f79d0b8ef826079d3640ad1b9e3e0`. Publication uses that
canonical parent. The original selected-input table and earlier results above
remain historical records. The other eleven selected inputs remain unchanged.

A normal merge completed without source or documentation conflicts. Its only
inherited changes are the shared client download guard, five client regression
cases, the existing empty-source task record and its progress entry. Valid
zero-byte TXT files now reach the browser download flow; negative, fractional,
nonfinite, oversized and zero-byte non-TXT metadata remain rejected, as does a
returned body that disagrees with the recorded byte count. Nonempty PDF download,
owner-bound authorization and browser object-URL cleanup remain covered. The
existing Writing upload identity and owned-source methods remain intact.

Before this documentation-only completion, combined tree
`866815b833089038a8d19244c4961d0ec5aaae73` passed these fresh local commands:

```bash
npm run test --workspace @shuddho/web-editor
npm run build --workspace @shuddho/web-editor
npm run build --workspace @rukh/editor
```

The full frontend run passed **364 tests**, with zero failures, cancellations or
skips, in 6.226 seconds. Both TypeScript/Vite builds passed; the Writing build
retains its existing non-failing chunk-size warning. Original logs are
`/workspace/scratch/27f21944541d/review2-ui-fixed-frontend.log`,
`/workspace/scratch/27f21944541d/review2-ui-fixed-build.log` and
`/workspace/scratch/27f21944541d/review2-writing-fixed-build.log`. All executable,
test and dependency blobs remain unchanged after this documentation update.

Backend, worker, host-policy and CI sources are unchanged by this follow-up;
their earlier results remain separate evidence and are not claimed as reruns.
Both complete progress histories are retained in order. The new exact published
head still requires its own mandatory CI and independent maintainer review.
Local source checks do not change `SOURCE_ONLY / NO-GO`, hosted qualification,
release authority or activation status.
