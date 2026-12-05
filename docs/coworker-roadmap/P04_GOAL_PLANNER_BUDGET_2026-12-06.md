# Package 04 — cumulative goal planner budget

- Objective and behavior: enforce the existing optional `budget.max_planner_tokens`
  before a persistent goal can reserve more planner work; preserve concurrent
  admission and goal edits without an Account/Goal lock cycle.
- Base: main `ae31abda84f08293773bb78d9dea4cfad8122def`.
- Branch: `fix/rukh04-goal-planner-budget-20261206`; PR publication is separate.
- Dependencies: existing personal-goal revisions, AgentRun planner reservations,
  owner/account serialization, provider leases and mandatory PostgreSQL CI.
- Files: `services/coworker/agent_repository.py`,
  `services/coworker/goal_repository.py`,
  `tests/test_goal_planner_budget_postgres.py`, the existing PostgreSQL 18
  qualification group in `.github/workflows/ci.yml`, this contract and
  `docs/coworker-roadmap/PROGRESS.md`.
- No public signature, schema, ledger, migration, feature flag or provider
  authority is added.

## Accepted cap semantics

The optional cap is cumulative **reserved planner tokens** across every
AgentRun with the same owner and persistent goal, including earlier goal
revisions and terminal runs. Existing `max_runs` is already cumulative across
those identities. The architecture distinguishes a goal budget from each
finite run; original PA-01 source did not implement token-cap enforcement or
define refunds. This task explicitly adopts the existing conservative
`AgentRun.planner_tokens` reservation semantics.

A known smaller settlement, unknown usage, capacity release, cancellation or
goal revision does not refund this allowance. Exact committed activity replay
does not reserve again. A changed current goal cap governs future reservations:
lowering below already reserved usage blocks more work without rewriting the
past; an explicit increase can permit more work. Null/missing caps, including
legacy null budget objects, preserve current limits. Standalone runs and other
goals do not consume this goal's cap. Child-task model accounting remains under
its existing budgets; this field specifically limits planner reservations.

The Runtime v3 remaining-budget hint reports the minimum of the run remainder
and optional goal remainder. It is not an authorization decision; the locked
reservation transaction checks again.

## Atomicity and lock order

Preserve the existing planner/child-model **AgentRun → Account** ordering.
After Account serialization, lock the owner-scoped PersonalGoal, read its
current cap, and query the plain sum of linked runs' planner reservations.
Reject excess with `goal_planner_budget` before mutating daily usage, provider
leases or run counters. Do not lock every linked run: concurrent callers can
already hold different run locks.

Goal update/lifecycle mutations must acquire **Account → Goal**, matching run
and automation admission. Their revision/audit inserts implicitly take
Account foreign-key locks. The former Goal-first order deadlocks with
Account-first admission; a real disposable PostgreSQL test reproduced it.
The goal repository's shared locking helper should align both update and
transition callers. Settlement needs no new goal lock or counter because
the reservation total is monotonic.

## Reproduction and acceptance

The public goal API accepted a one-token cap, admitted a run, and permitted a
two-token planner reservation in Runtime v1 and v3. The global v3 limit still
rejected an excessive reservation. No provider was called.

An isolated main `6eed8b6206e48e69e6acb2df120baa18dea9e9c2` archive produced
22 PostgreSQL 18.7 cases: 13 intended failures, nine positive controls, zero
errors/skips. The two production files are unchanged between that base and
this task's refreshed main. On refreshed main, the adapted module plus the
11 existing personal-goal tests reproduced 13 failures and 20 passes with
zero errors/skips before the implementation.

Acceptance covers both runtimes; cross-run concurrency; exact-limit positive
reservations; known/unknown settlement, release and cancellation; run and
committed-activity replay; old null/missing caps; unrelated/standalone work;
revisions and cap changes; the v3 remaining hint; and goal-edit overlap with
reservation/admission. Every PostgreSQL test must run without skips in the
existing mandatory PostgreSQL 18 CI group.

## Verification and boundaries

Run the dedicated module against an owned disposable loopback PostgreSQL 18,
the existing personal-goal, automation, planner-reservation and Runtime v3
recovery/finality tests, and real Temporal compatibility/replay tests.
Use `scripts.mandatory_test_gate` for required JUnit modules.
Inspect exact published-head CI and independent review separately.

No real provider inference, hosted writes, credential access, provisioning,
deployment or activation is needed. Production capability flags retain their
existing defaults. No budget authority is broadened.

## Recorded local verification commands

These paths identify local workspace evidence, not hosted CI artifacts.
The locked Python executable was shared read-only with the isolated source
worktree. Selection used full modules and explicit node IDs; no `-k`
expression was used. The owned PostgreSQL cluster was already initialized
with the disposable `shuddho_coworker_test` database. Start, tests and stop
were kept in one parent process so the local tool host retained the server.

```bash
TASK_SOURCE=/workspace/scratch/476122c6c31d/goal-budget-fix
TASK_PYTHON=/workspace/scratch/476122c6c31d/Shuddho/.venv/bin/python
export TASK_EVIDENCE=/workspace/scratch/476122c6c31d/verification/goal-budget-review-550b1b1f
TASK_PG_CTL=/tmp/rukh-pg18.7/package/native/bin/pg_ctl
TASK_PG_DATA="$TASK_EVIDENCE/pgdata"
cd "$TASK_SOURCE"
export PYTHONPATH="$TASK_SOURCE:$TASK_SOURCE/tests"
export PYTHONDONTWRITEBYTECODE=1
export SHUDDHO_TEST_POSTGRES_URL=postgresql+psycopg://shuddho_test@127.0.0.1:55845/shuddho_coworker_test
export SHUDDHO_TEMPORAL_TESTS=true
export SHUDDHO_TEMPORAL_HISTORY_ARTIFACT_DIR="$TASK_EVIDENCE/histories"

"$TASK_PG_CTL" -D "$TASK_PG_DATA" -l "$TASK_EVIDENCE/postgres.log" \
  -o "-p 55845 -h 127.0.0.1 -c unix_socket_directories=''" -w start
"$TASK_PYTHON" -m pytest \
  tests/test_goal_planner_budget_postgres.py tests/test_personal_goals.py \
  -q -rs --tb=short -p no:cacheprovider \
  --junitxml="$TASK_EVIDENCE/green.xml"
"$TASK_PG_CTL" -D "$TASK_PG_DATA" -m fast -w stop
```

At test-only commit `bd8681c2fddd3ee7539bfbe2d620d597aaa77c46`, the same
dedicated pytest invocation used `--junitxml="$TASK_EVIDENCE/adapted-red.xml"`
and exited 1 with 13 failures and 20 passes. The implemented tree's command
exited 0 with all 33 passing. Both reports remain local evidence.

The recovered compatibility run used the following exact pytest selections,
each in a separate process. Its ignored `test-artifacts` directory temporarily
pointed to a uniquely owned `/tmp/shuddho-goal-budget-tests-*` directory to
avoid the exhausted workspace filesystem; the link and target were removed
afterward. The PostgreSQL server was started with the command above before
the `postgres` group and stopped after the final group. The JSON record
`compatibility-recovery.json` retains every expanded argv, exit code,
duration and report path; `compatibility-summary.json` retains the original
failed combined attempt, which also included `--durations=10`.

```bash
run_goal_budget_check() {
  TASK_GROUP="$1"
  shift
  "$TASK_PYTHON" -m pytest "$@" -q -rs --tb=short -p no:cacheprovider \
    --junitxml="$TASK_EVIDENCE/compatibility-green-$TASK_GROUP.xml"
}
run_goal_budget_check v3-recovery tests/test_agent_v3_decision_recovery.py
run_goal_budget_check temporal tests/test_coworker_temporal.py
run_goal_budget_check replay tests/test_temporal_history_replay.py
run_goal_budget_check postgres \
  tests/test_coworker_postgres.py::test_daily_token_reservation_and_settlement_are_atomic \
  tests/test_coworker_postgres.py::test_agent_planner_call_limit_and_daily_budget_are_atomic \
  tests/test_coworker_postgres.py::test_planner_and_draft_share_one_provider_capacity_pool \
  tests/test_coworker_postgres.py::test_global_provider_daily_budget_is_atomic_across_workspaces \
  tests/test_coworker_postgres.py::test_known_usage_reduces_global_daily_reservation
run_goal_budget_check automations tests/test_automations.py
run_goal_budget_check v3-finality tests/test_agent_v3_terminal_finality.py
run_goal_budget_check planner \
  tests/test_coworker.py::test_budget_unknown_outcomes_and_cancel_block_future_calls \
  tests/test_coworker.py::test_agent_planner_budget_is_reserved_before_provider_call \
  tests/test_coworker.py::test_restricted_run_planner_and_fallback_never_offer_extra_tools \
  tests/test_coworker.py::test_agent_replan_activity_preserves_planner_retryability \
  tests/test_coworker.py::test_late_v3_planner_response_cannot_record_decision_or_memory_after_cancel
```

All seven recovered reports were concatenated without filtering any testcase
before running the seven compatibility gates. The two dedicated gates read
the original 33-case GREEN report. Every gate exited 0.

```bash
"$TASK_PYTHON" - <<'PY'
import os
from pathlib import Path
from xml.etree import ElementTree as ET
evidence = Path(os.environ["TASK_EVIDENCE"])
combined = ET.Element("testsuites")
for group in ("v3-recovery", "temporal", "replay", "postgres",
              "automations", "v3-finality", "planner"):
    report = ET.parse(evidence / f"compatibility-green-{group}.xml").getroot()
    for suite in report.findall("testsuite"):
        combined.append(suite)
ET.ElementTree(combined).write(
    evidence / "compatibility-green.xml", encoding="utf-8", xml_declaration=True,
)
PY
for TASK_MODULE in tests.test_goal_planner_budget_postgres tests.test_personal_goals; do
  "$TASK_PYTHON" -m scripts.mandatory_test_gate "$TASK_EVIDENCE/green.xml" \
    --required-module "$TASK_MODULE"
done
for TASK_MODULE in \
  tests.test_agent_v3_decision_recovery tests.test_coworker_temporal \
  tests.test_temporal_history_replay tests.test_coworker_postgres \
  tests.test_automations tests.test_agent_v3_terminal_finality tests.test_coworker; do
  "$TASK_PYTHON" -m scripts.mandatory_test_gate "$TASK_EVIDENCE/compatibility-green.xml" \
    --required-module "$TASK_MODULE"
done
```

Local `green-summary.json`, `compatibility-recovery.json`,
`mandatory-gates.json`, `versions.json` and `FINAL_SUMMARY.json` retain the
counts, commands, versions and content hashes. The legacy history fixture
manifest and its two JSON histories are under the local `histories/`
directory. Published-head CI receipts belong in the PR after publication.

## Completion evidence

Local validation used locked Python 3.12.16, pytest 8.4.2, SQLAlchemy 2.0.52,
psycopg 3.3.5, Temporal SDK 1.32.0 and an owned disposable PostgreSQL 18.7
cluster. The cached Temporal test server supplied real local engine tests;
providers and exported legacy success/error histories remain synthetic
compatibility fixtures.

| Local check | Passed | Skipped / failed / errored |
| --- | ---: | ---: |
| New PostgreSQL goal-budget regressions | 22 | 0 |
| Existing personal-goal contracts | 11 | 0 |
| Runtime v3 decision recovery | 47 | 0 |
| Real Temporal worker and schedule contracts | 36 | 0 |
| Legacy Temporal history replay | 5 | 0 |
| PostgreSQL shared reservation/capacity contracts | 5 | 0 |
| Automation contracts | 79 | 0 |
| Runtime v3 terminal finality | 15 | 0 |
| Selected existing planner/cancellation contracts | 6 | 0 |

All 226 distinct selected cases passed. Nine required-module JUnit gates
passed: two against the 33-case dedicated report and seven against the
193-case compatibility report. The compatibility report combines seven
module-sized pytest processes. The first combined attempt exhausted the
workspace filesystem (158 passes, two failures, 33 setup errors); its log and
XML were retained. The unchanged source passed the recovered runs using
owned temporary storage. The owned PostgreSQL cluster was stopped cleanly
and the temporary fixture redirection removed. No production workaround was
introduced for the local storage limit.

The new module is explicitly included in the existing PostgreSQL 18
qualification command and its mandatory zero-skip module loop. Independent
read-only agent review found no blocking lock-order or compatibility issue;
this does not substitute for a maintainer's GitHub approval.

| Level | Status |
| --- | --- |
| Implemented | Reservation enforcement, remaining-budget hint and aligned goal-writer locks |
| Repository-verified | Local RED/GREEN complete; exact published-head CI pending |
| Staging-verified | Blocked on the approved matching API, schema and persistent worker |
| Production-qualified | Not claimed |
| Activated | No |

Read-only staging inventory at 6 December 2026 01:23 Asia/Dhaka still showed
PostgreSQL 17.11 at schema `0070`, zero accounts/runs/workers and private
objects, and the November API deployment without a persistent worker.
Natural schedule and live provider qualification remain `BLOCKED_OPERATOR`.
Fresh published-head CI and an independent maintainer's approval remain
separate gates before merge.

