# Rukh Evolution — reviewed agent improvement laboratory

Status: DESIGN ONLY / not implemented / not activated. Date: 2026-12-11 (Asia/Dhaka).
Inspected main: `0077d5f0bb161501c19dbf5bffaa69af6d5819cf`.

## Intent

Give the four Rukh experiences (Coworker, Writing, Fly, Proactive) a shared, internal engineering feedback process that converts observed failures into independently evaluated improvement proposals. This is not a fifth customer-facing product, a self-modifying production service, foundation-model training, a new orchestrator, or authorization to provision, spend, deploy, broaden permissions or merge. The first scope is an offline development-only research-skill pilot, building on the existing reviewed registry. No production activation follows from this design.

## Research basis

- [AlphaEvolve, Google DeepMind](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/): measurable evaluation of proposed alternatives.
- [GEPA, ICLR 2026](https://proceedings.iclr.cc/paper_files/paper/2026/hash/0e9e708b6f48e14fd0ac29e167413f76-Abstract-Conference.html): use trajectory feedback to propose prompt revisions.
- [Anthropic, effective agents](https://www.anthropic.com/research/building-effective-agents) and [agent evaluations](https://www.anthropic.com/research/demystifying-evals-for-ai-agents): separate generation and grading, test actual outcomes, retain stopping conditions.
- [Anthropic, engineering agents, 2026-12-07](https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents): turn reviewed failure clusters and expert feedback into incremental improvements, with separate go/no-go approval.
- [OpenAI, building agents](https://developers.openai.com/tracks/building-agents): tools, guardrails, tracing and evaluation.
- [Reflexion, NeurIPS 2023](https://proceedings.neurips.cc/paper/2023/hash/1b44b878bb782e6954cd888628510e90-Abstract-Conference.html): feedback and episodic lessons without model weight updates.
- [Voyager](https://voyager.minedojo.org/): reusable skill concepts; not evidence for unrestricted code execution or Rukh performance.

These publications motivate the design. Their measured outcomes are not transferable to Rukh without its own evidence.

## Source reuse and first unresolved dependency

- `services/coworker/agent_runtime.py`: existing bounded runtime; do not add a second scheduler or orchestration ledger.
- `services/coworker/skills.py`, `skill_manifests.py`, `reviewed_skill_registry.py` and `scripts/cw11_reviewed_skill_ops.py`: exact research-skill identity, fixed tool grant, limits, publication/selection/rollback and worker compatibility. Current manifest is code-reviewed and pinned; a candidate is NOT a valid publication. Do not relax its equality or blob checks.
- `scripts/pilot_workflow_eval.py`: 40 development cases, 10 per workflow/language cell (research brief and project report/email, BN and EN). Use `load_suite(development_only=True)` from trusted evaluator code. The CLI's default loader is not an optimizer isolation boundary. Current holdout scoring is explicitly blocked and same-checkout fixtures do not establish access exclusion. Do not give a proposer the full repository/holdout, hidden expected answers, evaluator code, or protected approval artifacts.
- `scripts/core_agent_eval_suite.py`, `scripts/coworker_quality_eval.py`: reuse safety and quality checks; offline output checks and calibration are not live model-quality proof.
- `services/coworker/day8_telemetry.py`: use existing allowlisted aggregates only. Do not expand its event schema to capture raw private prompts, documents, tokens, secrets, or model reasoning.
- `services/coworker/fly_code.py` and `fly_repository_tests.py`: existing reviewed patch and isolated test boundaries. Later engineering proposals must retain these limits and approvals.
- `scripts/cohort_release_ledger.py`: reuse existing release evidence and rollback controls; no second activation authority.

Current repository handoff: `docs/coworker-roadmap/DAY10_NO_GO_OPERATOR_HANDOFF_2026-12-06.md` records SOURCE_ONLY / NO-GO. Governance inputs, approved staging resources, exact worker identity, independent D holdout custody and release authorization remain prerequisites. This proposal cannot unblock them by changing policy. Do not infer a live qualified worker from CI.

## Architecture and authority

Evolution is an internal, manually admitted laboratory job, not a customer agent tool. Reuse a bounded execution path when one is authorized; first implementation can be a trusted offline CLI with zero provider requests. It does not need a new database, framework, fleet, service account with write authority, or a live model to validate candidate evidence.

1. Trusted intake selects approved development examples or separately consented, sanitized failure summaries. Bind each case to its source/version, target skill and objective; avoid raw customer conversations and protected holdout data. A customer preference update stays owner-scoped and is not a global learning signal.
2. Proposer receives a minimal development-only snapshot and an immutable task contract. It proposes at most two inert research-guidance alternatives with rationales tied to observed failures. No executable content, arbitrary tool or schema additions, unrestricted shell, network access, or repository/registry write access. The baseline stays immutable.
3. Trusted runner validates the candidate's scope and exact hashes, and performs matched baseline/candidate evaluations on fresh isolated copies of the same development inputs under the same approved model/profile, tool grants and resource ceilings. No candidate can select its evaluator, modify tests, or score itself.
4. Independent evaluator reads actual outputs, scores all expected cases and verifies source evidence. Report per-cell pass counts, required-fact recall, citation/language checks, changed cases, errors, and separately measured token/cost/latency when genuinely available. Calibration, missing metrics and provenance gaps are labeled. Do not turn a self-reported result into release evidence.
5. Candidate only advances to a human-review queue. Independently owned semantic/linguistic judgments and protected evaluation happen outside the proposer environment; use the existing release requirements and authorized reviewers. Rejected candidates remain inert; their rationale may become a development lesson, not a production instruction.
6. Maintainers alone decide whether to create a reviewed source change and update the reviewed skill manifest using the existing code review process. Only an authorized operator using the existing explicit publication/selection/rollback path may activate a qualified version. No automatic merge, deployment, flag mutation or promotion. Existing capabilities stay default-off.

Use explicit finite admission and stopping rules. Proposed starting limit is one target, one pinned baseline, at most two candidates per approved lab batch. Provider token/cost/time ceilings must come from an independently authorized budget; if absent, the lab stays offline and performs no provider calls. Do not retry indefinitely, self-spawn, increase quotas, or schedule repeated runs without authorization. Pause on any integrity or safety failure, inconclusive evaluation, exhausted budget or cancellation. Never automatically optimize Evolution's own guard, evaluator, or authority.

## Candidate and report contracts (proposed)

Treat candidates as data, not executable configuration. The first candidate permits only the research skill's guidance text to differ. Trusted baseline extraction must bind the source SHA, version, instruction digest, schema digests, tool-contract digest and unchanged grant/budgets. Candidate envelope includes a versioned schema, target identifier, baseline identity, candidate text digest, development-only evidence IDs, rationale and bounded size. Unknown fields or new targets fail closed. Keep untrusted text inert throughout.

A trusted comparison report identifies the exact suite and evaluator revision, baseline and candidate output digests, observed generation provenance (or unknown), all expected case IDs, four per-cell counts, changed-case outcomes, fact/citation/language checks, and usage provenance. A report must identify development-only status, calibration vs. submitted output validation, and unresolved human/release gates. It cannot contain a self-issued approval or grant. Persist artifacts through existing private evidence custody with immutable identity; no overwrite or fabricated signatures. Do not introduce a second release ledger.

An initial adapter can accept two complete development output sets and recompute scores through the existing evaluator. Refuse duplicates, incomplete inventories, baseline/candidate mismatch, holdout inputs, unverified manifests, invalid JSON or fabricated qualification claims. Evaluation output cannot be passed through from the proposer as trusted evidence. Report development comparison only. Existing protected-holdout access guard remains unchanged.

## Evaluation and stopping criteria

- Hard veto: cross-owner data, unauthorized mutation, secret exposure, additional tools, weakened permission/approval controls, budget expansion, evaluator/holdout contamination, failed mandatory checks or incomplete artifact identity.
- Development screen: complete expected 40-case inventory for each side; all 4 cells reported separately; no newly failing case in the initial conservative pilot; no weaker fact/citation/language or safety checks; at least one demonstrated correction, not merely a different prompt. This is a proposed conservative development screen, not a new release threshold. Report the exact counts and uncertainty; a small lexical dataset is not a capability claim.
- Model generation identity and economics: separate verified live evidence from supplied text and fixture calibration. Do not compare reference calibration to real model outputs as if they were equivalent. Matched generation, fixed cost/latency budget, repeat trials where authorized, and independent human evaluation are required before claiming improvement. Use existing stricter thresholds, never lower them.
- Independent protected holdout: a separately controlled, access-excluded evaluation set, with D custody and original blinded judgments under the repository's pilot contract. If candidate developers could access the existing holdout, create a separately authorized fresh protected set rather than treating its hashes as access isolation. Never expose the set or raw grades to the optimizer.
- Actual release: require exact-candidate CI, security/governance, operated staging, relevant human quality and economics evidence, existing separate approvals, compatible worker identity and explicit rollback target. No stage of the laboratory substitutes for these.

## Expansion after the research pilot passes its own gates

| Experience | Failure signal | Candidate surface | Independent acceptance |
|---|---|---|---|
| Coworker | Wrong tool, missing facts, fabricated citations, stale context | One bounded non-consequential reviewed guidance update | Citation evidence, complete artifact checks, bilingual human evaluation, replay and access controls |
| Writing | Incorrect correction, altered meaning, false positives, poor tone | Reviewed language guidance or a separately reviewed rule proposal | Exact span validation, meaning preservation, Bangla/English blind linguistic judgments, quick-check latency and fallback behavior |
| Fly | Failing build or test, unresolved bug, misleading completion | Reviewable inert patch or instruction change through existing Fly boundary; no self-applied source changes | Reproduce original failure, test actual patch, independent reviewer, untouched mandatory tests, isolation and approval contracts |
| Proactive | Missed schedule, duplicated occurrence, irrelevant suggestion, stale permission | Non-consequential briefing/relevance guidance only initially | Natural schedule and event qualification, no duplicate or stale mutation, relevance and notification consent, recovery |

Broader code or policy changes remain ordinary maintainer-led engineering work with separate review and qualification. Do not turn the four product experiences into unrestricted self-modifying agents. No cross-user learning without distinct consent and approved governance.

## Proposed bounded implementation slices (not approval to execute)

1. **EV-01: Offline paired evaluator.** Add a narrow development-only comparator, with focused tests, using the existing development-only loader and scorer. Candidate and baseline complete outputs are inert inputs. Negative controls cover missing/duplicate rows, wrong split, hashes, newly failing cases, malformed telemetry and false qualification claims. No network, runtime flags, schema changes, provider access, holdout or activation.
2. **EV-02: Inert proposal contract.** Add exact research-guidance baseline and candidate binding, bounded schema and private review bundle. Test no tool/schema/grant expansion, tampering, and stale baseline. No changes to the reviewed registry's authority.
3. **EV-03: Authorized isolated generation.** After explicit budget and data approval, attach a bounded proposer and matched generation runner to EV-01/02, separate from the protected evaluator. Test cancellation, quotas, failure, source revocation and isolation. No self-modification.
4. **EV-04: Review and release handoff.** Human review of a successful candidate, existing CI and release custody, independent D judgment, compatible worker and approved operator selection. Do not implement any auto-activation path.
5. **EV-05: Specialist expansion.** Only after pilot evidence, add one agent-specific target at a time with independently defined acceptance cases. Keep each change reviewable and additive.

First execution task is EV-01 only, after maintainer reviews this design and an implementation plan identifies exact interfaces/tests. Record each bounded task in the existing roadmap and distinguish implementation, repository verification, staging verification, production qualification and activation. No code, tests, credentials, user data, provider calls, infrastructure or release state changed by this document.
