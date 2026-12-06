# Package 04A persistent-goal context scope

- **Objective and user-visible behavior:** A scheduled document-only briefing must use its approved source pins without adding relevant but unselected historical tasks from the owner's workspace. Apply the same source boundary to manual persistent-goal runs. Preserve existing standalone Agent task continuity.
- **Dependencies and current evidence:** Reuse the implemented personal-goal, automation, Runtime v3, context and document-task paths. `GoalResource` supports documents and memory namespaces; it does not authorize historical tasks. `AgentRun.goal_id` and `goal_revision` are server-owned admission metadata committed before the run outbox. An automation occurrence links to its run later, so that link cannot safely determine the context policy during dispatch.
- **Base branch/SHA:** `main`, `6eed8b6206e48e69e6acb2df120baa18dea9e9c2`.
- **Work branch/PR:** `fix/package04-briefing-context-scope`; publication and exact-head CI pending.
- **Existing interfaces:** `ContextService._resolved`, `for_run` and `planner_context`; `AgentRepository.create`; `AutomationRepository.accept_occurrence`; the authenticated goal and automation APIs; `AgentRuntime.decide_v3` and `execute_step`; `DocumentRunner`; existing DeepSeek HTTP adapters.
- **Exact files:** `services/coworker/context.py`, `tests/test_automations.py`, this task contract, and `docs/coworker-roadmap/PROGRESS.md`.
- **Interface/schema compatibility:** No signature, API, database, event, workflow-history or feature-flag changes. The prior-task query is eligible only for standalone runs without a persistent goal and without the existing conversation restriction. The new decision uses persisted goal metadata, not an automation idempotency-key prefix or the later occurrence link.

## Acceptance scenarios

1. Admit a real scheduled briefing for an owner/project goal with one document. Read verified local bytes through both context interfaces. The selected document remains present; unselected same-workspace completed-task notes and output are absent from excerpts and source maps.
2. Observe context after the real run-admission transaction but before the automation occurrence links to the run. The persistent goal binding already exists, and the same source boundary applies.
3. Admit a run through the real manual goal endpoint. Its current behavior attaches no document IDs; retain that behavior and return no ambient historical-task context.
4. Preserve ordinary standalone Agent historical-task continuity and the existing conversation selected-source restriction using the existing context regressions.
5. Execute the actual Runtime v3 planner, decision persistence, tool invocation, task extraction, draft generation and artifact completion with HTTP mock transports replacing only external provider responses. Echo supplied planner context in the synthetic decision so a scope failure can propagate. Both serialized provider requests exclude the historical-task marker and retain the approved document text. Exact document-version pins and one charged planner/draft attempt remain intact.

## Reproduction and change

The original query in `ContextService._resolved` selected relevant completed/needs-input tasks by owner and workspace for every run except a conversation. A document-only briefing therefore gained an extra historical task even though its immutable document pins and goal resources were correct. The model could incorporate that excerpt in its next-step objective, which then became a task instruction and a draft source.

Before changing production code, the three focused real-fixture regressions failed on the base implementation: the scheduled context included an extra `prior_task`; the manual goal context included `prior_task` despite no attached sources; and the unselected marker appeared at both `planner` and `draft` HTTP boundaries. The final RED run reported **3 failed, 79 deselected**, exit 1. The test fixture uses migrated SQLite, real repositories/authenticated APIs, local object bytes and the production adapters; it is not an AST or copied-function reproduction.

The minimal fix makes persisted `run.goal_id is None` a further condition for the existing prior-task query. No filtering, ranking, source validation, source-pin creation, budget or worker behavior changes.

## Verification commands

Run from the repository root with the locked Coworker environment:

```bash
uv sync --locked --extra coworker
uv run --locked --extra coworker python -m pytest tests/test_automations.py -k 'goal_context_excludes_unselected_prior_tasks or briefing_model_requests_exclude_unselected_prior_tasks' -q
uv run --locked --extra coworker python -m pytest tests/test_automations.py tests/test_context_memory.py tests/test_personal_goals.py tests/test_agent_v3_decision_recovery.py -q
git diff --check
```

The focused suite covers the actual affected source and model boundaries. Full repository checks, independent review and exact published-head CI remain required before merge.

## Boundaries and operation

- Owner, resource/version, memory namespace, connector grants, deletion/revocation and content-hash validation remain enforced by existing code. The change only removes unselected task context; it grants no new read or execution authority.
- Model reservation and settlement, timeouts, cancellation, source revalidation, approved document pins and same-run verified handoffs retain their existing paths. Synthetic HTTP transports make no provider calls.
- Existing personal-goal, automation, context and Runtime v3 gates remain unchanged. This work activates no capability. A rollback must not qualify affected goal runs while their source boundary is unresolved.
- Staging prerequisites are unchanged: an approved matching candidate and runtime identity, authenticated synthetic owners, durable Temporal worker/schedule, approved source selection, two natural briefing opportunities and the following paused opportunity. Local calls to `accept_occurrence` do not prove real scheduled delivery.
- Out of scope: UI language selection, notification-evidence collection, schedule semantics, manual endpoint document attachment, new authorization types, provider transactions, deployment, remote mutation and production activation.

## Completion evidence

| Level | Status | Revision / evidence |
| --- | --- | --- |
| Implemented | Yes, isolated working tree | Minimal guard and real-fixture regressions based on `6eed8b6206e48e69e6acb2df120baa18dea9e9c2` |
| Repository-verified | Focused and adjacent local checks pass; published-head CI pending | RED: 3 failed, exit 1; focused GREEN: 3 passed, exit 0; adjacent suite: 158 passed, exit 0; zero skips |
| Staging-verified | Pending | No hosted execution in this task |
| Production-qualified | No | Release qualification remains outside this source patch |
| Activated | No | No gates, credentials or deployments changed |

- **Test counts:** The focused RED and GREEN each deselected 79 other automation cases. The complete four-module command above passed **158 tests in 390.30 seconds**, with zero failures and zero skips. It includes the existing standalone-task continuity, conversation source selection, source revalidation, personal-goal and Runtime v3 recovery/budget regressions. `git diff --check` passed. The test invocations produced console logs, not JUnit reports. Full repository and published-head CI were not run by this task.
- **Review findings:** Independent agent source review found no blocking issue in the guard or regressions. The occurrence/run link is unavailable during part of the actual admission window; the earlier trusted goal binding closes that boundary. The manual goal endpoint's empty document selection is retained, not expanded by this fix. This read-only review did not duplicate the adjacent suite and is not a hosted or human qualification receipt.
- **Residual risks:** Synthetic local provider responses verify request scope and persistence, not model quality, natural Temporal timing, real notification delivery or PostgreSQL concurrency. An already persisted decision/task containing historical context is not retroactively rewritten.
- **Next action:** Hand the isolated branch to the parent for publication and exact-head CI. No commit, push or PR was performed by this implementation task.

## PR review and current-main conflict resolution — 6 December 2026

Current-main conflict review on 6 December: merge `ae31abda84f08293773bb78d9dea4cfad8122def` into this PR without rewriting its existing history. The only conflict was the prepended progress log; both the PR record and all incoming WP03 records are retained. The context implementation and regression-test blobs match the pre-merge PR. Fresh merged-tree verification passed 111 automation, context-memory and personal-goal tests with zero skips, failures or errors. Hosted checks must run on the new published head; independent maintainer approval remains required.
