# RUKH-03: preserve functional-case identity and receipt finality

- Objective: reuse the published `python_stdio_v1` profile and preserve its exact server-derived identity through queueing, cancellation and terminal source scrubbing. Infrastructure/setup failure and revoked authority must not produce functional evidence.
- Base: draft #1052 at `a1e13d3ef3becfc6313f1f68feb88c19c5e76e99`, preserving #1051 lifecycle `977f38af6ae098d677a60126115b50a01ea9f1e0` and the selected empty-procfs/seccomp runtime. Work branch: `fix/rukh-03-stdio-receipt-finality-20261206`.
- Existing contracts: the shared stdio parser/supervisor, exact plan/snapshot/attempt receipt, existing SandboxSession/SandboxExecution records, source scrubbing, cancellation, completion replay and fresh repair review/application. No alternate profile, new ledger, database migration or orchestrator.
- Additive owner DTO: `test_profile` and `stdio_plan`, using the existing metadata-only plan shape (case path/version/digests, entrypoint, case IDs and count). No stdin, expected output, executable source or private completion binding is returned through these fields. Preserve legacy scrub markers and the exact private completion replay binding.
- Scope: shared stdio helper, existing sandbox identity/scrubbing and affected worker/API regressions. Frontend changes are independently owned and must consume this same stdio ABI. Host loader, Docker/CI and controlled image qualifier are independently owned; this slice does not change their policy or tests.
- Tests first: reproduce queued/terminal identity loss, a consistent reserved-125 observation at the actual completion API, and cancellation or loss of control during final source cleanup. Only demonstrated gaps are fixed. Preserve successful controls, failed functional assertions, old unittest/direct Python behavior, and source-free exact replay.
- Verification: targeted actual entry regressions, the affected stdio/legacy worker and service modules with zero-skip gates, and the existing PostgreSQL lifecycle gate if source locking changes. Local namespace substitution remains explicitly distinct from actual image/kernel qualification.
- Authority: default-off flags, limits, worker authentication, owner/project/source/attempt identity, approval, repair budgets and source retention remain unchanged. No provider call, deployment, hosted mutation or activation.

## Reproduced defects and bounded repair

The owner-facing execution DTO had no profile or case-plan identity while a stdio run was queued, and terminal source scrubbing removed that identity on cancellation, expiry and worker failure. The existing terminal result could retain it after ordinary completion, but the UI could not consistently identify or bind a queued or cancelled run. The additive `test_profile` and `stdio_plan` fields now come from the stored request or existing result. Only the established metadata fields are copied. Unknown historical identity is `null`; it is not guessed to be unittest. Legacy direct-Python/unittest scrub markers remain unchanged, while stdio source scrubbing retains bounded non-secret identity. The existing completion replay digest/worker/attempt binding stays private and unchanged.

The actual completion API accepted a self-consistent case observation with the launcher's reserved exit `125` as a **verified functional failure**. The worker already rejected that code before producing a receipt. The shared receipt validator now rejects it at the API boundary too. This was not a reproduced passing result. A denied observation leaves the live execution available for a valid current-attempt completion, which the regression verifies.

The final worker control check ran before removal of the outer private source directory. Cancellation or a lost control response during that cleanup could therefore be followed by an unnecessary completion POST. Existing API lifecycle checks would still reject lost authority; an accepted false success was not reproduced. The final control call now runs after source cleanup and before the final budget check and receipt. The continuing control completes successfully, while stop/lost-response controls publish no completion; all child processes and private paths are gone.

## Tests-first evidence

Evidence files are outside the repository, under `/workspace/scratch/a277a9794633/` unless otherwise stated. Counts overlap and must not be summed as separate qualification credit.

| Scope | Result | Evidence |
| --- | --- | --- |
| New actual API and real-child regressions against unchanged #1052 | 9 failed, 142 deselected, zero skips, 6.26 seconds | `master03-stdio-finality-red.log` and `.xml` |
| Same nine regressions after the bounded repair | 9 passed, 142 deselected, zero skips, 5.77 seconds | `master03-stdio-finality-green.log` and `.xml` |
| Four affected stdio, repository and reviewed-code modules | 250 passed, zero failures/errors/skips, 224.89 seconds | `master03-stdio-finality-affected.log` and `.xml` |
| Independent root review and the same nine actual-entry regressions | 9 passed, zero skips, 5.53 seconds; both module gates passed | `/tmp/master-stdio-finality-independent.log`, `.xml` and `-source.json` |

The nine cases include five terminal outcomes (success, functional failure, cancellation, expiry and worker failure), the reserved-125 API observation, and three final-cleanup outcomes (continue, stop and lost response). They check prepared/running/terminal owner GET/list identity, foreign-owner denial, exact metadata fields, source and lease removal, private binding exclusion, absence of a completion POST after lost authority, and successful controls.

The expanded command was:

```sh
uv run --locked --extra coworker pytest -q \
  tests/test_fly_stdio_profile.py \
  tests/test_fly_stdio_repository.py \
  tests/test_fly_repository_execution.py \
  tests/test_agent_code_proposal_persistence.py \
  --basetemp=/tmp/rukh03-stdio-finality-affected \
  --junitxml=/workspace/scratch/a277a9794633/master03-stdio-finality-affected.xml
```

All four `scripts.mandatory_test_gate` invocations passed against that report, requiring respectively `tests.test_fly_stdio_profile`, `tests.test_fly_stdio_repository`, `tests.test_fly_repository_execution` and `tests.test_agent_code_proposal_persistence`. `git diff --check` passed. No locking or query ordering changed, so this bounded serialization/validator/control-placement slice did not rerun the separate PostgreSQL lifecycle matrix. The inherited lifecycle regressions remain intact.

Independent review read the whole identity/scrub diff, shared reserved-exit validation, final outer cleanup placement and existing API completion authority checks. It found no blocking issue; hashes of all four production/test files were unchanged throughout its run. The local child fixtures substitute namespace launch and establish source/control behavior only. They do not constitute actual image, kernel, operated staging or release qualification.

## Integration and completion boundary

The next bounded integration is the independently reviewed stdio UI binding slice on published empty-file compatibility #1054 (`05b18a14b03a569c7b6d872a15f695b1538e275d`, tree `5e7b650f1080dc955ed8dafd3ccee11ee90fa583`). That preserves explicit profile/case/workspace bindings, uncertain retry identity and the actual top-level admission-session contract. Separately owned host attestation, repository-context and workspace-sync work are not folded into this diff.

The earlier local JSON-profile implementation is retained only as a superseded reviewed checkpoint; it is not published as a second profile. Exact published-head CI and maintainer review remain pending before repository completion is claimed. Staging verification, release qualification, deployment and activation are not claimed. Default-off flags, budgets, confinement, approval and provider authority are unchanged.
