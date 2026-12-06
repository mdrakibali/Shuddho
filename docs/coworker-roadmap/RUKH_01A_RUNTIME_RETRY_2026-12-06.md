# RUKH-01A — task-tool retry recovery

- **Objective and user-visible behavior:** a harmless document task that encounters one transient draft-provider failure retries within the existing tool contract and returns one verified private result. Replaying the completed step must not create another task, draft, export or receipt.
- **Dependency tasks and current evidence:** existing Runtime v3 decision, task, checkpoint, budget and receipt repositories. Fresh GitHub inspection found no overlapping open implementation PR; #1027 and #1029 concern staging evidence. Baseline application, Coworker, frontend, browser and PostgreSQL 18 checks pass; governance and the merge gate remain blocked independently.
- **Base branch/SHA:** `main`, `6eed8b6206e48e69e6acb2df120baa18dea9e9c2`.
- **Work branch/PR:** `fix/rukh-01a-runtime-retry-20261206`; draft publication and exact-head CI are tracked by the parent Package 01 handoff.
- **Existing interfaces to reuse:** `AgentRuntime.execute_step`, `execute_tool_contract`, `AgentRepository.record_tool_retry`, `Repository.create_task`, `DocumentRunner`, `AgentActivities.step` and `AgentWorkflowV3`.
- **Exact files:** `services/coworker/agent_runtime.py`, `tests/test_agent_v3_decision_recovery.py`, `tests/test_coworker_temporal.py`, this contract and `PROGRESS.md`.
- **New interfaces/schema/compatibility:** none. The runtime change is the missing `asyncio` import needed by its existing `asyncio.to_thread` retry callback. No change to tool metadata, retry bounds, task keys, workflow histories or database schema.

## Acceptance scenarios and assertions

| Scenario | Observable assertions |
| --- | --- |
| English and Bangla document, first draft fails and second succeeds | Two actual draft-model attempts, persisted failed/completed usage, same `agent:<run_id>:1` key and task ID, one retry checkpoint, one receipt and one native export operation; exact output language, owner-scoped stored-byte SHA-256 readback and native DOCX paragraph content |
| Completed ordinal replay through the Temporal activity entry after the run deadline | Same task/artifact/receipt identity; no additional model calls, task admissions, exports, checkpoints or activity events |
| Both allowed draft attempts fail | Two attempts and one retry checkpoint; no export or receipt; existing failure path records failed task/run |
| Cancellation between attempts | One draft attempt, no result or second model call, cancelled run retained |
| Deadline expires between attempts | Existing reservation guard returns `agent_deadline`; no second provider call or export |
| A competing `needs_input` or `blocked` outcome settles between attempts | Existing resource-link guard prevents resumed tool work; terminal outcome and absence of receipts preserved |
| Real Temporal Runtime v3 document → email → complete, clean and transient-failure variants | Two uniquely bound child tasks, matching invocation receipts and task keys, three planner decisions, exactly one retry checkpoint only for the injected draft failure, stable completed-step replay and private content absent from Temporal history |

## Reproduction and implementation

The real `AgentRuntime.execute_step` entry raised `NameError: name 'asyncio' is not defined` while awaiting the retry observer after its first draft failure. All seven new focused regression instances reproduced that failure before the import was added. The tests use real SQLite repositories, model-usage settlement, document checkpoints, native rendering, private object storage and receipt finalization. Only paid model generation is simulated.

The real Temporal regression exposed a second symptom of the same defect: Temporal recovered the failed activity and the workflow eventually completed, but the expected durable `tool_retry` checkpoint was missing. Against the original source the transient variant failed with checkpoint count `0` instead of `1`. The import restores the existing observer and bounded in-tool retry; it does not change the approved-action reconciliation path.

## Verification

```bash
uv run --locked --extra coworker pytest -q -rs tests/test_agent_v3_decision_recovery.py -k document_retry --junitxml=/tmp/rukh-01a-focused.xml
uv run --locked --extra coworker pytest -q -rs tests/test_tool_execution_reliability.py tests/test_agent_v3_decision_recovery.py tests/test_agent_v3_terminal_finality.py --junitxml=/tmp/rukh-01a-reliability.xml
uv run --locked --extra coworker python -m scripts.mandatory_test_gate /tmp/rukh-01a-reliability.xml --required-module tests.test_agent_v3_decision_recovery
uv run --locked --extra coworker python -m scripts.mandatory_test_gate /tmp/rukh-01a-reliability.xml --required-module tests.test_agent_v3_terminal_finality
SHUDDHO_TEMPORAL_TESTS=true uv run --locked --extra coworker pytest -q -rs tests/test_coworker_temporal.py -k result_aware --junitxml=/tmp/rukh-01a-temporal.xml
uv run --locked --extra coworker python -m scripts.mandatory_test_gate /tmp/rukh-01a-temporal.xml --required-module tests.test_coworker_temporal
```

The recovery module is already explicitly collected with a mandatory no-skips gate in `.github/workflows/ci.yml`. The existing Temporal integration module is also collected by the Coworker job. No new CI bypass or optional-only test path is introduced.

Observed local results:

- Unchanged reliability/recovery/finality baseline: **81 passed, 7 new cases deselected**, zero skips (240.56 seconds).
- Runtime regression RED: **7 failed, 47 deselected**, zero skips; all seven failures reach the missing-import `NameError` (29.74 seconds).
- Runtime regression GREEN: **7 passed, 47 deselected**, zero skips (36.50 seconds); mandatory JUnit gate passes.
- Combined reliability/recovery/finality GREEN: **88 passed**, zero skips (268.88 seconds); both required-module JUnit gates pass.
- Focused rerun after independent-review language/checksum/DOCX assertions: **7 passed, 47 deselected**, zero skips (31.60 seconds).
- Real Temporal RED, transient variant against original source: **1 failed, 36 deselected**, zero skips, because the durable retry checkpoint is missing (10.79 seconds).
- Real Temporal GREEN, clean and transient variants: **2 passed, 35 deselected**, zero skips (17.00 seconds); mandatory JUnit gate passes.

## Boundaries and rollback

- Secrets, owner, grant, approval and egress boundaries are unchanged. Tests use local synthetic owners and simulated model responses, with no external sends or paid-provider requests.
- Existing model-call/token reservations, tool attempt bounds, cancellation, deadlines and terminal-state fences remain authoritative. Tests assert the failed attempt's usage rather than treating it as free work.
- No capability flag or activation state changes. A deployment with Agent Runtime disabled retains its existing disabled behavior. Reverting this one-line runtime correction would restore the reproduced retry defect.
- **Out of scope:** Writing round trips (01B), reviewed conversation binding (01C), paid-provider quality, operated staging, production qualification and activation.
- **External prerequisites and owner:** Package 02 / staging operator must provide the separately authorized matching frozen API/worker/database identity and run the eligible interrupted/recovered workflow in operated staging. A maintainer must review the exact PR head; the repository operator owns the independent governance configuration blocker.

## Completion evidence

| Level | Status | Evidence |
| --- | --- | --- |
| Implemented | Yes, on this review branch | Missing import corrected with runtime and Temporal regressions |
| Local focused verification | Passed | Seven regressions fail before and pass after the import; broader final-head evidence recorded at handoff |
| Repository-verified | Pending final-head CI and review | Existing mandatory module gates remain in force |
| Staging-verified | Not established | Requires Package 02 operated evidence |
| Production-qualified | Not established | No release decision made |
| Activated | No | No flags, providers, deployments or authority changed |

- **Review findings/resolution:** read-only independent code review found no blocking production defect. The reviewer requested direct native-output evidence for the two language variants; the regressions now check exact persisted language, owner-scoped stored-byte checksums and English/Bangla DOCX text, plus unchanged invocation snapshots on replay.
- **Residual risk:** the native renderer, repository and local Temporal engine are exercised; the draft model is simulated and persistence is SQLite for these cases. This is not live provider-quality, PostgreSQL race or hosted worker-restart evidence.
- **Next exact action:** inspect final branch diff and exact-head mandatory CI, resolve review findings, then hand the eligible scenario to the authorized staging operator.
