"""Goal planner-budget accounting and PostgreSQL lock-order regressions.

The optional goal cap bounds cumulative planner reservations across every
owner+goal linked AgentRun. No test calls an external model or provider.
"""
from __future__ import annotations

import asyncio
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Barrier, Event, local
from uuid import uuid4

import pytest

pytest.importorskip("sqlalchemy")
pytest.importorskip("temporalio")
pytestmark = [
    pytest.mark.coworker_integration,
    pytest.mark.skipif(
        not os.getenv("SHUDDHO_TEST_POSTGRES_URL"),
        reason="Dedicated PostgreSQL test database required",
    ),
]

from sqlalchemy import delete, event, func, select

from services.coworker.agent_runtime import AgentRuntime
from services.coworker.agent_schemas import AgentRunCreate
from services.coworker.auth import Principal
from services.coworker.config import Settings
from services.coworker.container import Container
from services.coworker.database import session_factory
from services.coworker.errors import CoworkerError
from services.coworker.goal_schemas import GoalCreate, GoalPatch
from services.coworker.migrate import upgrade
from services.coworker.models import AgentRun, DailyUsage, PersonalGoal, ProviderLease
from tests.test_agent_v3_decision_recovery import Planner
from tests.transaction_process_harness import require_disposable_database


@pytest.fixture(scope="session")
def database_url():
    url = os.environ["SHUDDHO_TEST_POSTGRES_URL"]
    preflight = session_factory(url)
    try:
        require_disposable_database(preflight, postgres_required=True)
    finally:
        preflight.kw["bind"].dispose()
    upgrade(url)
    return url


@pytest.fixture
def fixture(database_url, tmp_path):
    settings = Settings(
        database_url=database_url,
        auth_issuer="https://identity.example.test/auth/v1",
        environment="development",
        storage_backend="local",
        local_storage_path=tmp_path / "objects",
        personal_goals_enabled=True,
        agent_runtime_enabled=True,
        agent_runtime_v3_enabled=True,
        intelligent_planner_enabled=True,
        agent_memory_enabled=True,
        context_retrieval_enabled=True,
        work_services_enabled=True,
        max_active_agent_runs=8,
        provider_max_concurrent_per_workspace=8,
    )
    settings.validate()
    value = Container.create(settings)
    owner = value.repository.ensure_account(
        Principal(settings.auth_issuer, str(uuid4()), 4102444800)
    )["account_id"]
    yield value, owner
    with value.repository.sessions.begin() as db:
        db.execute(delete(ProviderLease).where(ProviderLease.owner_id == owner))
    value.repository.sessions.kw["bind"].dispose()


def new_goal(fixture, cap=10, *, runtime=3):
    value, owner = fixture
    value.agent.settings = replace(
        value.settings, agent_runtime_v3_enabled=runtime == 3,
        intelligent_planner_enabled=runtime == 3,
    )
    goal, _ = value.goals.create(
        owner,
        GoalCreate(
            objective="Draft a concise weekly update.",
            budget={"max_runs": 8, "max_planner_tokens": cap},
        ),
        "budget-goal-" + uuid4().hex,
    )
    return goal


def new_run(fixture, goal, *, key=None):
    value, owner = fixture
    return value.agent.create(
        owner, AgentRunCreate(goal=goal["objective"], output_language="en"),
        key or "budget-run-" + uuid4().hex,
        persistent_goal_id=goal["id"],
        persistent_goal_revision=goal["revision"],
    )


def reject_budget(value, run_id, amount):
    with pytest.raises(CoworkerError) as caught:
        value.agent.reserve_planner(run_id, amount)
    assert caught.value.code == "goal_planner_budget"


def used(fixture, goal):
    value, owner = fixture
    with value.repository.sessions() as db:
        return db.scalar(select(func.coalesce(func.sum(AgentRun.planner_tokens), 0)).where(
            AgentRun.owner_id == owner, AgentRun.goal_id == goal["id"],
        ))


@pytest.mark.parametrize("runtime", [1, 3])
def test_accepted_goal_cap_rejects_single_over_budget_reservation(fixture, runtime):
    value, owner = fixture
    goal = new_goal(fixture, 1, runtime=runtime)
    run, _ = new_run(fixture, goal)
    reject_budget(value, run["id"], 2)
    with value.repository.sessions() as db:
        saved = db.get(AgentRun, run["id"])
        assert (saved.planner_calls, saved.planner_tokens) == (0, 0)
        assert not db.scalars(select(ProviderLease).where(ProviderLease.owner_id == owner)).all()
        daily = db.scalars(select(DailyUsage).where(DailyUsage.owner_id == owner)).all()
        assert sum(row.allocated_tokens for row in daily) == 0


def test_goal_cap_is_shared_by_two_distinct_runs(fixture):
    value, _ = fixture
    goal = new_goal(fixture)
    first, _ = new_run(fixture, goal)
    second, _ = new_run(fixture, goal)
    value.agent.reserve_planner(first["id"], 6)
    reject_budget(value, second["id"], 5)
    assert used(fixture, goal) == 6


def test_two_reservations_exactly_at_goal_cap_succeed(fixture):
    value, _ = fixture
    goal = new_goal(fixture)
    first, _ = new_run(fixture, goal)
    second, _ = new_run(fixture, goal)
    value.agent.reserve_planner(first["id"], 4)
    value.agent.reserve_planner(second["id"], 6)
    assert used(fixture, goal) == 10


@pytest.mark.parametrize("settlement", ["known", "unknown", "release", "cancel"])
def test_settlement_release_or_cancel_cannot_refund_goal_reservations(fixture, settlement):
    value, owner = fixture
    goal = new_goal(fixture)
    first, _ = new_run(fixture, goal)
    second, _ = new_run(fixture, goal)
    reservation = value.agent.reserve_planner(first["id"], 6)
    if settlement == "known":
        value.agent.settle_planner_capacity(first["id"], reservation["call"], 1)
        value.agent.settle_planner_capacity(first["id"], reservation["call"], 1)
    elif settlement == "unknown":
        value.agent.settle_planner_capacity(first["id"], reservation["call"], None)
    elif settlement == "release":
        value.agent.release_planner_capacity(first["id"], reservation["call"])
    else:
        value.agent.cancel(owner, first["id"])
        value.agent.release_planner_capacity(first["id"], reservation["call"])
    with value.repository.sessions() as db:
        saved = db.get(AgentRun, first["id"])
        assert saved.planner_tokens == 6
        assert saved.planner_actual_tokens == (1 if settlement == "known" else 0)
        assert not db.scalars(select(ProviderLease).where(ProviderLease.resource_id == first["id"])).all()
    reject_budget(value, second["id"], 5)
    assert used(fixture, goal) == 6


def test_idempotent_run_replay_never_double_charges_goal(fixture):
    value, _ = fixture
    goal = new_goal(fixture)
    key = "replayed-run-" + uuid4().hex
    first, created = new_run(fixture, goal, key=key)
    assert created
    value.agent.reserve_planner(first["id"], 4)
    replay, created = new_run(fixture, goal, key=key)
    assert not created and replay["id"] == first["id"]
    second, _ = new_run(fixture, goal)
    value.agent.reserve_planner(second["id"], 6)
    assert used(fixture, goal) == 10


def test_committed_v3_activity_replay_preserves_goal_charge(fixture):
    value, _ = fixture
    cap = value.settings.agent_v3_planner_token_budget // value.settings.max_agent_v3_planner_calls
    goal = new_goal(fixture, cap)
    first, _ = new_run(fixture, goal)
    planner = Planner("needs_input")
    runtime = AgentRuntime(value, None, planner=planner)
    key = "goal-budget-logical-decision"
    result = asyncio.run(runtime.decide_v3(first["id"], activity_key=key))
    assert asyncio.run(runtime.decide_v3(first["id"], activity_key=key)) == result
    assert planner.calls == 1 and used(fixture, goal) == cap
    second, _ = new_run(fixture, goal)
    reject_budget(value, second["id"], 1)


@pytest.mark.parametrize("legacy_budget", [
    {"max_runs": 8, "max_planner_tokens": None},
    {"max_runs": 8},
    None,
])
def test_legacy_null_or_missing_goal_token_cap_keeps_existing_limits(fixture, legacy_budget):
    value, _ = fixture
    goal = new_goal(fixture, None)
    first, _ = new_run(fixture, goal)
    second, _ = new_run(fixture, goal)
    with value.repository.sessions.begin() as db:
        db.get(PersonalGoal, goal["id"]).budget = legacy_budget
    value.agent.reserve_planner(first["id"], 4)
    value.agent.reserve_planner(second["id"], 6)
    assert used(fixture, goal) == 10


def test_unrelated_goal_usage_does_not_consume_this_goal_cap(fixture):
    value, _ = fixture
    goal = new_goal(fixture)
    other_goal = new_goal(fixture)
    first, _ = new_run(fixture, goal)
    second, _ = new_run(fixture, other_goal)
    value.agent.reserve_planner(first["id"], 10)
    value.agent.reserve_planner(second["id"], 1)
    assert used(fixture, other_goal) == 1


def test_standalone_run_has_no_implicit_goal_cap(fixture):
    value, owner = fixture
    run, _ = value.agent.create(
        owner, AgentRunCreate(goal="Draft a concise weekly update.", output_language="en"),
        "standalone-" + uuid4().hex,
    )
    value.agent.reserve_planner(run["id"], 11)


def test_later_goal_revision_does_not_reset_cumulative_reservations(fixture):
    value, owner = fixture
    goal = new_goal(fixture)
    first, _ = new_run(fixture, goal)
    value.agent.reserve_planner(first["id"], 6)
    revised = value.goals.update(owner, goal["id"], GoalPatch(
        expected_revision=1, objective="Draft a revised concise weekly update.",
    ))
    second, _ = new_run(fixture, revised)
    reject_budget(value, second["id"], 5)


def test_lowered_goal_cap_blocks_future_reservations_without_rewriting_history(fixture):
    value, owner = fixture
    goal = new_goal(fixture)
    first, _ = new_run(fixture, goal)
    second, _ = new_run(fixture, goal)
    value.agent.reserve_planner(first["id"], 6)
    value.goals.update(owner, goal["id"], GoalPatch(
        expected_revision=1, budget={"max_runs": 8, "max_planner_tokens": 5},
    ))
    reject_budget(value, second["id"], 1)
    assert used(fixture, goal) == 6


def test_explicitly_raised_goal_cap_allows_future_reservation(fixture):
    value, owner = fixture
    goal = new_goal(fixture)
    first, _ = new_run(fixture, goal)
    second, _ = new_run(fixture, goal)
    value.agent.reserve_planner(first["id"], 6)
    value.goals.update(owner, goal["id"], GoalPatch(
        expected_revision=1, budget={"max_runs": 8, "max_planner_tokens": 12},
    ))
    value.agent.reserve_planner(second["id"], 6)
    assert used(fixture, goal) == 12


def test_remaining_budget_hint_uses_remaining_goal_cap(fixture):
    value, _ = fixture
    goal = new_goal(fixture)
    first, _ = new_run(fixture, goal)
    second, _ = new_run(fixture, goal)
    value.agent.reserve_planner(first["id"], 6)
    assert value.agent.v3_remaining_budget(second["id"])["planner_tokens_remaining"] == 4


def test_two_concurrent_runs_cannot_overreserve_shared_goal_cap(fixture):
    value, _ = fixture
    goal = new_goal(fixture)
    runs = [new_run(fixture, goal)[0] for _ in range(2)]
    barrier = Barrier(2)
    def reserve(run):
        barrier.wait(timeout=5)
        try:
            value.agent.reserve_planner(run["id"], 6)
            return "accepted"
        except CoworkerError as error:
            return error.code
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(reserve, runs))
    assert sorted(results) == ["accepted", "goal_planner_budget"]
    assert used(fixture, goal) == 6


@pytest.mark.parametrize("operation", ["reservation", "admission"])
def test_goal_budget_edit_overlap_does_not_deadlock_owner_goal_locks(fixture, operation):
    value, owner = fixture
    goal = new_goal(fixture)
    run, _ = new_run(fixture, goal)
    engine = value.repository.sessions.kw["bind"]
    actor = local()
    goal_locked, allow_edit, account_attempted, account_acquired = (Event() for _ in range(4))

    def before(_conn, _cursor, statement, _parameters, _context, _many):
        sql = statement.upper()
        if (getattr(actor, "name", None) == "contender"
                and "CW_ACCOUNTS" in sql and "FOR " in sql):
            account_attempted.set()

    def after(_conn, _cursor, statement, _parameters, _context, _many):
        sql = statement.upper()
        if (getattr(actor, "name", None) == "editor"
                and "CW_PERSONAL_GOALS" in sql and "FOR UPDATE" in sql
                and not goal_locked.is_set()):
            goal_locked.set()
            assert allow_edit.wait(4), "Test did not release the goal editor"
        if (getattr(actor, "name", None) == "contender"
                and "CW_ACCOUNTS" in sql and "FOR " in sql):
            account_acquired.set()

    def edit():
        actor.name = "editor"
        return value.goals.update(owner, goal["id"], GoalPatch(
            expected_revision=1, budget={"max_runs": 8, "max_planner_tokens": 20},
        ))

    def contend():
        actor.name = "contender"
        if operation == "reservation":
            return value.agent.reserve_planner(run["id"], 2)
        try:
            return new_run(fixture, goal)
        except CoworkerError as error:
            assert error.code == "goal_revision_conflict"
            return error.code

    event.listen(engine, "before_cursor_execute", before)
    event.listen(engine, "after_cursor_execute", after)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            editor = pool.submit(edit)
            assert goal_locked.wait(5)
            contender = pool.submit(contend)
            assert account_attempted.wait(5)
            # In an aligned implementation the editor already owns Account, so
            # this is bounded waiting, not a prerequisite for releasing it.
            account_acquired.wait(0.25)
            allow_edit.set()
            assert editor.result(timeout=8)["revision"] == 2
            contender.result(timeout=8)
    finally:
        allow_edit.set()
        event.remove(engine, "before_cursor_execute", before)
        event.remove(engine, "after_cursor_execute", after)

