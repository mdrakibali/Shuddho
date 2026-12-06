# Live Model Identity Continuity

This increment closes the AI-runtime identity gap between Shuddho's live planner gate, multilingual quality gate, final controlled-cohort admission, and the signed activation handoff.

## Problem

A release could previously have:

- a valid live planner pass;
- a valid multilingual quality pass;
- the same release ID;
- the same rollout manifest;

while the two evaluations were produced by different DeepSeek models or different source revisions.

The staging evidence map also treated the `model` gate as a generic passed reference rather than machine-verifying the planner artifact.

## Invariant

For every new operational release:

`planner.rollout_manifest_sha256 == quality.rollout_manifest_sha256 == SHA256(reviewed rollout)`

and:

`planner.provider_model == quality.provider_model`

and:

`planner.source_revision == quality.source_revision`

## Live planner evidence

`agent_eval.py --live` now requires:

- `--release-id`;
- `--rollout`;
- a full lowercase source revision from `SHUDDHO_SOURCE_REVISION`, `RENDER_GIT_COMMIT`, or `GITHUB_SHA`.

The artifact records:

- release ID;
- rollout SHA-256;
- fixture SHA-256;
- configured DeepSeek model;
- exact source revision;
- timestamp;
- pass/fail decision and failures.

The actual live planner uses the same `DEEPSEEK_MODEL` value recorded in the artifact.

### Original result consistency

Current planner reports use `live-runtime-v3` or `live-legacy-planner`. New operational input must retain complete unique original case results, matching pass/fail and per-language summaries, and measured token/latency accounting. V3 also retains every original decision and the final completion or expected safe no-tool outcome. Its latency percentiles are calculated over individual decisions, while each case's tokens and latency are their sums.

The report's model inventory and v3 case/decision models must agree with `provider_model`. The v3 evaluator's recorded fallback for an absent or empty decision-model value remains the configured provider model. Actual DeepSeek adapters record that configured model directly.

The verifier reconciles the submitted positive token/cost budgets and blended rate against original usage. It recomputes the rounded micro-USD estimate and effective token limit, checks the configured limits, and rejects a later model call after the token limit was already exhausted. Measured zero tokens or latency remain valid. This establishes accounting consistency, not provider invoice accuracy or operator approval.

Historical full-row planner reports in plain `live` mode remain verifiable without modern summary/model/budget fields. If newer claims are supplied, they must reconcile with the original rows. Scalar-only archives cannot substitute for original results in new operational decisions. Existing historical bundle and scale-reader semantics remain unchanged.

## Multilingual quality evidence

Live quality evidence now also records the exact source revision and fails before provider calls when no valid revision is available.

The final gate requires its provider model and source revision to match the verified planner artifact.

## Final controlled-cohort admission

New operational final-gate runs require both:

- `--model-eval`;
- `--quality-eval`.

The gate parses both artifacts directly. A generic staging evidence reference cannot substitute for either AI-runtime proof.

## Activation bundle and schema-v16

The release activation bundle records exact SHA-256 hashes for both live planner and live quality artifacts.

Schema-v16 append independently checks the supplied files against those bundle hashes before signing the bundle event. Historical bundles without these additive hashes retain their original verification semantics.

## Scope

This is evidence continuity only. It does not change the deployed model, source revision, feature flags, cohort membership, provider permissions, or action authority.
