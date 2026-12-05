from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from scripts import staging_api_exercise as exercise


def response(status: int, payload=None, *, content=b""):
    request = httpx.Request("GET", "https://staging.example.test")
    if payload is not None:
        return httpx.Response(status, json=payload, request=request)
    return httpx.Response(status, content=content, request=request)


class FakeClient:
    def __init__(self, defect=None):
        self.calls = []
        self.defect = defect
        self.uploaded = b""

    def get(self, path, headers=None):
        self.calls.append(("GET", path, headers))
        owner = headers["Authorization"].endswith("token-a")
        if path == "/api/v1/me":
            if owner:
                return response(200, {"account_id": "a", "workspace_id": "wa"})
            if self.defect == "missing_foreign_workspace":
                return response(200, {"account_id": "b"})
            return response(200, {"account_id": "b", "workspace_id": "wb"})
        if path == "/api/v1/documents":
            if not owner and self.defect == "missing_foreign_catalog":
                return response(200, {})
            documents = [{"id": "doc-1"}] if owner and self.defect != "missing_owner_document" else []
            return response(200, {"documents": documents})
        if path == "/api/v1/documents/doc-1/content":
            if not owner and self.defect != "foreign_document_read":
                return response(404)
            payload = self.uploaded
            if owner and self.defect == "wrong_document_bytes":
                payload = b"x" * len(payload)
            return response(200, content=payload)
        if path.endswith("/events"):
            return response(404, {"error": {"code": "not_found"}})
        if path.startswith("/api/v1/tasks/"):
            return response(404, {"error": {"code": "not_found"}})
        raise AssertionError(path)

    def post(self, path, headers=None, json=None):
        self.calls.append(("POST", path, headers, json))
        if path == "/api/v1/documents":
            return response(201, {"id": "doc-1"})
        if path == "/api/v1/tasks":
            return response(202, {"id": "task-1"})
        if path.endswith("/cancel"):
            token = headers["Authorization"]
            return response(200 if token.endswith("token-a") else 404, {"state": "cancelled"})
        raise AssertionError(path)

    def put(self, path, headers=None, content=None):
        self.calls.append(("PUT", path, headers, content))
        token = headers["Authorization"]
        if token.endswith("token-a"):
            self.uploaded = content
        return response(200 if token.endswith("token-a") else 404, {"state": "uploaded"})

    def delete(self, path, headers=None):
        self.calls.append(("DELETE", path, headers))
        token = headers["Authorization"]
        return response(202 if token.endswith("token-a") else 404, {"state": "deleted"})


def test_owner_isolation_promotes_identity_only_after_cross_account_checks():
    client = FakeClient()
    result = exercise.owner_isolation(client, "token-a", "token-b")
    assert result["status"] == "passed"
    assert "owner-isolation" in result["evidence"]
    assert result["document_sha256"] == hashlib.sha256(client.uploaded).hexdigest()
    assert result["document_bytes"] == len(client.uploaded)
    assert any(call[0] == "PUT" and call[2]["Authorization"].endswith("token-b") for call in client.calls)
    assert any(call[0] == "POST" and str(call[1]).endswith("/cancel") and call[2]["Authorization"].endswith("token-b") for call in client.calls)


@pytest.mark.parametrize(("defect", "error"), [
    ("missing_foreign_workspace", "distinct workspaces"),
    ("wrong_document_bytes", "uploaded bytes"),
    ("foreign_document_read", "cross-account document read"),
    ("missing_owner_document", "account A.*document"),
    ("missing_foreign_catalog", "document list"),
])
def test_owner_isolation_requires_exact_private_document_proof(defect, error):
    client = FakeClient(defect)
    with pytest.raises(exercise.ExerciseFailure, match=error):
        exercise.owner_isolation(client, "token-a", "token-b")
    assert not any(call[:2] == ("POST", "/api/v1/tasks") for call in client.calls)
    if defect != "missing_foreign_workspace":
        assert ("DELETE", "/api/v1/documents/doc-1", exercise.auth("token-a")) in client.calls


def test_owner_isolation_rejects_same_workspace():
    class SameWorkspace(FakeClient):
        def get(self, path, headers=None):
            if path == "/api/v1/me":
                token = headers["Authorization"]
                return response(200, {"account_id": "a" if token.endswith("token-a") else "b", "workspace_id": "same"})
            return super().get(path, headers)

    with pytest.raises(exercise.ExerciseFailure, match="distinct workspaces"):
        exercise.owner_isolation(SameWorkspace(), "token-a", "token-b")


def test_require_https_base_rejects_credentials_and_non_https():
    with pytest.raises(exercise.ExerciseFailure):
        exercise.require_https_base("http://staging.example.test")
    with pytest.raises(exercise.ExerciseFailure):
        exercise.require_https_base("https://user:pass@staging.example.test")
    assert exercise.require_https_base("https://staging.example.test/") == "https://staging.example.test"


@pytest.mark.parametrize("bad_base", [
    "https://staging.example.test/api/v1",
    "https://staging.example.test//",
    "https://staging.example.test/?token=unexpected",
    "https://staging.example.test/#fragment",
    "https://staging.example.test/\n",
    "https://127.0.0.1",
    "https://[::1]",
    "https://localhost",
    "https://staging.example.test:bad",
])
def test_require_https_base_rejects_non_origin_or_local_destinations(bad_base):
    with pytest.raises(exercise.ExerciseFailure, match="clean public HTTPS origin"):
        exercise.require_https_base(bad_base)


@pytest.mark.parametrize(
    "untrusted_base",
    [
        "https://staging.example.test/api",
        "https://staging.example.test//",
        "https://staging.example.test?",
        "https://staging.example.test#",
        "https://staging.example.test/?token=secret",
        "https://staging.example.test:443/api",
        "https://127.0.0.1",
        "https://127.1",
        "https://[::1]",
        "https://localhost",
        "https://api.internal",
        "https://api.localhost",
        "https://api.home.arpa",
        "https://192.168.0.1",
        "https://staging.example.test:99999",
        "https://staging.example.test:abc",
        "https://staging.example.test\t",
        "https://staging.example.test\n",
        " https://staging.example.test",
        "https://staging.example.test ",
        "https://staging.example.test\r",
        "https://bad..example.test",
    ],
)
def test_staging_isolation_refuses_untrusted_api_base_before_using_bearer_tokens(untrusted_base):
    with pytest.raises(exercise.ExerciseFailure, match="clean public HTTPS origin"):
        exercise.require_https_base(untrusted_base)


def test_staging_isolation_accepts_clean_public_https_origin_with_optional_port():
    assert exercise.require_https_base("https://shuddho-api-staging.onrender.com") == (
        "https://shuddho-api-staging.onrender.com"
    )
    assert exercise.require_https_base("https://staging.example.test:8443/") == (
        "https://staging.example.test:8443"
    )


def test_merge_evidence_preserves_manual_checks():
    base = {"backup_restore": {"status": "passed", "evidence": "drill-42"}}
    updates = {"identity": {"status": "passed", "evidence": "two-account-check"}}
    merged = exercise.merge_evidence(base, updates)
    assert merged["backup_restore"]["evidence"] == "drill-42"
    assert merged["identity"]["status"] == "passed"


ARTIFACT_ID = "11111111-1111-1111-1111-111111111111"
ARTIFACT_BYTES = b"synthetic private report"
ARTIFACT_DIGEST = hashlib.sha256(ARTIFACT_BYTES).hexdigest()
SIGNED_URL = (
    "https://bsmbvjenpvcyfjzwtuax.storage.supabase.co/storage/v1/s3/"
    "shuddho-coworker-staging/report.pdf?X-Amz-Signature=fixture"
)


class ArtifactExerciseClient:
    def __init__(self, defect=None):
        self.defect = defect
        self.api_reads = []
        self.storage_reads = []
        self.artifact = {
            "id": ARTIFACT_ID,
            "filename": "report.pdf",
            "byte_size": len(ARTIFACT_BYTES),
            "sha256": ARTIFACT_DIGEST,
        }

    def post(self, path, *, headers, json):
        assert path == "/api/v1/tasks"
        assert headers["Authorization"] == "Bearer token-a"
        return response(202, {"id": "task-1"})

    def get(self, path, *, headers):
        owner = headers["Authorization"] == "Bearer token-a"
        self.api_reads.append((path, owner))
        if path == "/api/v1/tasks/task-1":
            artifact = dict(self.artifact)
            if self.defect == "task_checksum_missing":
                del artifact["sha256"]
            return response(200, {"state": "completed", "artifacts": [artifact]})
        if path == "/api/v1/artifacts":
            if owner:
                artifact = dict(self.artifact)
                if self.defect == "catalog_checksum_mismatch":
                    artifact["sha256"] = "a" * 64
                return response(200, {"artifacts": [artifact]})
            if self.defect == "foreign_artifact_list":
                return response(200, {"artifacts": [self.artifact]})
            if self.defect == "foreign_artifact_list_missing":
                return response(200, {})
            if self.defect == "foreign_artifact_list_malformed":
                return response(200, {"artifacts": [{"filename": "report.pdf"}]})
            return response(200, {"artifacts": []})

        artifact_path = f"/api/v1/artifacts/{ARTIFACT_ID}"
        if path == artifact_path + "/content":
            if not owner:
                return response(404)
            payload = ARTIFACT_BYTES
            if self.defect == "wrong_api_bytes":
                payload = b"x" * len(payload)
            return response(200, content=payload)
        if path == artifact_path + "/download":
            if not owner:
                return response(404)
            url = SIGNED_URL
            if self.defect == "wrong_storage_origin":
                url = "https://unapproved.example.test/private?signature=fixture"
            if self.defect == "local_path":
                return response(200, {"filename": "report.pdf", "url": None,
                                      "content_path": artifact_path + "/content"})
            return response(200, {"filename": "report.pdf", "url": url, "content_path": None})
        if path.startswith("/api/v1/artifacts/"):
            return response(404)
        raise AssertionError(path)

    def get_signed(self, url, *, timeout, follow_redirects):
        assert follow_redirects is False
        self.storage_reads.append(url)
        if len(self.storage_reads) > 1 and self.defect != "url_does_not_expire":
            return response(403)
        payload = ARTIFACT_BYTES
        if self.defect == "wrong_signed_bytes":
            payload = b"x" * len(payload)
        return response(200, content=payload)


def _run_artifact_probe(client, monkeypatch):
    monkeypatch.setattr(exercise.httpx, "get", client.get_signed)
    monkeypatch.setattr(exercise.time, "sleep", lambda _seconds: None)
    return exercise.artifact_authorization(client, "token-a", "token-b", 30,
                                           signed_url_expiry_wait_seconds=61)


def test_artifact_authorization_checks_owned_bytes_guessed_ids_and_expiry(monkeypatch):
    client = ArtifactExerciseClient()
    result = _run_artifact_probe(client, monkeypatch)

    assert result["status"] == "passed"
    assert result["task_id"] == "task-1"
    assert result["artifact_id"] == ARTIFACT_ID
    assert result["artifact_sha256"] == ARTIFACT_DIGEST
    assert result["artifact_bytes"] == len(ARTIFACT_BYTES)
    assert client.storage_reads == [SIGNED_URL, SIGNED_URL]
    assert "guessed-ID denial" in result["evidence"]
    assert "expired signed-URL denial" in result["evidence"]
    guesses = [(path, owner) for path, owner in client.api_reads
               if ARTIFACT_ID not in path and path.startswith("/api/v1/artifacts/")]
    for owner in (True, False):
        assert any(path.endswith("/download") and is_owner == owner for path, is_owner in guesses)
        assert any(path.endswith("/content") and is_owner == owner for path, is_owner in guesses)


@pytest.mark.parametrize(("defect", "reason"), [
    ("task_checksum_missing", "metadata"),
    ("catalog_checksum_mismatch", "metadata"),
    ("foreign_artifact_list", "enumerate"),
    ("foreign_artifact_list_missing", "artifact list"),
    ("foreign_artifact_list_malformed", "artifact list"),
    ("wrong_api_bytes", "persisted metadata"),
    ("wrong_signed_bytes", "digest verification"),
    ("wrong_storage_origin", "private storage endpoint"),
])
def test_artifact_authorization_requires_complete_private_artifact_proof(
    monkeypatch, defect, reason,
):
    client = ArtifactExerciseClient(defect)
    with pytest.raises(exercise.ExerciseFailure, match=reason):
        _run_artifact_probe(client, monkeypatch)
    assert client.storage_reads == ([SIGNED_URL] if defect == "wrong_signed_bytes" else [])


@pytest.mark.parametrize(("defect", "reason"), [
    ("local_path", "[Pp]rivate S3"),
    ("url_does_not_expire", "remained usable"),
])
def test_artifact_authorization_requires_private_expiring_url(monkeypatch, defect, reason):
    with pytest.raises(exercise.ExerciseFailure, match=reason):
        _run_artifact_probe(ArtifactExerciseClient(defect), monkeypatch)


def test_personal_agent_owner_isolation_covers_goal_automation_and_memory():
    class PersonalAgentClient:
        def __init__(self):
            self.goal_revision = 1
            self.automation_revision = 1
            self.calls = []

        def get(self, path, headers=None):
            self.calls.append(("GET", path, headers))
            token = headers["Authorization"]
            bob = token.endswith("token-b")
            if path == "/api/v1/memory":
                return response(200, {"enabled": True, "facts": [] if bob else [{"id": "memory-1"}]})
            if path == "/api/v1/automations":
                return response(200, {"enabled": True, "automations": [] if bob else [{"id": "automation-1"}]})
            if path == "/api/v1/goals/goal-1":
                return response(404 if bob else 200, {"id": "goal-1", "revision": self.goal_revision})
            if path == "/api/v1/automations/automation-1":
                return response(404 if bob else 200, {"id": "automation-1", "revision": self.automation_revision})
            if path == "/api/v1/automations/automation-1/history":
                return response(404 if bob else 200, {"history": []})
            raise AssertionError(path)

        def post(self, path, headers=None, json=None):
            self.calls.append(("POST", path, headers, json))
            token = headers["Authorization"]
            bob = token.endswith("token-b")
            if path == "/api/v1/goals":
                return response(201, {"id": "goal-1", "revision": 1, "state": "active"})
            if path == "/api/v1/memory":
                return response(201, {"id": "memory-1", "version": 1})
            if path == "/api/v1/automations":
                return response(201, {"id": "automation-1", "revision": 1, "state": "active"})
            if path == "/api/v1/automations/automation-1/cancel":
                if bob:
                    return response(404, {"error": {"code": "not_found"}})
                self.automation_revision += 1
                return response(200, {"id": "automation-1", "revision": 2, "state": "cancelled"})
            if path == "/api/v1/goals/goal-1/cancel":
                if bob:
                    return response(404, {"error": {"code": "not_found"}})
                self.goal_revision += 1
                return response(200, {"id": "goal-1", "revision": 2, "state": "cancelled"})
            raise AssertionError(path)

        def patch(self, path, headers=None, json=None):
            self.calls.append(("PATCH", path, headers, json))
            if headers["Authorization"].endswith("token-b"):
                return response(404, {"error": {"code": "not_found"}})
            raise AssertionError(path)

        def put(self, path, headers=None, json=None):
            self.calls.append(("PUT", path, headers, json))
            if headers["Authorization"].endswith("token-b"):
                return response(404, {"error": {"code": "not_found"}})
            raise AssertionError(path)

        def delete(self, path, headers=None):
            self.calls.append(("DELETE", path, headers))
            if path == "/api/v1/memory/memory-1":
                if headers["Authorization"].endswith("token-b"):
                    return response(404, {"error": {"code": "not_found"}})
                return response(200, {"deleted": True})
            raise AssertionError(path)

    client = PersonalAgentClient()
    result = exercise.personal_agent_owner_isolation(client, "token-a", "token-b")
    assert result["status"] == "passed"
    assert "no Agent run" in result["evidence"]
    assert any(
        call[0] == "GET"
        and call[1] == "/api/v1/automations/automation-1/history"
        and call[2]["Authorization"].endswith("token-b")
        for call in client.calls
    )
    assert any(
        call[0] == "DELETE"
        and call[1] == "/api/v1/memory/memory-1"
        and call[2]["Authorization"].endswith("token-b")
        for call in client.calls
    )


def test_personal_agent_owner_isolation_fails_on_cross_owner_enumeration():
    class LeakyClient:
        def get(self, path, headers=None):
            if path == "/api/v1/memory":
                return response(200, {"enabled": True, "facts": [{"id": "memory-1"}]})
            if path == "/api/v1/goals/goal-1":
                return response(404, {"error": {"code": "not_found"}})
            raise AssertionError(path)

        def post(self, path, headers=None, json=None):
            if path == "/api/v1/goals":
                return response(201, {"id": "goal-1", "revision": 1, "state": "active"})
            if path == "/api/v1/memory":
                return response(201, {"id": "memory-1", "version": 1})
            raise AssertionError(path)

        def patch(self, path, headers=None, json=None):
            return response(404, {"error": {"code": "not_found"}})

    with pytest.raises(exercise.ExerciseFailure, match="enumerate account A's memory"):
        exercise.personal_agent_owner_isolation(LeakyClient(), "token-a", "token-b")


def test_owned_resource_manifest_is_strict(tmp_path):
    manifest = tmp_path / "resources.json"
    ids = {
        "agent_run_id": "11111111-1111-1111-1111-111111111111",
        "notification_id": "22222222-2222-2222-2222-222222222222",
        "action_id": "33333333-3333-3333-3333-333333333333",
        "artifact_id": "44444444-4444-4444-4444-444444444444",
        "connector_read_grant_id": "55555555-5555-5555-5555-555555555555",
        "connector_snapshot_id": "66666666-6666-6666-6666-666666666666",
    }
    manifest.write_text(json.dumps(ids), encoding="utf-8")
    assert exercise.owned_resource_manifest(manifest) == ids

    manifest.write_text(json.dumps(ids | {"token": "must-not-be-accepted"}), encoding="utf-8")
    with pytest.raises(exercise.ExerciseFailure, match="unexpected=token"):
        exercise.owned_resource_manifest(manifest)

    manifest.write_text(json.dumps({key: value for key, value in ids.items() if key != "action_id"}), encoding="utf-8")
    with pytest.raises(exercise.ExerciseFailure, match="missing=action_id"):
        exercise.owned_resource_manifest(manifest)


def test_remaining_owner_isolation_denies_cross_owner_surfaces():
    ids = {
        "agent_run_id": "11111111-1111-1111-1111-111111111111",
        "notification_id": "22222222-2222-2222-2222-222222222222",
        "action_id": "33333333-3333-3333-3333-333333333333",
        "artifact_id": "44444444-4444-4444-4444-444444444444",
        "connector_read_grant_id": "55555555-5555-5555-5555-555555555555",
        "connector_snapshot_id": "66666666-6666-6666-6666-666666666666",
    }

    class RemainingClient:
        def __init__(self):
            self.calls = []
            self.action = {
                "id": ids["action_id"],
                "state": "awaiting_approval",
                "preview_hash": "a" * 64,
            }

        @staticmethod
        def is_bob(headers):
            return headers["Authorization"].endswith("token-b")

        def get(self, path, headers=None):
            self.calls.append(("GET", path, headers))
            bob = self.is_bob(headers)
            if path == f"/api/v1/agent-runs/{ids['agent_run_id']}":
                return response(404 if bob else 200, {"id": ids["agent_run_id"], "state": "completed"})
            if path == "/api/v1/agent-runs":
                return response(200, {"runs": [] if bob else [{"id": ids["agent_run_id"]}]})
            if path == f"/api/v1/agent-runs/{ids['agent_run_id']}/events":
                return response(404 if bob else 200, {"events": [], "terminal": True})
            if path == "/api/v1/notifications":
                return response(
                    200,
                    {
                        "enabled": True,
                        "notifications": [] if bob else [{"id": ids["notification_id"]}],
                    },
                )
            if path == f"/api/v1/actions/{ids['action_id']}":
                return response(404 if bob else 200, self.action)
            if path == "/api/v1/actions":
                return response(200, {"actions": [] if bob else [self.action]})
            if path == "/api/v1/artifacts":
                return response(
                    200,
                    {
                        "artifacts": [] if bob else [{"id": ids["artifact_id"]}],
                        "attachments_enabled": False,
                        "document_sharing_enabled": False,
                    },
                )
            if path == f"/api/v1/artifacts/{ids['artifact_id']}/download":
                if bob:
                    return response(404, {"error": {"code": "not_found"}})
                return response(
                    200,
                    {
                        "filename": "artifact.txt",
                        "url": None,
                        "content_path": f"/api/v1/artifacts/{ids['artifact_id']}/content",
                    },
                )
            if path == f"/api/v1/artifacts/{ids['artifact_id']}/content":
                return response(404 if bob else 200, content=b"artifact")
            if path == "/api/v1/connector-read-grants":
                return response(
                    200,
                    {
                        "enabled": True,
                        "grants": [] if bob else [{"id": ids["connector_read_grant_id"]}],
                    },
                )
            if path == f"/api/v1/connector-read-grants/{ids['connector_read_grant_id']}/snapshots":
                return response(
                    404 if bob else 200,
                    {"snapshots": [] if bob else [{"id": ids["connector_snapshot_id"]}]},
                )
            if path == f"/api/v1/connector-read-grants/{ids['connector_read_grant_id']}/subscription":
                return response(404 if bob else 200, {"subscription": None})
            raise AssertionError(path)

        def post(self, path, headers=None, json=None):
            self.calls.append(("POST", path, headers, json))
            bob = self.is_bob(headers)
            if path in {
                f"/api/v1/agent-runs/{ids['agent_run_id']}/cancel",
                f"/api/v1/notifications/{ids['notification_id']}/read",
                f"/api/v1/actions/{ids['action_id']}/approve",
                f"/api/v1/actions/{ids['action_id']}/cancel",
            }:
                return response(404 if bob else 200, {"ok": True})
            raise AssertionError(path)

    client = RemainingClient()
    result = exercise.remaining_owner_isolation(client, "token-a", "token-b", ids)
    assert result["status"] == "passed"
    assert "action read/approval/cancel immutability" in result["evidence"]
    assert any(
        call[0] == "POST"
        and call[1].endswith("/approve")
        and call[2]["Authorization"].endswith("token-b")
        for call in client.calls
    )
    assert any(
        call[0] == "GET"
        and call[1].endswith("/snapshots")
        and call[2]["Authorization"].endswith("token-b")
        for call in client.calls
    )


def test_remaining_owner_isolation_fails_if_bob_can_enumerate_action():
    ids = {
        "agent_run_id": "11111111-1111-1111-1111-111111111111",
        "notification_id": "22222222-2222-2222-2222-222222222222",
        "action_id": "33333333-3333-3333-3333-333333333333",
        "artifact_id": "44444444-4444-4444-4444-444444444444",
        "connector_read_grant_id": "55555555-5555-5555-5555-555555555555",
        "connector_snapshot_id": "66666666-6666-6666-6666-666666666666",
    }

    class LeakyActionClient:
        @staticmethod
        def is_bob(headers):
            return headers["Authorization"].endswith("token-b")

        def get(self, path, headers=None):
            bob = self.is_bob(headers)
            if path == f"/api/v1/agent-runs/{ids['agent_run_id']}":
                return response(404 if bob else 200, {"id": ids["agent_run_id"]})
            if path == "/api/v1/agent-runs":
                return response(200, {"runs": []})
            if path == f"/api/v1/agent-runs/{ids['agent_run_id']}/events":
                return response(404, {"error": {"code": "not_found"}})
            if path == "/api/v1/notifications":
                return response(
                    200,
                    {"enabled": True, "notifications": [] if bob else [{"id": ids["notification_id"]}]},
                )
            if path == f"/api/v1/actions/{ids['action_id']}":
                return response(
                    404 if bob else 200,
                    {"id": ids["action_id"], "state": "awaiting_approval", "preview_hash": "a" * 64},
                )
            if path == "/api/v1/actions":
                return response(200, {"actions": [{"id": ids["action_id"]}]})
            raise AssertionError(path)

        def post(self, path, headers=None, json=None):
            return response(404, {"error": {"code": "not_found"}})

    with pytest.raises(exercise.ExerciseFailure, match="enumerate account A's action"):
        exercise.remaining_owner_isolation(
            LeakyActionClient(), "token-a", "token-b", ids
        )
