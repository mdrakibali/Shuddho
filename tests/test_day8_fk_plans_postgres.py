"""Exercise real EXPLAIN on a fresh migrated disposable database.

The small synthetic seed is a collector smoke test, not a representative load.
"""
import json
import os
from datetime import timedelta
from uuid import uuid4

import pytest

pytest.importorskip("sqlalchemy")
pytest.importorskip("psycopg")
pytest.importorskip("alembic")
pytestmark = [
    pytest.mark.coworker_integration,
    pytest.mark.skipif(
        not os.getenv("SHUDDHO_TEST_POSTGRES_URL"),
        reason="Requires disposable PostgreSQL CI service",
    ),
]

from sqlalchemy import text

from scripts.day8_fk_plan_evidence import FINDINGS, collect, connection_parameters
from services.coworker.auth import Principal
from services.coworker.config import Settings
from services.coworker.conversation_repository import ConversationRepository
from services.coworker.conversation_schemas import ConversationCreate, MessageCreate
from services.coworker.database import session_factory
from services.coworker.migrate import upgrade
from services.coworker.models import BrowserPushDelivery, BrowserPushSubscription, Notification, Project, ProjectResource, utcnow
from services.coworker.notification_repository import NotificationRepository
from services.coworker.repository import Repository
from services.coworker.schemas import TaskCreate
from test_day2_dual_0071_postgres import _disposable_database


def test_fk_plans_use_real_explain_and_preserve_unmeasured_findings(record_property):
    # Reject a remote or non-test database before invoking the existing
    # isolated database fixture (which creates/drops only a random child DB).
    connection_parameters(os.environ["SHUDDHO_TEST_POSTGRES_URL"])
    with _disposable_database() as url:
        upgrade(url)
        settings = Settings(
            database_url=url,
            auth_issuer="https://identity.example.test/auth/v1",
            environment="development",
            storage_backend="local",
            conversations_enabled=True,
        )
        repository = Repository(session_factory(url), settings)
        conversations = ConversationRepository(repository.sessions, settings)
        synthetic_values = []
        synthetic_resources = []
        try:
            for _ in range(2):
                subject = "day8-fk-synthetic-" + uuid4().hex
                owner = repository.ensure_account(
                    Principal(settings.auth_issuer, subject, 9999999999)
                )["account_id"]
                synthetic_values.extend((subject, owner))
                conversation, _ = conversations.create(owner, ConversationCreate(title="Synthetic conversation"), str(uuid4()))
                synthetic_values.append(conversation["id"])
                synthetic_resources.append((owner, conversation["id"]))
                for _ in range(25):
                    message, _ = conversations.append_message(owner, conversation["id"], MessageCreate(
                        text="Synthetic conversation marker", client_request_key=str(uuid4()),
                    ))
                    synthetic_values.append(message["id"])
                synthetic_values.append("Synthetic conversation marker")
                for _ in range(2):
                    task, _created = repository.create_task(
                        owner, TaskCreate(instruction="Synthetic FK smoke fixture", notes="No real data"),
                        str(uuid4()),
                    )
                    synthetic_values.append(task["id"])
            with repository.sessions.begin() as db:
                synthetic_values.extend(db.scalars(text("SELECT id FROM cw_workspaces")).all())
                # Synthetic task-linked run IDs exercise current-run exclusion.
                db.execute(text("UPDATE shuddho_coworker.cw_tasks SET agent_run_id = id, state = 'completed'"))
                db.execute(text("ANALYZE shuddho_coworker.cw_tasks"))
                db.execute(text("ANALYZE shuddho_coworker.cw_conversations"))
                now = utcnow()
                for owner, conversation_id in synthetic_resources:
                    project_id = str(uuid4())
                    db.add(Project(
                        id=project_id, owner_id=owner, idempotency_key="day8-fk-project-" + uuid4().hex,
                        fingerprint=uuid4().hex + uuid4().hex, name="Synthetic project",
                        description="", revision=1, deleted=False, created_at=now, updated_at=now,
                    ))
                    db.flush()
                    db.add(ProjectResource(
                        project_id=project_id, owner_id=owner,
                        resource_type="conversation", resource_id=conversation_id,
                    ))
                    workspace_id = db.scalar(text(
                        "SELECT id FROM shuddho_coworker.cw_workspaces WHERE owner_id = :owner_id"
                    ), {"owner_id": owner})
                    assert workspace_id is not None
                    subscription_id = str(uuid4())
                    endpoint_hash = uuid4().hex + uuid4().hex
                    db.add(BrowserPushSubscription(
                        id=subscription_id, owner_id=owner, endpoint_hash=endpoint_hash,
                        subscription_ciphertext="synthetic-push-ciphertext", expires_at=None,
                        active=True, created_at=now, updated_at=now,
                    ))
                    for attempts, lease_until in (
                        (0, None),
                        (NotificationRepository.BROWSER_PUSH_MAX_ATTEMPTS, None),
                        (0, now + timedelta(days=1)),
                    ):
                        notification_id, delivery_id = str(uuid4()), str(uuid4())
                        db.add(Notification(
                            id=notification_id, owner_id=owner, workspace_id=workspace_id,
                            automation_id=None, occurrence_id=None, source_kind=None, source_id=None,
                            kind="automation_update", title="Synthetic push notification marker",
                            message="Synthetic push body marker", state="delivered",
                            visible_at=now, expires_at=now + timedelta(days=1), read_at=None, created_at=now,
                        ))
                        db.flush()  # Persist the notification parent before its delivery FK.
                        db.add(BrowserPushDelivery(
                            id=delivery_id, owner_id=owner, notification_id=notification_id,
                            subscription_id=subscription_id, state="pending", lease_until=lease_until,
                            attempts=attempts, created_at=now,
                        ))
                        synthetic_values.extend((
                            notification_id, delivery_id, "Synthetic push notification marker",
                            "Synthetic push body marker",
                        ))
                    synthetic_values.extend((project_id, subscription_id, endpoint_hash, "synthetic-push-ciphertext"))
                db.flush()
                db.execute(text("ANALYZE shuddho_coworker.cw_conversation_messages"))
                db.execute(text("ANALYZE shuddho_coworker.cw_project_resources"))
                db.execute(text("ANALYZE shuddho_coworker.cw_browser_push_deliveries"))
                db.execute(text("ANALYZE shuddho_coworker.cw_browser_push_subscriptions"))
                db.execute(text("ANALYZE shuddho_coworker.cw_notifications"))
                db.execute(text("ANALYZE shuddho_coworker.cw_accounts"))
        finally:
            repository.sessions.kw["bind"].dispose()

        report = collect(url, application_workload=True, conversation_workload=True, project_push_workload=True)
        encoded = json.dumps(report, sort_keys=True, allow_nan=False)
        record_property("day8_fk_plan_evidence", encoded)
        assert report["finding_count"] == 32
        assert {(row["table"], row["constraint"]) for row in report["findings"]} == set(FINDINGS)
        assert report["index_changes_authorized"] is False
        assert not any(value in encoded for value in synthetic_values)
        assert not any(row["status"] in {"unavailable_query_error", "unavailable_invalid_plan"} for row in report["findings"])
        tasks = next(row for row in report["findings"] if row["table"] == "cw_tasks")
        assert tasks["status"] == "measured"
        assert tasks["columns"] == ["workspace_id"]
        assert tasks["measurement"]["actual_rows"] == 2
        assert report["measured_count"] >= 1
        workload = report["task_context_workload"]
        assert workload["status"] == "measured"
        assert workload["repeat_count"] == len(workload["measurements"]) == 3
        assert all(row["actual_rows"] == 1 for row in workload["measurements"])
        conversation_workload = report["conversation_workload"]
        assert conversation_workload["status"] == "measured"
        assert conversation_workload["repeat_count"] == 12
        for name, expected in {"first_page": 25, "late_page": 10, "exhausted_page": 0, "reply_history": 13}.items():
            case = conversation_workload["cases"][name]
            assert case["repeat_count"] == len(case["measurements"]) == 3
            assert all(row["actual_rows"] == expected for row in case["measurements"])
        project_push = report["project_push_workload"]
        assert project_push["status"] == "measured"
        assert project_push["repeat_count"] == 6
        assert project_push["browser_push_locking_clause_measured"] is False
        project_links = project_push["cases"]["project_resource_links"]
        assert project_links["repeat_count"] == len(project_links["measurements"]) == 3
        assert all(row["actual_rows"] == 1 for row in project_links["measurements"])
        pending = project_push["cases"]["browser_push_pending_candidates"]
        assert pending["repeat_count"] == len(pending["measurements"]) == 3
        assert all(row["actual_rows"] == 2 for row in pending["measurements"])
        unavailable = [row for row in report["findings"] if row["status"] != "measured"]
        assert unavailable  # Most fixture tables intentionally contain no rows.
        assert all("measurement" not in row for row in unavailable)


def test_fk_fanout_workload_samples_low_median_high_on_disposable_database(record_property):
    connection_parameters(os.environ["SHUDDHO_TEST_POSTGRES_URL"])
    with _disposable_database() as url:
        upgrade(url)
        settings = Settings(
            database_url=url,
            auth_issuer="https://identity.example.test/auth/v1",
            environment="development",
            storage_backend="local",
        )
        repository = Repository(session_factory(url), settings)
        synthetic_values = []
        try:
            for task_count in (1, 2, 3):
                subject = "day8-fanout-synthetic-" + uuid4().hex
                owner = repository.ensure_account(
                    Principal(settings.auth_issuer, subject, 9999999999)
                )["account_id"]
                synthetic_values.extend((subject, owner))
                for _ in range(task_count):
                    task, _created = repository.create_task(
                        owner,
                        TaskCreate(instruction="Synthetic FK fan-out fixture", notes="No real data"),
                        str(uuid4()),
                    )
                    synthetic_values.append(task["id"])
                    with repository.sessions.begin() as db:
                        db.execute(text(
                            "UPDATE shuddho_coworker.cw_tasks SET state = 'completed' WHERE id = :task_id"
                        ), {"task_id": task["id"]})
            with repository.sessions.begin() as db:
                synthetic_values.extend(db.scalars(text(
                    "SELECT id FROM shuddho_coworker.cw_workspaces"
                )).all())
                db.execute(text("ANALYZE shuddho_coworker.cw_tasks"))
        finally:
            repository.sessions.kw["bind"].dispose()

        report = collect(url, fanout_workload=True)
        encoded = json.dumps(report, sort_keys=True, allow_nan=False)
        record_property("day8_fk_fanout_evidence", encoded)
        fanout = report["fk_fanout_workload"]
        task_finding = next(
            row for row in fanout["findings"]
            if row["table"] == "cw_tasks" and row["constraint"] == "cw_tasks_workspace_id_fkey"
        )
        assert task_finding["status"] == "measured"
        assert task_finding["distinct_key_count"] == 3
        assert task_finding["nonnull_child_rows"] == 6
        assert [task_finding["samples"][name]["child_rows"] for name in ("low", "median", "high")] == [1, 2, 3]
        for name in ("low", "median", "high"):
            sample = task_finding["samples"][name]
            assert sample["repeat_count"] == 3
            assert [row["actual_rows"] for row in sample["measurements"]] == [sample["child_rows"]] * 3
        assert fanout["representative_workload_confirmed"] is False
        assert fanout["write_cost_measured"] is False
        assert fanout["lock_cost_measured"] is False
        assert report["index_changes_authorized"] is False
        assert fanout["status"] == "incomplete"  # Other FK findings have no seeded keys.
        assert not any(value in encoded for value in synthetic_values)


def test_fk_fanout_ties_select_three_distinct_child_keys(record_property):
    connection_parameters(os.environ["SHUDDHO_TEST_POSTGRES_URL"])
    with _disposable_database() as url:
        upgrade(url)
        settings = Settings(
            database_url=url,
            auth_issuer="https://identity.example.test/auth/v1",
            environment="development",
            storage_backend="local",
        )
        repository = Repository(session_factory(url), settings)
        synthetic_values = []
        try:
            for _ in range(3):
                subject = "day8-fanout-tie-synthetic-" + uuid4().hex
                owner = repository.ensure_account(
                    Principal(settings.auth_issuer, subject, 9999999999)
                )["account_id"]
                synthetic_values.extend((subject, owner))
                for _ in range(2):
                    task, _created = repository.create_task(
                        owner,
                        TaskCreate(instruction="Synthetic tied FK fan-out fixture", notes="No real data"),
                        str(uuid4()),
                    )
                    synthetic_values.append(task["id"])
                    with repository.sessions.begin() as db:
                        db.execute(text(
                            "UPDATE shuddho_coworker.cw_tasks SET state = 'completed' WHERE id = :task_id"
                        ), {"task_id": task["id"]})
            with repository.sessions.begin() as db:
                synthetic_values.extend(db.scalars(text(
                    "SELECT id FROM shuddho_coworker.cw_workspaces"
                )).all())
                db.execute(text("ANALYZE shuddho_coworker.cw_tasks"))
        finally:
            repository.sessions.kw["bind"].dispose()

        report = collect(url, fanout_workload=True)
        encoded = json.dumps(report, sort_keys=True, allow_nan=False)
        record_property("day8_fk_fanout_tie_evidence", encoded)
        fanout = report["fk_fanout_workload"]
        task_finding = next(
            row for row in fanout["findings"]
            if row["table"] == "cw_tasks" and row["constraint"] == "cw_tasks_workspace_id_fkey"
        )
        assert task_finding["status"] == "measured"
        assert task_finding["distinct_key_count"] == 3
        assert task_finding["nonnull_child_rows"] == 6
        assert [task_finding["samples"][name]["child_rows"] for name in ("low", "median", "high")] == [2, 2, 2]
        assert all(task_finding["samples"][name]["repeat_count"] == 3 for name in ("low", "median", "high"))
        assert fanout["representative_workload_confirmed"] is False
        assert report["index_changes_authorized"] is False
        assert fanout["status"] == "incomplete"
        assert not any(value in encoded for value in synthetic_values)
