"""Writing uses owned, immutable copies and the producing conversation's links."""
from dataclasses import replace
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
import hashlib
from threading import Barrier, Lock
from uuid import uuid4

import pytest

pytest.importorskip("sqlalchemy")
pytest.importorskip("temporalio")

from sqlalchemy import event, func, select

from test_coworker import account, container, new_task, signed_client
from services.coworker.conversation_schemas import ConversationCreate, MessageCreate
from services.coworker.models import (
    Account, AgentRun, Artifact, Conversation, ConversationMessage, Document,
    DocumentVersion, Project, ProjectResource, Task, utcnow,
)
from services.coworker.project_schemas import ProjectCreate, ProjectLink


def enable_writing(container):
    settings = replace(container.settings, conversations_enabled=True,
                       projects_enabled=True, agent_runtime_enabled=True,
                       work_services_enabled=True)
    container.settings = settings
    for service in (container.repository, container.projects, container.conversations,
                    container.conversation_dispatch, container.agent,
                    container.workspace_manifest):
        service.settings = settings


def produced_artifact(container, *, with_project=True):
    """Use real admission; only substitute the already-verified export bytes."""
    enable_writing(container)
    owner = account(container)
    chat, _ = container.conversations.create(owner, ConversationCreate(title="বাংলা project"), "writing-chat")
    project = None
    if with_project:
        project, _ = container.projects.create(owner, ProjectCreate(name="Writing project"), "writing-project")
        container.projects.link(owner, project["id"], ProjectLink(
            resource_type="conversation", resource_id=chat["id"], expected_revision=project["revision"],
        ))
    message, _ = container.conversations.append_message(owner, chat["id"], MessageCreate(
        text="Create a detailed document about the quarterly project", client_request_key="writing-message",
    ))
    admitted, _ = container.conversation_dispatch.dispatch(
        owner, chat["id"], message["id"], expected_sequence=1,
        project_id=project["id"] if project else None,
    )
    task = new_task(container, owner)
    body = "পরিকল্পনা: একই প্রকল্পে কাজ চালিয়ে যান।".encode("utf-8")
    artifact_id = str(uuid4())
    with container.repository.sessions.begin() as db:
        row = db.get(Task, task["id"])
        row.agent_run_id = admitted["run_id"]
        row.state = "completed"
        db.add(Artifact(id=artifact_id, owner_id=owner, task_id=row.id,
                        filename="project-draft.txt", content_type="text/plain", byte_size=len(body),
                        sha256=hashlib.sha256(body).hexdigest(), object_key=f"{owner}/outputs/{artifact_id}",
                        expires_at=utcnow() + timedelta(days=2)))
    container.storage.put(f"{owner}/outputs/{artifact_id}", body, "text/plain")
    return owner, chat, project, message, admitted, task, artifact_id, body


def test_upload_request_replay_reuses_document_version_and_storage_charge(container, signed_client):
    client, headers = signed_client
    body = "The saved editor version. বাংলা".encode()
    payload = {"filename": "draft-edited.txt", "byte_size": len(body), "sha256": hashlib.sha256(body).hexdigest()}
    auth = {**headers(), "Idempotency-Key": "writing-upload-request"}
    first = client.post("/api/v1/documents", headers=auth, json=payload)
    assert first.status_code == 201
    replay = client.post("/api/v1/documents", headers=auth, json=payload)
    assert replay.status_code in (200, 201)
    assert replay.json()["id"] == first.json()["id"]
    assert replay.json()["version_id"] == first.json()["version_id"]
    path = f'/api/v1/documents/{first.json()["id"]}/content'
    assert client.put(path, headers=headers(), content=body).status_code == 200
    completed = client.post("/api/v1/documents", headers=auth, json=payload)
    assert completed.json()["state"] == "uploaded"
    assert completed.json()["version_id"] == first.json()["version_id"]
    assert client.put(path, headers=headers(), content=body).status_code == 200
    assert client.get(path, headers=headers()).content == body
    owner = account(container)
    with container.repository.sessions() as db:
        assert db.scalar(select(func.count()).select_from(Document).where(Document.owner_id == owner)) == 1
        assert db.scalar(select(func.count()).select_from(DocumentVersion).where(DocumentVersion.owner_id == owner)) == 1
        assert db.get(Account, owner).storage_bytes == len(body)


def test_completed_upload_replay_rejects_different_bytes_and_preserves_the_exact_copy(container, signed_client):
    client, headers = signed_client
    body = b"original body"
    payload = {"filename": "draft.txt", "byte_size": len(body), "sha256": hashlib.sha256(body).hexdigest()}
    original = client.post("/api/v1/documents", headers={**headers(), "Idempotency-Key": "writing-content-replay"}, json=payload).json()
    path = f'/api/v1/documents/{original["id"]}/content'
    assert client.put(path, headers=headers(), content=body).status_code == 200
    replay = client.put(path, headers=headers(), content=b"different txt")
    assert replay.status_code == 409
    assert replay.json()["error"]["code"] == "upload_mismatch"
    assert client.get(path, headers=headers()).content == body


def test_unkeyed_uploads_remain_independent_and_invalid_keys_allocate_nothing(container, signed_client):
    client, headers = signed_client
    payload = {"filename": "draft.txt", "byte_size": 3, "sha256": hashlib.sha256(b"abc").hexdigest()}
    first = client.post("/api/v1/documents", headers=headers(), json=payload).json()
    second = client.post("/api/v1/documents", headers=headers(), json=payload).json()
    assert first["id"] != second["id"]
    for key in ["short", "a" * 129, "../bad-key"]:
        assert client.post("/api/v1/documents", headers={**headers(), "Idempotency-Key": key}, json=payload).status_code == 422
    with container.repository.sessions() as db:
        assert db.scalar(select(func.count()).select_from(Document)) == 2


@pytest.mark.parametrize("different", [False, True])
def test_concurrent_sqlite_upload_requests_recover_only_the_identical_key_binding(container, signed_client, different):
    client, headers = signed_client
    owner = account(container)
    auth = {**headers(), "Idempotency-Key": "concurrent-writing-upload"}
    engine = container.repository.sessions.kw["bind"]
    barrier, lock = Barrier(2), Lock()
    reads = 0

    def align_first_lookup(connection, cursor, statement, parameters, context, executemany):
        nonlocal reads
        if statement.startswith("SELECT") and "FROM cw_documents" in statement and "WHERE cw_documents.id = " in statement:
            with lock:
                reads += 1
                wait = reads <= 2
            if wait:
                barrier.wait(timeout=10)

    def initialize(body):
        return client.post("/api/v1/documents", headers=auth, json={
            "filename": "racing-edit.txt", "byte_size": len(body), "sha256": hashlib.sha256(body).hexdigest(),
        })

    event.listen(engine, "after_cursor_execute", align_first_lookup)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(initialize, [b"original", b"changed contents" if different else b"original"]))
    finally:
        event.remove(engine, "after_cursor_execute", align_first_lookup)
    if different:
        assert sorted(item.status_code for item in results) == [201, 409]
        assert next(item for item in results if item.status_code == 409).json()["error"]["code"] == "idempotency_conflict"
    else:
        assert all(item.status_code == 201 for item in results)
        assert len({item.json()["id"] for item in results}) == 1
        assert len({item.json()["version_id"] for item in results}) == 1
    accepted = next(item.json() for item in results if item.status_code == 201)
    with container.repository.sessions() as db:
        assert db.scalar(select(func.count()).select_from(Document).where(Document.owner_id == owner)) == 1
        assert db.scalar(select(func.count()).select_from(DocumentVersion).where(DocumentVersion.owner_id == owner)) == 1
        assert db.get(Account, owner).storage_bytes == accepted["byte_size"]


@pytest.mark.parametrize("change", ["filename", "sha256", "byte_size", "deleted", "expired", "revoked"])
def test_upload_replay_rejects_changed_or_unavailable_binding(container, signed_client, change):
    client, headers = signed_client
    payload = {"filename": "draft.txt", "byte_size": 3, "sha256": hashlib.sha256(b"abc").hexdigest()}
    auth = {**headers(), "Idempotency-Key": "writing-upload-binding"}
    first = client.post("/api/v1/documents", headers=auth, json=payload).json()
    if change == "filename": payload["filename"] = "other.txt"
    elif change == "sha256": payload["sha256"] = "b" * 64
    elif change == "byte_size": payload["byte_size"] = 4
    else:
        with container.repository.sessions.begin() as db:
            if change == "deleted": db.get(Document, first["id"]).deleted = True
            elif change == "expired": db.get(DocumentVersion, first["version_id"]).expires_at = utcnow() - timedelta(seconds=1)
            else: db.get(DocumentVersion, first["version_id"]).state = "revoked"
    denied = client.post("/api/v1/documents", headers=auth, json=payload)
    assert denied.status_code == 409
    assert denied.json()["error"]["code"] == "idempotency_conflict"


def test_upload_idempotency_and_metadata_are_owner_scoped(container, signed_client):
    client, headers = signed_client
    payload = {"filename": "draft.txt", "byte_size": 3, "sha256": hashlib.sha256(b"abc").hexdigest()}
    first = client.post("/api/v1/documents", headers={**headers(), "Idempotency-Key": "same-upload-key"}, json=payload).json()
    second = client.post("/api/v1/documents", headers={**headers("bob"), "Idempotency-Key": "same-upload-key"}, json=payload).json()
    assert first["id"] != second["id"]
    assert client.get(f'/api/v1/documents/{first["id"]}', headers=headers("bob")).status_code == 404
    metadata = client.get(f'/api/v1/documents/{first["id"]}', headers=headers())
    assert metadata.status_code == 200
    assert metadata.json()["version_id"] == first["version_id"]
    assert "object_key" not in metadata.json()


@pytest.mark.parametrize("with_project", [True, False])
def test_artifact_metadata_recovers_origin_independent_of_recent_lists(container, signed_client, with_project):
    owner, chat, project, message, admitted, task, artifact_id, body = produced_artifact(container, with_project=with_project)
    client, headers = signed_client
    result = client.get(f"/api/v1/artifacts/{artifact_id}", headers=headers())
    assert result.status_code == 200
    detail = result.json()
    assert detail["task_id"] == task["id"]
    assert detail["origin"] == {"conversation_id": chat["id"], "project_id": project["id"] if project else None}
    assert detail["artifact"]["id"] == artifact_id
    assert detail["artifact"]["sha256"] == hashlib.sha256(body).hexdigest()
    assert detail["artifact"]["byte_size"] == len(body)
    assert "object_key" not in str(detail)
    assert client.get(f"/api/v1/artifacts/{artifact_id}/content", headers=headers()).content == body
    assert client.get(f"/api/v1/artifacts/{artifact_id}", headers=headers("bob")).status_code == 404


@pytest.mark.parametrize("change", ["deleted_chat", "deleted_project", "unlinked_project", "unlinked_run", "foreign_run", "expired_artifact", "deleted_artifact"])
def test_artifact_origin_rejects_stale_or_foreign_authoritative_links(container, signed_client, change):
    owner, chat, project, message, admitted, task, artifact_id, body = produced_artifact(container)
    other = account(container, "bob")
    with container.repository.sessions.begin() as db:
        if change == "deleted_chat": db.get(Conversation, chat["id"]).deleted = True
        elif change == "deleted_project": db.get(Project, project["id"]).deleted = True
        elif change == "unlinked_project": db.delete(db.get(ProjectResource, (project["id"], "conversation", chat["id"])))
        elif change == "unlinked_run": db.get(ConversationMessage, message["id"]).resource_links = []
        elif change == "foreign_run": db.get(AgentRun, admitted["run_id"]).owner_id = other
        elif change == "expired_artifact": db.get(Artifact, artifact_id).expires_at = utcnow() - timedelta(seconds=1)
        else: db.delete(db.get(Artifact, artifact_id))
    client, headers = signed_client
    assert client.get(f"/api/v1/artifacts/{artifact_id}", headers=headers()).status_code in (404, 409)
    if change == "expired_artifact":
        assert client.get(f"/api/v1/artifacts/{artifact_id}/content", headers=headers()).status_code == 404


def test_direct_task_artifact_has_no_invented_conversation(container, signed_client):
    owner, chat, project, message, admitted, task, artifact_id, body = produced_artifact(container)
    with container.repository.sessions.begin() as db:
        db.get(Task, task["id"]).agent_run_id = None
    client, headers = signed_client
    response = client.get(f"/api/v1/artifacts/{artifact_id}", headers=headers())
    assert response.status_code == 200
    assert response.json()["origin"] == {"conversation_id": None, "project_id": None}
