"""Keyed Writing uploads serialize on the existing PostgreSQL owner lock."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from threading import Barrier

import pytest

pytest.importorskip("sqlalchemy")
pytestmark = [pytest.mark.coworker_integration, pytest.mark.skipif(
    not os.getenv("SHUDDHO_TEST_POSTGRES_URL"), reason="Dedicated PostgreSQL test database required",
)]

from sqlalchemy import func, select

from test_coworker_postgres import owner, repository
from services.coworker.errors import CoworkerError
from services.coworker.models import Account, AuditEvent, Document, DocumentVersion
from services.coworker.schemas import UploadRequest


def test_concurrent_identical_upload_initializations_allocate_one_private_version(repository):
    owner_id = owner(repository)
    body = "Concurrent বাংলা copy".encode()
    request = UploadRequest(filename="same-edit.txt", byte_size=len(body), sha256=hashlib.sha256(body).hexdigest())
    barrier = Barrier(6)

    def initialize(_):
        barrier.wait(timeout=10)
        return repository.create_upload(owner_id, request, "same-writing-attempt")

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(initialize, range(6)))
    assert len({item["id"] for item in results}) == 1
    assert len({item["version_id"] for item in results}) == 1
    with repository.sessions() as db:
        assert db.scalar(select(func.count()).select_from(Document).where(Document.owner_id == owner_id)) == 1
        assert db.scalar(select(func.count()).select_from(DocumentVersion).where(DocumentVersion.owner_id == owner_id)) == 1
        assert db.scalar(select(func.count()).select_from(AuditEvent).where(AuditEvent.owner_id == owner_id, AuditEvent.action == "upload_initialized")) == 1
        assert db.get(Account, owner_id).storage_bytes == len(body)


def test_concurrent_different_upload_bindings_conflict_without_a_second_charge(repository):
    owner_id = owner(repository)
    barrier = Barrier(2)

    def initialize(text):
        body = text.encode()
        request = UploadRequest(filename="changed-edit.txt", byte_size=len(body), sha256=hashlib.sha256(body).hexdigest())
        barrier.wait(timeout=10)
        try:
            return repository.create_upload(owner_id, request, "conflicting-writing-attempt")
        except CoworkerError as error:
            return error

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(initialize, ["original", "changed contents"]))
    accepted = [item for item in results if isinstance(item, dict)]
    conflicts = [item for item in results if isinstance(item, CoworkerError)]
    assert len(accepted) == len(conflicts) == 1
    assert conflicts[0].code == "idempotency_conflict"
    with repository.sessions() as db:
        assert db.scalar(select(func.count()).select_from(Document).where(Document.owner_id == owner_id)) == 1
        assert db.get(Account, owner_id).storage_bytes == accepted[0]["byte_size"]
