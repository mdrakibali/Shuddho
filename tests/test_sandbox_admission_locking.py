"""Owner capacity is shared by every sandbox admission path.

SQLite does not implement FOR UPDATE. The boundary guard checks the intended
serialization before a real capacity read/insert; it is not live PostgreSQL
concurrency qualification.
"""
from dataclasses import replace
from uuid import uuid4

import pytest
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from test_coworker import signed_client
from test_agent_code_proposal_persistence import dispatch_ready, enable_reviewed_dispatch
from test_fly_github_repository import _enabled as enable_fly
from test_fly_repository_worker import container, migrated_template, repository, prepare
from services.coworker.errors import CoworkerError
from services.coworker.models import (
    Account, AgentCodeProposal, AgentCodeReview, AgentRun, FlyWorkspaceManifest, Project, ProjectResource,
    SandboxExecution, SandboxSession,
)
from services.coworker.sandbox_schemas import SandboxSessionCreate


def admission(repository, signed_client, path):
    container = repository["container"]
    if path == "repository":
        return lambda: prepare(repository)
    if path == "legacy":
        return lambda: container.sandbox.create(
            repository["owner"],
            SandboxSessionCreate(purpose="code_task", runtime="python311"),
            "owner-capacity-legacy",
        )
    # The full reviewed-dispatch fixture validates configuration. Supply every
    # Fly prerequisite; no provider call is made in these admission tests.
    container.settings = replace(container.settings, fly_code_generation_enabled=True,
                                 deepseek_api_key="test-only-fly-capacity-key")
    enable_fly(container)
    owner, run_id, proposal_id, proposal, *_ = dispatch_ready(container, signed_client)
    enable_reviewed_dispatch(container)
    return lambda: container.sandbox.dispatch_reviewed_proposal(
        owner, run_id, proposal_id, proposal.review_sha256(),
    )


@pytest.mark.parametrize("path", ["legacy", "repository", "reviewed"])
def test_all_admissions_serialize_owner_before_capacity_and_avoid_worker_locks(
    repository, signed_client, path,
):
    create = admission(repository, signed_client, path)
    locks = {}
    capacity_reads = []

    def require_owner_serialization(state):
        if not state.is_select:
            return
        statement = state.statement
        held = locks.setdefault(state.session, set())
        entities = {item.get("entity") for item in statement.column_descriptions}
        if getattr(statement, "_for_update_arg", None) is not None:
            if Account in entities:
                if path == "reviewed":
                    # reserve_planner already locks Run -> Account. Dispatch
                    # must preserve that order while sharing the same cap.
                    assert held == {AgentRun}, "Reviewed dispatch must preserve planner Run -> Account order"
                else:
                    assert not held, "Owner capacity must be locked before other admission rows"
                held.add(Account)
            elif AgentRun in entities:
                assert AgentRun in held or Account not in held, "Dispatch waits on Run while holding Account"
                held.add(AgentRun)
            elif entities.intersection({Project, FlyWorkspaceManifest, AgentCodeProposal, AgentCodeReview}):
                assert Account in held, "Admission locks a resource before serializing owner capacity"
                held.update(entities)
            elif entities.intersection({SandboxSession, SandboxExecution}):
                assert Account not in held, "Admission waits on a worker row while holding Account"
                held.update(entities)
        tables = {getattr(table, "name", None) for table in statement.get_final_froms()}
        counts = any(getattr(column, "name", None) == "count" for column in statement.selected_columns)
        if counts and SandboxSession.__tablename__ in tables:
            assert Account in held, "Capacity count occurs without owner serialization"
            capacity_reads.append(state.session)

    event.listen(Session, "do_orm_execute", require_owner_serialization)
    try:
        create()
    finally:
        event.remove(Session, "do_orm_execute", require_owner_serialization)

    assert len(capacity_reads) == 1
    with repository["container"].repository.sessions() as db:
        sessions = db.scalars(select(SandboxSession)).all()
        assert len(sessions) == 1
        assert sessions[0].owner_id == repository["owner"]


@pytest.mark.parametrize("first,second", [
    ("legacy", "repository"), ("repository", "legacy"),
    ("reviewed", "repository"), ("repository", "reviewed"),
])
def test_owner_capacity_is_shared_between_legacy_reviewed_and_repository_admissions(
    repository, signed_client, first, second,
):
    create_first = admission(repository, signed_client, first)
    create_second = admission(repository, signed_client, second)
    container = repository["container"]
    container.sandbox.settings = replace(container.sandbox.settings, max_active_sandbox_sessions=1)

    create_first()
    with pytest.raises(CoworkerError) as denied:
        create_second()
    assert denied.value.code == "sandbox_session_limit"
    # The existing request remains replayable even when the shared cap is full.
    create_first()
    with container.repository.sessions() as db:
        assert len(db.scalars(select(SandboxSession)).all()) == 1


def test_repository_capacity_is_shared_across_projects(repository):
    container = repository["container"]
    other_project = str(uuid4())
    with container.repository.sessions.begin() as db:
        db.add(Project(id=other_project, owner_id=repository["owner"],
                       idempotency_key=str(uuid4()), fingerprint="f" * 64, name="Other project"))
        db.flush()
        for item in repository["entries"]:
            db.add(ProjectResource(project_id=other_project, owner_id=repository["owner"],
                resource_type="document", resource_id=item["document_id"]))
        db.add(FlyWorkspaceManifest(id=str(uuid4()), owner_id=repository["owner"],
            project_id=other_project, revision=1, repository="owner/repo", branch="main",
            commit_sha="a" * 40, files=repository["entries"], sha256=repository["digest"]))
    container.sandbox.settings = replace(container.sandbox.settings, max_active_sandbox_sessions=1)
    prepare(repository)
    with pytest.raises(CoworkerError) as denied:
        prepare({**repository, "project_id": other_project})
    assert denied.value.code == "sandbox_session_limit"
    with container.repository.sessions() as db:
        assert len(db.scalars(select(SandboxSession)).all()) == 1


def test_closed_reviewed_run_is_rejected_before_waiting_on_account_erasure(repository, signed_client):
    create = admission(repository, signed_client, "reviewed")
    with repository["container"].repository.sessions.begin() as db:
        run = db.scalar(select(AgentRun))
        run.state = "completed"
    account_locks = []
    def observe_lock(state):
        if state.is_select and getattr(state.statement, "_for_update_arg", None) is not None:
            entities = {item.get("entity") for item in state.statement.column_descriptions}
            if Account in entities:
                account_locks.append(True)
    event.listen(Session, "do_orm_execute", observe_lock)
    try:
        with pytest.raises(CoworkerError) as denied:
            create()
        assert denied.value.code == "code_run_closed"
    finally:
        event.remove(Session, "do_orm_execute", observe_lock)
    assert account_locks == [], "A closed Run lock must not wait on an account erasure that is deleting it"
