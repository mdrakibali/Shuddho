from __future__ import annotations

import asyncio
import hashlib
from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.orm import Session

from test_coworker import account, container, signed_client
from services.coworker.errors import CoworkerError
from services.coworker.fly_code_schemas import FlyPatchModelOutput
from services.coworker.models import (
    Account, Document, DocumentVersion, FlyPatchProposal, FlyPatchReview,
    FlyWorkspaceManifest, GitHubRepositoryBinding, ProjectResource,
)
from services.coworker.project_schemas import ProjectCreate, ProjectLink
from services.coworker.schemas import UploadRequest
from services.coworker.time import utcnow


def _enable_projects(container):
    settings = replace(
        container.settings,
        projects_enabled=True,
        conversations_enabled=True,
    )
    settings.validate()
    container.settings = settings
    container.repository.settings = settings
    container.projects.settings = settings
    return settings


def test_fly_code_status_reports_new_capabilities_default_off(container, signed_client):
    owner = account(container)
    client, headers = signed_client

    response = client.get("/api/v1/fly/code/status", headers=headers())

    assert response.status_code == 200
    body = response.json()
    assert body["generation_enabled"] is False
    assert body["repository_execution_enabled"] is False
    assert body["automated_repair_enabled"] is False
    assert body["github_write_enabled"] is False


def test_fly_workspace_starts_empty_and_is_project_scoped(container, signed_client):
    _enable_projects(container)
    owner = account(container)
    client, headers = signed_client
    project, created = container.projects.create(
        owner,
        ProjectCreate(name="Fly coding project", description="Repository coding workflow"),
        "fly-workspace-" + str(uuid4()),
    )
    assert created

    response = client.get(
        f"/api/v1/projects/{project['id']}/fly/workspace",
        headers=headers(),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["project_id"] == project["id"]
    assert body["revision"] == 0
    assert body["files"] == []

    denied = client.get(
        f"/api/v1/projects/{project['id']}/fly/workspace",
        headers=headers("bob"),
    )
    assert denied.status_code == 404
    assert denied.json()["error"]["code"] == "project_not_found"


def _fly_workspace(container, *, contents=None, sync=True, subject="alice"):
    """Use actual upload, project-link and manifest services with a read-only GitHub fixture."""
    from test_fly_github_repository import _connect, _enabled, _transport

    settings = replace(
        _enabled(container, _transport()), fly_code_generation_enabled=True,
        intelligent_planner_enabled=True, deepseek_api_key="test-only-fly-placeholder",
    )
    settings.validate()
    for service in (container, container.repository, container.projects, container.github,
                    container.fly_workspace, container.fly_code):
        service.settings = settings
    owner = account(container, subject)
    project, connection = _connect(container, owner)
    installed = container.github.complete_install(owner, connection["state"], 321)
    container.github.bind_repository(
        owner, project["id"], installed["installation"]["id"], 777, project["revision"],
    )
    files = []
    for index, (path, content) in enumerate((contents or {"src/app.py": "value = 1\n"}).items()):
        data = content.encode("utf-8")
        digest = hashlib.sha256(data).hexdigest()
        document = container.repository.create_upload(owner, UploadRequest(
            filename=f"fly-source-{index}.txt", byte_size=len(data), sha256=digest,
        ))
        stored = container.repository.get_upload(owner, document["id"])
        container.storage.put(stored["object_key"], data, "text/plain")
        container.repository.finish_upload(owner, document["id"])
        project = container.projects.get(owner, project["id"])
        container.projects.link(owner, project["id"], ProjectLink(
            expected_revision=project["revision"], resource_type="document", resource_id=document["id"],
        ))
        files.append({
            "path": path, "document_id": document["id"], "version_id": document["version_id"],
            "sha256": digest, "byte_size": len(data),
        })
    payload = {
        "expected_revision": 0, "repository": "acme/demo", "branch": "main",
        "commit_sha": "a" * 40, "files": files,
    }
    if sync:
        container.fly_workspace.sync(owner, project["id"], payload)
    return owner, project["id"], payload


def _fly_proposal(container, owner, project_id, *, changes=None, key=None):
    class Planner:
        async def propose_repository_patch(self, _instruction, _files, **_kwargs):
            return FlyPatchModelOutput.model_validate({
                "summary": "Update the private Fly files.",
                "changes": changes or [{
                    "path": "src/app.py", "operation": "update", "content": "value = 2\n",
                    "rationale": "Use the reviewed value.",
                }],
            }), 50
    container.fly_code.planner = Planner()
    workspace = container.fly_workspace.get(owner, project_id)
    return asyncio.run(container.fly_code.generate(owner, project_id, {
        "expected_revision": workspace["revision"], "instruction": "Update the selected source files.",
    }, key or "fly-patch-" + str(uuid4())))


def _approve(container, owner, project_id, proposal):
    return container.fly_code.review(owner, project_id, proposal["id"], {
        "review_sha256": proposal["review_sha256"], "decision": "approve",
    })


def _fly_state(container, owner, project_id):
    with container.repository.sessions() as db:
        manifest = db.scalar(select(FlyWorkspaceManifest).where(FlyWorkspaceManifest.project_id == project_id))
        return (
            manifest.revision, manifest.sha256, list(manifest.files),
            db.scalar(select(func.count()).select_from(DocumentVersion).where(DocumentVersion.owner_id == owner)),
            db.get(Account, owner).storage_bytes,
        )


def test_empty_text_upload_keeps_exact_bytes_and_document_parser_guards(container, signed_client):
    from services.coworker.extraction import extract_in_subprocess

    owner = account(container)
    client, headers = signed_client
    empty_sha = hashlib.sha256(b"").hexdigest()
    response = client.post("/api/v1/documents", headers=headers(), json={
        "filename": "package__init__.py.txt", "byte_size": 0, "sha256": empty_sha,
    })
    assert response.status_code == 201, response.text
    document = response.json()
    content_path = f"/api/v1/documents/{document['id']}/content"
    assert client.put(content_path, headers=headers(), content=b"x").status_code == 413
    assert container.repository.get_upload(owner, document["id"])["state"] == "awaiting_upload"
    completed = client.put(content_path, headers=headers(), content=b"")
    assert completed.status_code == 200, completed.text
    assert completed.json()["byte_size"] == 0
    assert completed.json()["sha256"] == empty_sha
    assert client.get(content_path, headers=headers()).content == b""
    assert client.get(content_path, headers=headers("bob")).status_code == 404
    stored = container.repository.get_upload(owner, document["id"])
    assert container.storage.get(stored["object_key"], 0) == b""
    for filename, size in [("empty.docx", 0), ("empty.csv", 0), ("negative.txt", -1)]:
        assert client.post("/api/v1/documents", headers=headers(), json={
            "filename": filename, "byte_size": size, "sha256": empty_sha,
        }).status_code == 422
    # Code snapshots may be empty; narrative document extraction still requires text.
    with pytest.raises(CoworkerError) as error:
        extract_in_subprocess(b"", "txt", 20000)
    assert error.value.code == "empty_document"


def test_empty_fly_files_survive_sync_exact_review_apply_and_replay(container):
    empty_sha = hashlib.sha256(b"").hexdigest()
    owner, project_id, _ = _fly_workspace(container, contents={
        "package/__init__.py": "", "package/app.py": "value = 1\n",
    })
    original = container.fly_workspace.get(owner, project_id)
    empty = next(item for item in original["files"] if item["path"] == "package/__init__.py")
    assert (empty["content"], empty["byte_size"], empty["sha256"]) == ("", 0, empty_sha)
    proposal = _fly_proposal(container, owner, project_id, changes=[
        {"path": "package/marker.py", "operation": "create", "content": "", "rationale": "Add an empty module."},
        {"path": "package/app.py", "operation": "update", "content": "", "rationale": "Remove the obsolete implementation."},
    ])
    detail = container.fly_code.get_proposal(owner, project_id, proposal["id"])
    assert {item["after_sha256"] for item in detail["changes"]} == {empty_sha}
    before = _fly_state(container, owner, project_id)
    with pytest.raises(CoworkerError) as error:
        container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    assert error.value.code == "fly_patch_approval_required"
    _approve(container, owner, project_id, proposal)
    assert _fly_state(container, owner, project_id) == before
    applied = container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    assert {item["path"] for item in applied["files"]} == {"package/__init__.py", "package/app.py", "package/marker.py"}
    assert all((item["content"], item["byte_size"], item["sha256"]) == ("", 0, empty_sha) for item in applied["files"])
    with container.repository.sessions() as db:
        for item in applied["files"]:
            version = db.get(DocumentVersion, item["version_id"])
            assert container.storage.get(version.object_key, 0) == b""
    after = _fly_state(container, owner, project_id)
    assert after[3] == before[3] + 2
    assert after[4] == before[4], "zero-byte versions consume a file slot, not invented storage bytes"
    assert container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"]) == applied
    assert _fly_state(container, owner, project_id) == after


def test_fly_exact_review_and_separate_atomic_apply_routes(container, signed_client):
    owner, project_id, _ = _fly_workspace(container, contents={"src/app.py": "value = 1\n", "old.py": "old = True\n"})
    proposal = _fly_proposal(container, owner, project_id, changes=[
        {"path": "src/app.py", "operation": "update", "content": "value = 2\n", "rationale": "Update value."},
        {"path": "new.py", "operation": "create", "content": "new = True\n", "rationale": "Add file."},
        {"path": "old.py", "operation": "delete", "rationale": "Remove unused file."},
    ])
    before = _fly_state(container, owner, project_id)
    objects = {item.key for item in container.storage.inventory()}
    client, headers = signed_client
    path = f"/api/v1/projects/{project_id}/fly/patch-proposals/{proposal['id']}"
    detail = client.get(path, headers=headers())
    assert detail.status_code == 200
    assert detail.json()["review_sha256"] == proposal["review_sha256"]
    assert len(detail.json()["changes"]) == 3
    assert "-value = 1" in detail.json()["changes"][0]["diff"]
    denied = client.post(path + "/apply", headers=headers(), json={"review_sha256": proposal["review_sha256"]})
    assert denied.status_code == 403
    reviewed = client.post(path + "/review", headers=headers(), json={
        "review_sha256": proposal["review_sha256"], "decision": "approve",
    })
    assert reviewed.status_code == 200
    assert _fly_state(container, owner, project_id) == before
    assert {item.key for item in container.storage.inventory()} == objects
    applied = client.post(path + "/apply", headers=headers(), json={"review_sha256": proposal["review_sha256"]})
    assert applied.status_code == 200, applied.text
    assert {item["path"]: item["content"] for item in applied.json()["files"]} == {
        "src/app.py": "value = 2\n", "new.py": "new = True\n",
    }
    after = _fly_state(container, owner, project_id)
    assert after[0] == before[0] + 1
    assert after[3] == before[3] + 2
    repeated = client.post(path + "/apply", headers=headers(), json={"review_sha256": proposal["review_sha256"]})
    assert repeated.status_code == 200 and repeated.json() == applied.json()
    assert _fly_state(container, owner, project_id) == after
    receipt = container.fly_code.get_proposal(owner, project_id, proposal["id"])
    assert receipt["applied_manifest_sha256"] == applied.json()["sha256"]
    assert not container.storage.inventory(prefix=f"{owner}/fly-patches/")


def test_fly_applied_replay_requires_identical_review_digest(container):
    owner, project_id, _ = _fly_workspace(container)
    proposal = _fly_proposal(container, owner, project_id)
    _approve(container, owner, project_id, proposal)
    container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    before = _fly_state(container, owner, project_id)
    with pytest.raises(CoworkerError) as error:
        container.fly_code.apply(owner, project_id, proposal["id"], "f" * 64)
    assert error.value.code == "fly_review_digest_mismatch"
    assert _fly_state(container, owner, project_id) == before


def test_fly_later_workspace_revision_does_not_change_replayed_application_receipt(container):
    owner, project_id, _ = _fly_workspace(container)
    proposal = _fly_proposal(container, owner, project_id)
    _approve(container, owner, project_id, proposal)
    original = container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    container.fly_workspace.sync(owner, project_id, {
        "expected_revision": original["revision"], "repository": original["repository"],
        "branch": original["branch"], "commit_sha": "b" * 40,
        "files": [{key: value for key, value in item.items() if key != "content"} for item in original["files"]],
    })
    later = container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    assert later["revision"] == original["revision"] + 1
    assert later["application"] == original["application"] == {
        "proposal_id": proposal["id"], "review_sha256": proposal["review_sha256"],
        "applied_revision": original["revision"], "applied_manifest_sha256": original["sha256"],
    }
    assert later["sha256"] != later["application"]["applied_manifest_sha256"]


@pytest.mark.parametrize("mutation", ["revoked", "expired", "deleted", "unlinked", "digest", "tampered"])
def test_fly_apply_rechecks_immutable_source_and_project_access(container, mutation):
    owner, project_id, payload = _fly_workspace(container)
    proposal = _fly_proposal(container, owner, project_id)
    _approve(container, owner, project_id, proposal)
    source = payload["files"][0]
    with container.repository.sessions.begin() as db:
        version = db.get(DocumentVersion, source["version_id"])
        if mutation == "revoked": version.state = "revoked"
        elif mutation == "expired": version.expires_at = utcnow() - timedelta(seconds=1)
        elif mutation == "deleted": db.get(Document, source["document_id"]).deleted = True
        elif mutation == "unlinked": db.delete(db.get(ProjectResource, (project_id, "document", source["document_id"])))
        elif mutation == "digest": version.sha256 = "f" * 64
        elif mutation == "tampered": container.storage.put(version.object_key, b"value = 9\n", "text/plain")
    before = _fly_state(container, owner, project_id)
    objects = {item.key for item in container.storage.inventory()}
    with pytest.raises(CoworkerError):
        container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    assert _fly_state(container, owner, project_id) == before
    assert {item.key for item in container.storage.inventory()} == objects


def test_fly_unlinked_source_cannot_be_read_or_sent_to_model(container):
    owner, project_id, payload = _fly_workspace(container)
    project = container.projects.get(owner, project_id)
    container.projects.unlink(owner, project_id, "document", payload["files"][0]["document_id"], project["revision"])
    with pytest.raises(CoworkerError) as error:
        container.fly_workspace.get(owner, project_id)
    assert error.value.code == "fly_workspace_source_not_linked"
    with pytest.raises(CoworkerError):
        _fly_proposal(container, owner, project_id)


def test_fly_sources_expiring_during_object_verification_are_denied(container, monkeypatch):
    from services.coworker import fly_workspace

    owner, project_id, payload = _fly_workspace(container)
    now = utcnow()
    with container.repository.sessions.begin() as db:
        db.get(DocumentVersion, payload["files"][0]["version_id"]).expires_at = now + timedelta(seconds=1)
    monkeypatch.setattr(fly_workspace, "utcnow", lambda: now)
    get = container.storage.get
    def delayed_get(key, max_bytes):
        nonlocal now
        data = get(key, max_bytes)
        now += timedelta(seconds=2)
        return data
    monkeypatch.setattr(container.storage, "get", delayed_get)
    with pytest.raises(CoworkerError) as error:
        container.fly_workspace.get(owner, project_id)
    assert error.value.code == "fly_workspace_source_expired"


@pytest.mark.parametrize("operation", ["review", "apply"])
def test_fly_disable_flag_blocks_pending_mutations(container, operation):
    owner, project_id, _ = _fly_workspace(container)
    proposal = _fly_proposal(container, owner, project_id)
    if operation == "apply": _approve(container, owner, project_id, proposal)
    container.fly_code.settings = replace(container.fly_code.settings, fly_code_generation_enabled=False)
    before = _fly_state(container, owner, project_id)
    with pytest.raises(CoworkerError) as error:
        if operation == "review": _approve(container, owner, project_id, proposal)
        else: container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    assert error.value.code == "fly_code_generation_disabled"
    assert _fly_state(container, owner, project_id) == before


@pytest.mark.parametrize("mutation", ["deleted", "unlinked", "digest", "binding"])
def test_fly_sync_rechecks_sources_after_object_validation(container, monkeypatch, mutation):
    owner, project_id, payload = _fly_workspace(container, sync=False)
    source = payload["files"][0]
    original_get = container.storage.get
    changed = False
    def get_then_revoke(key, max_bytes):
        nonlocal changed
        result = original_get(key, max_bytes)
        if not changed:
            changed = True
            with container.repository.sessions.begin() as db:
                if mutation == "deleted": db.get(Document, source["document_id"]).deleted = True
                elif mutation == "unlinked": db.delete(db.get(ProjectResource, (project_id, "document", source["document_id"])))
                elif mutation == "digest": db.get(DocumentVersion, source["version_id"]).sha256 = "f" * 64
                elif mutation == "binding":
                    db.scalar(select(GitHubRepositoryBinding).where(GitHubRepositoryBinding.project_id == project_id)).full_name = "acme/rebound"
        return result
    monkeypatch.setattr(container.storage, "get", get_then_revoke)
    with pytest.raises(CoworkerError):
        container.fly_workspace.sync(owner, project_id, payload)
    with container.repository.sessions() as db:
        assert db.scalar(select(FlyWorkspaceManifest).where(FlyWorkspaceManifest.project_id == project_id)) is None


def test_fly_sync_same_payload_recovers_a_lost_response(container):
    owner, project_id, payload = _fly_workspace(container, sync=False)
    first = container.fly_workspace.sync(owner, project_id, payload)
    replay = container.fly_workspace.sync(owner, project_id, payload)
    assert replay == first
    changed = {**payload, "commit_sha": "b" * 40}
    with pytest.raises(CoworkerError) as error:
        container.fly_workspace.sync(owner, project_id, changed)
    assert error.value.code == "fly_workspace_revision_conflict"


@pytest.mark.parametrize("limit", ["files", "bytes"])
def test_fly_apply_enforces_resulting_workspace_limits(container, limit):
    owner, project_id, _ = _fly_workspace(container, contents={"src/app.py": "#" + "a" * 9999})
    proposal = _fly_proposal(container, owner, project_id, changes=[{
        "path": "new.py", "operation": "create", "content": "#" + "b" * 9999, "rationale": "Create a source file.",
    }])
    _approve(container, owner, project_id, proposal)
    settings = replace(container.fly_code.settings, **({"fly_max_workspace_files": 1} if limit == "files" else {"fly_max_workspace_bytes": 16384}))
    settings.validate()
    container.fly_code.settings = settings
    container.fly_workspace.settings = settings
    before = _fly_state(container, owner, project_id)
    with pytest.raises(CoworkerError):
        container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    assert _fly_state(container, owner, project_id) == before


@pytest.mark.parametrize("phase", ["generate", "apply"])
def test_fly_persisted_then_raised_put_is_cleaned(container, monkeypatch, phase):
    owner, project_id, _ = _fly_workspace(container)
    proposal = None
    if phase == "apply":
        proposal = _fly_proposal(container, owner, project_id, changes=[
            {"path": "src/app.py", "operation": "update", "content": "value = 2\n", "rationale": "Update source."},
            {"path": "new.py", "operation": "create", "content": "new = True\n", "rationale": "Create source."},
        ])
        _approve(container, owner, project_id, proposal)
    before = _fly_state(container, owner, project_id)
    objects = {item.key for item in container.storage.inventory()}
    put = container.storage.put
    calls = 0
    def persist_then_fail(key, data, content_type):
        nonlocal calls
        put(key, data, content_type)
        calls += 1
        if calls == (2 if phase == "apply" else 1):
            raise OSError("PUT persisted but response was lost")
    monkeypatch.setattr(container.storage, "put", persist_then_fail)
    with pytest.raises(OSError, match="PUT persisted"):
        if phase == "generate": _fly_proposal(container, owner, project_id)
        else: container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    assert _fly_state(container, owner, project_id) == before
    assert {item.key for item in container.storage.inventory()} == objects


@pytest.mark.parametrize("phase", ["generate", "apply"])
def test_fly_commit_response_loss_preserves_committed_objects(container, phase):
    owner, project_id, _ = _fly_workspace(container)
    proposal = None
    key = "lost-commit-replay-key"
    if phase == "apply":
        proposal = _fly_proposal(container, owner, project_id)
        _approve(container, owner, project_id, proposal)
    failed = False
    def commit_then_lose_response(db):
        nonlocal failed
        if not failed and any(isinstance(row, FlyPatchProposal) and row.state == ("applied" if phase == "apply" else "unreviewed") for row in db.identity_map.values()):
            failed = True
            raise OSError("database commit response was lost")
    event.listen(Session, "after_commit", commit_then_lose_response)
    try:
        with pytest.raises(OSError, match="commit response"):
            if phase == "generate": _fly_proposal(container, owner, project_id, key=key)
            else: container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    finally:
        event.remove(Session, "after_commit", commit_then_lose_response)
    assert failed
    if phase == "generate":
        replay = _fly_proposal(container, owner, project_id, key=key)
        assert replay["state"] == "unreviewed" and replay["changes"]
    else:
        applied = container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
        assert applied["revision"] == 2
        assert applied["files"][0]["content"] == "value = 2\n"
        assert _fly_state(container, owner, project_id)[3] == 2


def test_fly_apply_rechecks_sources_after_uploads(container, monkeypatch):
    owner, project_id, payload = _fly_workspace(container)
    proposal = _fly_proposal(container, owner, project_id)
    _approve(container, owner, project_id, proposal)
    put = container.storage.put
    def put_then_revoke(key, data, content_type):
        put(key, data, content_type)
        with container.repository.sessions.begin() as db:
            db.get(DocumentVersion, payload["files"][0]["version_id"]).state = "revoked"
    monkeypatch.setattr(container.storage, "put", put_then_revoke)
    before = _fly_state(container, owner, project_id)
    with pytest.raises(CoworkerError):
        container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    assert _fly_state(container, owner, project_id) == before


def test_fly_apply_checks_expiry_after_lock_acquisition(container, monkeypatch):
    from services.coworker import fly_code
    owner, project_id, _ = _fly_workspace(container)
    proposal = _fly_proposal(container, owner, project_id)
    _approve(container, owner, project_id, proposal)
    initial_time = utcnow()
    current_time = initial_time
    monkeypatch.setattr(fly_code, "utcnow", lambda: current_time)
    original_manifest = container.fly_code._manifest
    def delayed_manifest(*args, **kwargs):
        nonlocal current_time
        result = original_manifest(*args, **kwargs)
        if kwargs.get("lock"):
            current_time = initial_time + timedelta(seconds=container.settings.fly_review_ttl_seconds + 1)
        return result
    monkeypatch.setattr(container.fly_code, "_manifest", delayed_manifest)
    before = _fly_state(container, owner, project_id)
    with pytest.raises(CoworkerError):
        container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    assert _fly_state(container, owner, project_id) == before


@pytest.mark.parametrize("denial", ["owner", "project", "digest", "expired", "rejected", "stale"])
def test_fly_apply_denials_preserve_workspace_and_objects(container, denial):
    owner, project_id, payload = _fly_workspace(container)
    proposal = _fly_proposal(container, owner, project_id)
    if denial == "rejected":
        container.fly_code.review(owner, project_id, proposal["id"], {
            "review_sha256": proposal["review_sha256"], "decision": "reject",
        })
    else:
        _approve(container, owner, project_id, proposal)
    caller, target_project, digest = owner, project_id, proposal["review_sha256"]
    if denial == "owner": caller = account(container, "foreign-fly-owner")
    elif denial == "project":
        other, _ = container.projects.create(owner, ProjectCreate(name="Other Fly project"), "foreign-fly-project")
        target_project = other["id"]
    elif denial == "digest": digest = "f" * 64
    elif denial == "expired":
        with container.repository.sessions.begin() as db:
            db.get(FlyPatchReview, proposal["id"]).expires_at = utcnow() - timedelta(seconds=1)
    elif denial == "stale":
        container.fly_workspace.sync(owner, project_id, {**payload, "expected_revision": 1, "commit_sha": "b" * 40})
    before = _fly_state(container, owner, project_id)
    objects = {item.key for item in container.storage.inventory()}
    with pytest.raises(CoworkerError):
        container.fly_code.apply(caller, target_project, proposal["id"], digest)
    assert _fly_state(container, owner, project_id) == before
    assert {item.key for item in container.storage.inventory()} == objects


def test_fly_uncertain_commit_preserves_objects_when_reference_lookup_is_unavailable(container):
    owner, project_id, _ = _fly_workspace(container)
    proposal = _fly_proposal(container, owner, project_id)
    _approve(container, owner, project_id, proposal)
    sessions = container.fly_code.sessions
    failed = False
    def unavailable_sessions():
        raise OSError("reference lookup unavailable")
    def commit_then_disconnect(db):
        nonlocal failed
        if not failed and any(isinstance(row, FlyPatchProposal) and row.state == "applied" for row in db.identity_map.values()):
            failed = True
            container.fly_code.sessions = unavailable_sessions
            raise OSError("database commit response was lost")
    event.listen(Session, "after_commit", commit_then_disconnect)
    try:
        with pytest.raises(OSError, match="commit response"):
            container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    finally:
        event.remove(Session, "after_commit", commit_then_disconnect)
        container.fly_code.sessions = sessions
    result = container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    assert result["revision"] == 2 and result["files"][0]["content"] == "value = 2\n"


def test_fly_cleanup_waits_for_ambiguous_commit_visibility_before_deleting(container):
    """Model an in-flight commit whose references appear at the lock boundary.

    SQLite cannot model the PostgreSQL commit wait. The fault hook withholds
    object references until cleanup reacquires the original account lock, then
    exposes the actual committed rows. This catches an unlocked empty scan.
    """
    owner, project_id, _ = _fly_workspace(container)
    proposal = _fly_proposal(container, owner, project_id)
    _approve(container, owner, project_id, proposal)
    response_lost = False
    commit_in_flight = False
    serialization_observed = False

    def lose_commit_response(db):
        nonlocal response_lost, commit_in_flight
        if not response_lost and any(isinstance(row, FlyPatchProposal) and row.state == "applied" for row in db.identity_map.values()):
            response_lost = commit_in_flight = True
            raise OSError("commit outcome is still in flight")

    def delayed_visibility(state):
        nonlocal commit_in_flight, serialization_observed
        if not state.is_select or not commit_in_flight:
            return
        statement = state.statement
        entities = {item.get("entity") for item in statement.column_descriptions}
        if Account in entities and getattr(statement, "_for_update_arg", None) is not None:
            commit_in_flight = False
            serialization_observed = True
        elif DocumentVersion in entities or FlyPatchProposal in entities:
            return state.invoke_statement(statement=statement.where(False))

    event.listen(Session, "after_commit", lose_commit_response)
    event.listen(Session, "do_orm_execute", delayed_visibility, retval=True)
    try:
        with pytest.raises(OSError, match="still in flight"):
            container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    finally:
        event.remove(Session, "after_commit", lose_commit_response)
        event.remove(Session, "do_orm_execute", delayed_visibility)
    assert response_lost
    result = container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    assert result["revision"] == 2 and result["files"][0]["content"] == "value = 2\n"
    assert serialization_observed


def test_fly_definitive_database_failure_rolls_back_all_files_and_cleans_objects(container):
    owner, project_id, _ = _fly_workspace(container)
    proposal = _fly_proposal(container, owner, project_id, changes=[
        {"path": "src/app.py", "operation": "update", "content": "value = 2\n", "rationale": "Update source."},
        {"path": "new.py", "operation": "create", "content": "new = True\n", "rationale": "Create source."},
    ])
    _approve(container, owner, project_id, proposal)
    before = _fly_state(container, owner, project_id)
    objects = {item.key for item in container.storage.inventory()}
    def fail_apply_flush(db, *_args):
        if any(isinstance(row, FlyPatchProposal) and row.state == "applied" for row in db.dirty):
            raise OSError("database rejected apply flush")
    event.listen(Session, "before_flush", fail_apply_flush)
    try:
        with pytest.raises(OSError, match="rejected apply"):
            container.fly_code.apply(owner, project_id, proposal["id"], proposal["review_sha256"])
    finally:
        event.remove(Session, "before_flush", fail_apply_flush)
    assert _fly_state(container, owner, project_id) == before
    assert {item.key for item in container.storage.inventory()} == objects
