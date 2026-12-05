# Package 05 — canonical live evaluation evidence consistency

- **Objective:** a release decision must reconcile its live planner and curated-quality summaries with the complete original result rows and recorded token/latency measurements. A scalar PASS cannot qualify missing, empty or contradictory evidence.
- **Base:** `ae31abda84f08293773bb78d9dea4cfad8122def`, refreshed from origin/main before worktree creation.
- **Branch:** `fix/rukh-live-evidence-consistency-20261206`; no remote writes from this task.
- **Existing interfaces:** `coworker_quality_eval.aggregate/evaluate_live`, `agent_eval.evaluate_live_v3/evaluate_live`, the two shared live-evidence validators, canonical cohort gate, scale review and release activation bundle.
- **Scope:** original-case denominator, result/summary consistency, per-language accounting, measured token/latency coverage, model identity, submitted budget/estimate accounting and actual producer modes. Preserve the canonical 1.0 planner/quality/fact-recall thresholds, measured zero values, caller-selected fixtures, and v3 percentiles over individual decisions.
- **Compatibility:** current quality mode is `live`; current planner modes are `live-runtime-v3` and `live-legacy-planner`. Historical full `live` planner rows remain verifiable without inventing missing modern aggregates. Scalar-only reports remain readable historical records and cannot qualify new operational input. Preserve the explicit no-rollout historical scale helper and signed historical ledger semantics.
- **Corpus:** current default quality fixture has 14 cases and planner fixture has 18. No new fixed count, fixture hash policy, Day 9 holdout rule, latency ceiling, pricing policy or source-selection authority is introduced.
- **Reproduction:** read-only audit reproduced canonical `GO_CONTROLLED_COHORT` for a quality receipt with zero cases, `evaluation_complete=false`, no results and unknown usage/latency; separately reproduced a passing scalar summary over an explicitly failed result. Tests-first RED is recorded below after execution.
- **Acceptance:** reject incomplete/duplicate/malformed rows, contradictory counts/facts/checks/language summaries, missing or inconsistent measurements, inconsistent v3 decision totals, model metadata contradicting the configured identity, and costs or limits contradicting original usage. Accept real current producer output with only external model calls replaced by synthetic fixtures. Preserve historical read tests and strict canonical thresholds.
- **Checks:** focused live-evidence, producer, cohort gate, scale review, activation bundle, ledger and Day 10 modules with no mandatory skips; release contract check; final exact-head CI and independent review before repository verification is credited.
- **Boundaries:** no provider calls, paid inference, telemetry, holdout access, hosted operations, runtime/schema/flag changes, new ledger or activation. This validates internal evidence claims, not operator authenticity, real custody, real measurements or model quality.
- **External prerequisites:** independently authenticated frozen API/worker/model/schema/rollout, approved pricing/budgets, real model receipts and human review remain required. Package 05 stays source-only / pilot NO-GO.

## Completion evidence

Tests-first focused RED on unchanged production source: **65 failed, 16 passed, zero skips**, exit 1. The three canonical-release regressions observed false `GO_CONTROLLED_COHORT`; current v3 and legacy producer parity cases failed on the obsolete mode guard. The remaining failures reproduced missing original-row/measurement checks, not dependency or collection errors. JUnit: `/tmp/p05-live-evidence-red.xml`.

Root and independent review also reproduced contradictory modern model and budget claims that were not covered by the initial row reconciliation. Follow-up tests-first RED against source `7d27c6e7f8cd04a08a1de86330fa46ae40693e96`: **74 failed, 89 passed, zero skips**, exit 1. Four actual canonical gate cases still returned `GO_CONTROLLED_COHORT` for a mismatched model inventory or a token limit below recorded usage. The follow-up also pins the producers' existing estimate rounding, effective limit and pre-call budget check; a later zero-token call cannot occur after the budget is already exhausted. JUnit: `/tmp/p05-model-budget-red.xml`.

Source implementation: `7d27c6e7f8cd04a08a1de86330fa46ae40693e96` and final accounting correction `d71d90a0ab68c69bd8172d48ebaf8f71286bdf67`. Source/test tree before documentation: `f3ae83a42afdd9c00e3485eef69aafbf5b108638`. The new regression module is part of the existing mandatory Day 10 CI source gate. No dependency or lockfile change.

| Local verification | Result | Evidence |
| --- | --- | --- |
| Focused validators and actual producer parity | 163 passed; zero skips | `/tmp/p05-model-budget-green.xml` |
| Direct validators, producers and release consumers | 720 passed; zero skips | `/tmp/p05-live-evidence-consumers-final.xml` |
| Prescribed Package 05 source modules | 1,009 passed; zero skips | `/tmp/p05-prescribed-source-final.xml` |
| Independent read-only review scope | 217 passed; zero skips; no unresolved blocking finding in this scope | `/tmp/p05-independent-evidence-review.xml` |
| Mandatory JUnit collection assertions | 8 direct modules plus 9 prescribed modules passed; zero skips/failures/errors | Both final source reports above |
| Development registry validation | 40 development cases; `heldout_executed=false` | `python -m scripts.ruke_pilot_eval validate-registry` |
| Release contract | Passed; empty failure list | `python -m scripts.release_contract_check` |
| Day 10 CLI and whitespace | Help exit 0; `git diff --check` passed | No operational decision run |

These test scopes overlap and are not summed. All commands used the existing shared virtual environment; actual provider/model calls were replaced only at test boundaries. The independent reviewer checked both producer implementations, historical plain-`live` schema, the historical scale helper and schema-v16 handoff. Review additionally reproduced canonical false GO before and NO-GO after for model/budget contradictions.

### PR #1043 review correction — original generation outcomes and checks

A later PR sweep on `79295488a1a2479b54ec424f88c3daf722a52d04` reproduced canonical `GO_CONTROLLED_COHORT` despite failed original generation metadata, a row-level model/schema error, or omitted checks. Tests-first RED produced **25 failed, 178 passed, zero skips**; all failures were false canonical GO decisions, including five mutations of actual producer reports. Evidence: `/tmp/ali-pr-review-1043-producer-outcome-red.xml`.

The quality validator now requires the original successful generation outcome, no reported generation/model/schema error, the original skill identity, and all nine checks emitted by successful `coworker_quality_eval.score` rows. Research additionally requires its producer's `citation_validation`; additional boolean checks remain supported. The shared synthetic success fixture now carries that actual producer shape. No fixture count, skill allowlist, quality threshold or provider policy changed.

Focused GREEN passed **203 tests**; the direct eight-module validator/producer/release-consumer scope passed **746 tests**, both with zero skips. All eight mandatory JUnit module assertions passed, and `git diff --check` passed. Evidence: `/tmp/ali-pr-review-1043-producer-outcome-green.xml` and `/tmp/ali-pr-review-1043-producer-outcome-consumers.xml`. These overlapping local scopes supersede the earlier counts for the affected modules. The real producer parity test still uses actual score/aggregate/generation metadata and replaces only the model boundary; unchanged reports reach canonical GO, while contradictory or incomplete variants reach NO-GO. Final published-head CI and independent review of this correction remain pending.

### PR #1043 quality-detail continuation contract

This bounded continuation starts from published head
`26354100e809c14dfebbe79bb101bf032565e4c4`, which already contains main
`ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808`. Local branch:
`fix/rukh05-quality-detail-20261206`. Preserve the preceding producer-check,
generation/error, model/budget and main-synchronization changes.

Every schema-valid scored quality row contains the producer's original
`missing_required_terms`, `found_forbidden_terms` and `empty_path_failures`
arrays. Each must be a present list of strings, preserving order and duplicates.
The missing-term count must equal `facts_total - facts_matched`. The emptiness
of the three arrays must respectively agree with `required_fact_preservation`,
`forbidden_claim_absence` and `empty_path_contracts`. Empty arrays, measured
zeros and zero required facts remain valid; no fixed corpus or fact count is
introduced.

A schema-valid, honestly failed quality row remains valid internal evidence
when its detail arrays, false checks, counts, outcome summaries and producer
generation metadata agree. The producer records `failed` and
`quality_evaluation_failed` for that row. Public live evidence validation and
the canonical release consumer continue to require a clean PASS. Provider
failures and schema errors keep their existing rejection behavior. The
explicit historical no-rollout scale reader, historical plain-`live` planner
and signed schema-v16 ledger semantics remain unchanged.

Acceptance first reproduces all three canonical false-GO cases, absent or
malformed arrays, and the failure-detail count discrepancy. Actual producer
parity supplies both successful and honestly failed controls with only the
model boundary replaced by synthetic data. The focused regression module
already belongs to the mandatory Day 10 source gate; no CI lane or dependency
change is needed. RED/GREEN results and exact commands are recorded below.
No protected corpus, real provider/model call, hosted
operation or activation is part of this continuation.

The tests-first continuation reproduced **29 failures / 204 passed / 0 errors /
0 skipped** against the unchanged published validator (pytest exit 1). These
include the three false-GO contradictions through both direct synthetic reports
and the actual producer, 21 missing/invalid array shapes, the honest failure
control, and its inconsistent missing-fact count. Local RED evidence is in
`/workspace/scratch/476122c6c31d/verification/pr1043-quality-detail-fix/red.xml`
and `red.log`; `red-command.json` records the exact command and environment.

Tests-first commit: `fbd3e9a29a483576b6b39b855c9ad5541c2144b0`. The production
continuation changes only `scripts/coworker_quality_evidence.py`: validate the
three original arrays and their paired checks/counts, and recognize the actual
producer metadata for an internally consistent quality failure. No array is
rewritten, deduplicated or reordered. The public clean-PASS gate and thresholds
are unchanged.

| Continuation verification | Actual result | Local evidence |
| --- | --- | --- |
| Focused validator and actual producer controls | 233 passed; 0 failures/errors/skips; pytest exit 0 | `green-focused.xml`, `green-focused.log` |
| Remaining affected consumers and mandatory Day 10 source modules | 783 passed; 0 failures/errors/skips; pytest exit 0 | `green-consumers.xml`, `green-consumers.log` |
| Distinct GREEN cases across the two reports | 1,016; no duplicate testcase identities | `verification-summary.json` |
| Required-module assertions | 10 passed, each exit 0; includes all four existing Day 10 modules | `mandatory-gates.json` |
| Release contract | Passed, empty failures, exit 0 | `release-contract-check.log` |
| Independent read-only review | No blocking finding; no duplicate test run | Producer contract, strict public boundary, details/counts, compatibility |

All continuation artifacts in the table are under the local directory
`/workspace/scratch/476122c6c31d/verification/pr1043-quality-detail-fix`.
Runtime: Python 3.12.16, pytest 8.4.2, existing locked Coworker environment.
The focused report contains 204 live-evidence and 29 quality-producer cases.
The consumer report contains 10 planner-producer, 60 canonical-gate, 17 scale,
13 activation-bundle, 77 ledger, 366 Day 10 decision, 138 freeze and 102 pilot
admission cases. These two GREEN reports do not overlap; the earlier historical
scopes above do overlap and must not be added to this total.

### Continuation commands and limits

The recorded commands use this local environment and working directory:

```bash
quality_root=/workspace/scratch/476122c6c31d/quality-evidence-fix
quality_py=/workspace/scratch/476122c6c31d/Shuddho/.venv/bin/python
quality_packet=/workspace/scratch/476122c6c31d/verification/pr1043-quality-detail-fix
cd "$quality_root"
export PYTHONPATH="$quality_root:$quality_root/tests"
export PYTHONDONTWRITEBYTECODE=1
```

The RED command ran against unchanged production source, subsequently captured
by tests-first commit `fbd3e9a29a483576b6b39b855c9ad5541c2144b0`; its expected
exit code was 1:

```bash
"$quality_py" -m pytest tests/test_live_evaluation_evidence.py tests/test_coworker_quality_eval.py -q -rs --tb=short -p no:cacheprovider --junitxml="$quality_packet/red.xml"
```

The following commands ran after the production correction, all with exit 0.
The two pytest invocations deliberately partition the affected modules. The
four existing mandatory Day 10 modules are checked in their respective report
without repeating already-green cases:

```bash
"$quality_py" -m pytest tests/test_live_evaluation_evidence.py tests/test_coworker_quality_eval.py -q -rs --tb=short -p no:cacheprovider --junitxml="$quality_packet/green-focused.xml"
"$quality_py" -m pytest tests/test_agent_eval.py tests/test_cohort_release_gate.py tests/test_cohort_scale_review.py tests/test_release_activation_bundle.py tests/test_cohort_release_ledger.py tests/test_day10_release_decision.py tests/test_staging_release_freeze.py tests/test_pilot_admission_verify.py -q -rs --tb=short -p no:cacheprovider --junitxml="$quality_packet/green-consumers.xml"
"$quality_py" -m scripts.mandatory_test_gate "$quality_packet/green-focused.xml" --required-module tests.test_live_evaluation_evidence
"$quality_py" -m scripts.mandatory_test_gate "$quality_packet/green-focused.xml" --required-module tests.test_coworker_quality_eval
"$quality_py" -m scripts.mandatory_test_gate "$quality_packet/green-consumers.xml" --required-module tests.test_agent_eval
"$quality_py" -m scripts.mandatory_test_gate "$quality_packet/green-consumers.xml" --required-module tests.test_cohort_release_gate
"$quality_py" -m scripts.mandatory_test_gate "$quality_packet/green-consumers.xml" --required-module tests.test_cohort_scale_review
"$quality_py" -m scripts.mandatory_test_gate "$quality_packet/green-consumers.xml" --required-module tests.test_release_activation_bundle
"$quality_py" -m scripts.mandatory_test_gate "$quality_packet/green-consumers.xml" --required-module tests.test_cohort_release_ledger
"$quality_py" -m scripts.mandatory_test_gate "$quality_packet/green-consumers.xml" --required-module tests.test_day10_release_decision
"$quality_py" -m scripts.mandatory_test_gate "$quality_packet/green-consumers.xml" --required-module tests.test_staging_release_freeze
"$quality_py" -m scripts.mandatory_test_gate "$quality_packet/green-consumers.xml" --required-module tests.test_pilot_admission_verify
"$quality_py" -m scripts.release_contract_check
git diff --check
```

The `*-command.json` and `mandatory-gates.json` artifacts retain the actual
argument vectors, environment overrides, exit codes and elapsed times. Final
local commit/tree identity is supplied in the publication handoff, avoiding a
self-referential commit identifier in this contract. The published PR head and
main remained `26354100e809c14dfebbe79bb101bf032565e4c4` and
`ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808` at the final pre-publication read.
This is local source evidence; published exact-head CI and independent human
review remain pending. No protected corpus, real provider/model call, hosted
operation or qualification evidence was produced.

### Original reproduction commands

Run from this branch with the installed Coworker dependencies:

```bash
python -m pytest tests/test_live_evaluation_evidence.py tests/test_coworker_quality_eval.py tests/test_agent_eval.py tests/test_cohort_release_gate.py tests/test_cohort_scale_review.py tests/test_release_activation_bundle.py tests/test_cohort_release_ledger.py tests/test_day10_release_decision.py -q -rs --tb=short --junitxml=/tmp/p05-live-evidence-consumers-final.xml
python -m pytest tests/test_day8_telemetry_privacy.py tests/test_task_economics_evidence.py tests/test_day8_fk_plan_evidence.py tests/test_ruke_pilot_eval.py tests/test_pilot_workflow_eval.py tests/test_day10_release_decision.py tests/test_cohort_release_gate.py tests/test_cohort_health_gate.py tests/test_cohort_canary_progression.py -q -rs --tb=short --junitxml=/tmp/p05-prescribed-source-final.xml
python -m scripts.mandatory_test_gate /tmp/p05-live-evidence-consumers-final.xml --required-module tests.test_live_evaluation_evidence
python -m scripts.ruke_pilot_eval validate-registry
python -m scripts.release_contract_check
python -m scripts.day10_release_decision --help
```

### Status and next gate

Implemented and locally verified on this branch, including the later PR review correction above. Repository verification still requires published exact-final-head CI and independent maintainer review of that correction; the local reviewer is not an operator or release approver. Parent publishes and checks the final immutable head.

Staging qualification, production qualification and activation remain unverified / **SOURCE_ONLY / NO-GO**. The patch does not authenticate report authorship, rescore protected cases, prove model quality, confirm invoices, create custody or human-review evidence, or supply natural Temporal/recovery observations. Real Day 8 experiments need the operator-approved candidate, rate, budget and provider access; protected Day 9 evidence needs Owner D custody and independent original judgments; Day 10 needs the matching operated recovery/golden/rollback evidence and designated human approvals. No provider, telemetry, hosted, paid or GitHub-write action was performed by this task.
