# Package 05 — Day 10 input-blocked source assessment

**6 December 2026 (Asia/Dhaka): `SOURCE_ONLY / NO-GO`; `pilot_activated=false`.**

The canonical Day 10 CLI was actually invoked on main
`ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808`, tree
`c556d4a6fa34a5f44260f1cd6921750d81286975`. The runbook's required operator
rollout file, `/secure/release/cohort-rollout.json`, was absent. The CLI exited
**1** and published the following unchanged result:

```json
{
  "blockers": [
    "Cannot read cohort-rollout.json: EvidenceError"
  ],
  "canonical_decision": "NO-GO",
  "decision": "SOURCE_ONLY",
  "pilot_activated": false
}
```

This is the canonical CLI's **input-blocked status**. Its input guard stopped
before the nested cohort gate could evaluate a release. No release ID, frozen
rollout digest, deployed identity, acceptance score, owner decision or approval
was supplied or invented. The source SHA identifies the code assessed; it is
not a runtime freeze. Founder and Owner C retain the actual release decision
and manual admission authority.

## Canonical records and command

- [Confirmed canonical output](evidence/day10-source-only-2026-12-06/canonical-input-blocked-confirmed.json).
- [Exact invocation, source, exit code and limitations](evidence/day10-source-only-2026-12-06/invocation.json).
- [Source checks, per-module counts and local fault observations](evidence/day10-source-only-2026-12-06/source-qualification.json).
- [First completed canonical output](evidence/day10-source-only-2026-12-06/canonical-input-blocked.json), preserved without replacement.

Both completed outputs have SHA-256
`6fbe8ae8f444aa01b888e35ac47d22af0d97f01474378a2d5439d2b9967c35c4`.
The CLI's private, atomic writer published each with mode `0600`; stdout matched
the saved bytes. No evidence file was substituted for the missing rollout.

The actual command used the already installed locked Coworker environment:

```bash
uv run --no-sync --locked --extra coworker python -m scripts.day10_release_decision \
  --rollout /secure/release/cohort-rollout.json \
  --source-revision ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808 \
  --output docs/coworker-roadmap/evidence/day10-source-only-2026-12-06/canonical-input-blocked-confirmed.json
```

The trusted output directory was created before this invocation. An earlier
attempt at `ae31abda84f08293773bb78d9dea4cfad8122def` had no output parent and
exited 2 with `decision_artifact_write_failed:FileNotFoundError`, writing no
artifact. The first completed invocation on the current main then exited 1
and saved the correct result, but its local wrapper expected a raw
`FileNotFoundError` label instead of the bounded reader's `EvidenceError`.
That output was retained, and the corrected wrapper verified a fresh output
path. These were caller setup/verification issues; the canonical tool was not
changed. The invocation record preserves both details.

The authority and acceptance requirements come from the
[canonical ten-day plan](https://docs.google.com/document/d/1JvuAYTmP-0pp7VhOGdV4YnMYLvv0vffuRBqJ0P8Pd8E/edit),
the [Day 10 controlled handoff](../DAY10_CONTROLLED_HANDOFF_2026-11-12.md),
the [Day 9 qualification contract](DAY9_PILOT_QUALIFICATION_2026-11-12.md),
and the [current roadmap](ROADMAP.md). The plan permits a source-only status
with concrete blockers. `STAGING_ONLY` requires all technical gates to pass
with only authorization outstanding; this assessment does not meet that condition.

## Local evidence completed

These groups are separate and may overlap. **Do not add their counts into a
single qualification score or treat fixture verdicts as human judgments.**

| Check | Source actually checked | Result and evidence level |
| --- | --- | --- |
| Canonical `ruke_pilot_eval preflight` | Current main `ac9d7b0d…` | Release-contract consistency and **353 tests passed**, zero skips, 3.38 s; clean full checkout verified by the canonical entry point |
| Day 8 and Day 10 validators | `ae31abda…` | **518 passed**, zero skips, 21.46 s: 152 observability and 366 Day 10 cases; both mandatory module gates passed |
| Transaction fault and process qualification | `fddc3c82…` | **94 passed**, zero failures/errors/skips, 93.70 s; all nine mandatory module gates passed; real local PostgreSQL 18.7 and Temporal with simulated external providers |
| CW02–04 evidence snapshot contracts | `fddc3c82…` | **110 passed**, zero skips; all three mandatory module gates passed |
| Four transaction domains | `ae31abda…` | **263 passed**, zero skips, 126.29 s; all 19 mandatory module gates passed; source contracts and simulated provider boundaries |
| Economics report publication, PR #1034 | `0262e8aa…` | **45 passed**, zero skips; mandatory gate passed |
| Inference attempt accounting, PR #1036 | `7b754564…` | **24 passed**, zero skips; mandatory gate passed; registry validation reported 40 development cases and `heldout_executed=false` |
| Independent agent review of PR #1043 | `79295488a1a2479b54ec424f88c3daf722a52d04` | **187 passed**, zero skips; three mandatory gates; 158 live-evidence-validator, 19 quality-evaluator and 10 planner-evaluator tests; no provider inference |
| Independent agent review of PR #1045 | `e3337cc52c253ba22b9f5e32ffa81a76ce59218c` | **33 passed**, zero skips, 14.94 s; both mandatory gates; local PostgreSQL budget and personal-goal tests, no provider inference |

The current main tree is exactly the tested `fddc3c82…` tree. Its merge from
`ae31abda…` changed only the CW02–04 gate, its tests, its task document and
`PROGRESS.md`. The four-domain and Day 8/10 source/test blobs are unchanged.
The earlier 353-case preflight on `ae31abda…` also passed; the table uses the
fresh current-main invocation. PR #1043 and #1045 remain separate proposed
source fixes, not code implicitly included in this main revision. Their agent
reviews do not supply independent maintainer approval or operated measurements.

### Four-domain coverage and remaining authority

| Domain | Individual modules and passing counts | Boundary established locally |
| --- | --- | --- |
| Negotiation | `test_negotiation_cases` 18; promotion activation 4; promotion release ledger 2 — **24** | Owner/revision/idempotency checks, immutable proposal/review and fail-closed promotion/release contracts. The actual action registry contains Google and Microsoft negotiation email; the selected provider execution fixtures are simulated. |
| No-payment reservations | `test_restaurant_reservations` **20** | Simulated OpenTable availability, exact review/approval, one worker booking, changed/card-required availability rejection, uncertainty after a lost reply and owner isolation. No real booking or payment occurred. |
| Shopping | Carts 20; checkout contract 10; adapter 22; adapter conformance 9; provider qualification 17; registration proposal 12; runtime registration review 6 — **96** | Exact cart/verification/terms bindings, stale or changed evidence rejection, owner isolation and provider/registration contracts. There is no registered production checkout operation in this source. |
| Travel | Quotes 11; booking bindings 7; contract 13; adapter 29; conformance 9; provider qualification 26; registration proposal 22; runtime registration review 6 — **123** | Exact quote, traveler/terms/verification bindings, stale or changed evidence rejection and provider/registration contracts. There is no registered production booking operation in this source. |

Full module names and JUnit digests are in `source-qualification.json`. A read
of `registered_transaction_operations()` returned exactly
`google:negotiation_commitment_email`,
`microsoft:negotiation_commitment_email`, and
`opentable:restaurant_reservation_create`. Registration is not activation.
Negotiation and restaurant operation still require their exact approvals and
qualified provider access. Shopping and travel need a selected, independently
qualified provider and reviewed registration before any execution authority
can be added. None of those inputs was created by this assessment.

### Local fault observations and preserved unsuccessful attempts

The 94-case report includes 5 transaction qualification, 47 matrix-validator,
2 execution-boundary, 3 reconciliation, 5 mutation-guard, 5 PostgreSQL,
19 process/Temporal, 6 model/storage Temporal and 2 planner-retry cases.
The 47 matrix-validator cases are **not 47 operated faults**.

Sixteen JUnit observation properties preserve the actual local provider
dispatch/applied-mutation counts. Before-claim and after-receipt recovery
completed once; uncertainty after a claim or provider application did not
resend. Provider 401/403/429 had one dispatch and zero applied mutations.
Accepted 500, malformed receipt and lost-response cases retained one applied
mutation with `outcome_unknown`. Terminating the PostgreSQL backend after
provider acceptance caused two activity attempts but only one provider
dispatch/application. The source and tree stayed unchanged throughout the
passing run, and the disposable server was stopped afterward.

| Preserved earlier full-run artifact | Actual result | Environmental or harness cause |
| --- | --- | --- |
| `master-p04-real-faults.xml` | 93 passed, 1 failed | The disposable cluster inherited Asia/Dhaka; equivalent timestamps serialized with UTC versus `+06:00`. A separate one-case diagnostic confirmed the same instant and identity. |
| `master-p04-real-faults-utc.xml` | 78 passed, 16 failed | The database was reused; fixed fixture identities correctly rejected changed timestamp-bound payloads with HTTP 409. |
| `master-p04-real-faults-final.xml` | 93 passed, 1 setup error | Shared disk exhaustion interrupted a SQLite fixture migration. |
| `master-p04-real-faults-clean.xml` | 93 passed, 1 failed | Moving the fixture directory through a symlink prevented a lexical-path race injection from firing. |

The final `master-p04-real-faults-qualified.xml` used explicit UTC, a fresh
disposable test database, sufficient disk and ordinary fixture paths. No
production code or test was changed to obtain the 94-case pass. These results
are labelled `integration_simulated_provider` or
`postgres_temporal_loopback_provider`; they do not supply the 16 signed hosted
fault receipts, the 20 Day 9 operated recoveries, or an availability SLI/window.

### Existing Package 04 branches preserved

Independent repository activity synchronized the remaining three PRs while
local verification was running. Every fresh pre-write lease was respected;
no duplicate remote synchronization tree or commit was created.

| Existing PR and refreshed head | Local corroboration |
| --- | --- |
| [#1032](https://github.com/rumman52/Shuddho/pull/1032), `5fa55be176c6b195b7cc570b0335cdc4a0ae7b3c` | 269 actual frontend tests, zero failures/skips, including a final local-commit rerun; TypeScript/Vite/manifest build passed. |
| [#1035](https://github.com/rumman52/Shuddho/pull/1035), `cb18217b4bcfd14001e4c791c60018ce387d97ba` | 397 collector/two-day/proactive-read tests, zero skips; three mandatory gates. |
| [#1037](https://github.com/rumman52/Shuddho/pull/1037), `2422e7016968fe5ad7cdec17d7ed2479a7dfa755` | Three actual goal-context/planner/draft regressions passed, 79 deselected, zero skips; mandatory gate. The earlier 158-case adjacent result was not counted as a new run. |

Each refreshed head has the original PR head and `ae31abda…` as parents. The
published-versus-local comparisons differ only in task/progress documents;
source, tests and build inputs match. For #1035/#1037 the checks ran on the
merged worktree before its documentation-only completion entry and merge
commit; no exact-commit rerun is claimed. The machine inventory records both
identities. Exact published-head CI and independent maintainer review remain
separate checks. PR #1030 was subsequently merged into main as `ac9d7b0d…`.

A final metadata refresh before publishing this assessment observed further
external updates: #1032 is now `c47556185c0ba7d42e8ebb9b8acf79bd9798ba0b`
and #1045 is now `c41a245798742500ace97cc9c71c1ec836397b95`. The verification
rows above retain their actual tested revisions; the new head metadata is not
a claim that those exact commits were tested here. These external changes were
preserved without overwriting either branch.

## First operator inputs and exact blocked work

| Required input | Why it is still a blocker for this assessment |
| --- | --- |
| Approved immutable rollout and exact candidate | No actual rollout was supplied. The generic template is an example, including a 25-user cap; it is explicitly not a ready Day 10 freeze. A reviewer must supply the real release ID, literal file digest, 5–10-user scope, all required boolean flags, provider/model and rollback terms. |
| Matching authenticated runtime and CI evidence | Supply the exact API/worker source and build identities, current schema, provider/model, full capability maps, separately disabled canonical-only setting, worker/queue readbacks and all required final-head checks. A source configuration or green local test is not a deployed readback. |
| Natural Day 7/8 briefings | An authorized synthetic owner/project/goal, 1–5 exact source documents, reviewed schedule/timezone/expiry and matching worker are prerequisites. Observe two consecutive natural local-date firings around an actual source edit, retain immutable pins, then verify pause and the next due opportunity plus the 3,600-second catch-up window. No new schedule was operated here. |
| Genuine Day 8 measurement | Supply 40 matched development cases per arm (10 per workflow/language cell), all 80 original baseline/candidate executions including failures, retries, directional tokens, complete resource prices/costs, deadlines and separate reviewed quality dimensions. Unknown usage stays unknown. The comparator cannot select savings from the unit fixtures. An access-controlled local report may be used where telemetry is unavailable; it does not create measurements. |
| Independent Day 9 custody and original review | Independent D must establish access-excluded 40-case custody and a denied developer-read check before execution. Preserve all 40 original outcomes and **80 original blind judgments** from two independent reviewers, with exact output binding, chronology and adjudication where required. Require at least 36/40 overall and 9/10 per cell, both reviewers at least 7/8 with no zero on accepted cases, and actual boolean security success for all 40. No protected payload or reviewer judgment was obtained here. |
| Competitor comparison, if available | Supply the actual product/version, equal sources and time budget, preserved outputs, independently controlled blinding material and all required original comparative judgments (160 for two reviewers, both positions and 40 cases). Otherwise record the real access gap without inventing a winner. |
| Hosted fault/recovery and final regression | The 16 transaction-fault bundle needs operated provider-side observations and its independently pinned reviewer attestation. The separate Day 9 contract needs 20/20 operated recovery scenarios. Preserve the original Day 9 report, then supply a distinct final golden run and fresh matching runtime readbacks with the required chronology. |
| Live model/quality and provider qualification | Supply authenticated live planner and curated-quality reports at the existing stricter thresholds, artifact-quality evidence where required, and individual provider access/contract/conformance evidence. Offline validators and local counters do not meet these requirements. |
| Founder and Owner C decisions | Both humans must independently authenticate the source evidence and provide their separate exact-scope approvals, explicit spend cap, expiry and rollback owner. Even a future READY CLI output does not activate flags or admit users; admission remains the authorized operator's manual action. |

Use the complete invocation in the Day 10 controlled-handoff runbook only after
these real inputs exist. The missing rollout prevents a release-specific
evaluation now; this assessment does not guess which unsupplied downstream
receipt would fail first. No live provider action, paid inference, telemetry,
protected holdout access, deployment, new natural schedule or pilot activation
was performed for this work.

## Task contract and completion

- **Objective:** Record the strongest truthful Day 10 status available from the current source and actual local evidence, with operator prerequisites explicit.
- **Base/source:** Main `ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808`; the source-only invocation is permanently bound to this inspected revision, even if main subsequently advances.
- **Branch:** `docs/p05-day10-input-blocked-20261206`; documentation-only assessment, distinct from the implementation fixes in existing Package 04/05 PRs.
- **Existing interfaces:** Unchanged `scripts.day10_release_decision`, `scripts.ruke_pilot_eval preflight`, mandatory JUnit gate, transaction registry and existing qualification modules.
- **Files:** This task/assessment, four JSON files under `evidence/day10-source-only-2026-12-06/`, and a factual `PROGRESS.md` prepend. No runtime, schema, tool, provider or release-threshold change.
- **Acceptance:** Preserve actual nonzero CLI output and exact source/command/digest; explicitly identify the absent input; preserve unsuccessful setup attempts; separate local tests, simulated providers, hosted evidence and human authority.
- **Expected outcome:** `SOURCE_ONLY / NO-GO`, no activation, no fabricated rollout or owner judgment. No new production defect was reproduced by this assessment.
- **Verification:** Canonical invocation and private output readback, current-main preflight, source/test equivalence checks, the independently reported test groups above, JSON validation and `git diff --check`. Fresh PR CI and independent review remain required.
- **Boundaries:** No credentials or protected review payloads in the committed records; no new approvals, egress, spending, scheduler or provider authority. Default-off capability and manual release controls are unchanged. Reverting this documentation affects no runtime state.
- **Out of scope:** Producing missing operated receipts or human judgments, changing the release contract, enabling providers, admitting a pilot, or claiming the full roadmap complete.

| Level | Status |
| --- | --- |
| Implemented | Canonical input-blocked output and factual source/local evidence inventory recorded |
| Repository-verified | The named local groups passed at their stated revisions; assessment PR CI/review remain separate |
| Staging-verified | Not established by this assessment; operator inputs missing |
| Production-qualified | No |
| Activated | No |

**Next exact action:** Review this bounded record and its published-head checks.
Founder/Owner C and the designated release operator must provide and authenticate
the real frozen input bundle before the full Day 10 command can evaluate a
release. Preserve this input-blocked record as historical evidence; write a new
output path for any later assessment.
