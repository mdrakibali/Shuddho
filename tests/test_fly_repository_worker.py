"""Fly repository execution: immutable admission and real local runner supervision.

Local subprocess tests replace namespace launch only; they do not claim hosted
isolation. The exact bubblewrap/container boundary is qualified separately.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
import shutil
import subprocess
import sys
from uuid import uuid4

import pytest
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from test_coworker import account, ISSUER
from test_sandbox_control_plane import enable_sandbox, completion_observation, create_session
from services.coworker.errors import CoworkerError
from services.coworker.config import Settings
from services.coworker.container import Container
from services.coworker.migrate import upgrade
from services.coworker.fly_workspace import canonical_sha256
from services.coworker.models import (
    Document, DocumentVersion, FlyWorkspaceManifest, Project, ProjectResource,
    SandboxExecution, SandboxSession, Workspace, utcnow,
)
from services.coworker.sandbox import _build_repository_test_source
from services.coworker.sandbox_schemas import SandboxExecutionCreate, SandboxWorkerClaim, SandboxWorkerCompletion
from scripts import sandbox_worker as worker


CONTRACT = "bwrap-python311-unittest-v2"
PASSING = "import unittest\nfrom app import add\nclass Addition(unittest.TestCase):\n    def test_sum(self):\n        self.assertEqual(add(2, 3), 5)\n"


@pytest.fixture(scope="module")
def migrated_template(tmp_path_factory):
    path = tmp_path_factory.mktemp("fly-worker-schema") / "template.sqlite3"
    upgrade(f"sqlite:///{path}")
    return path


@pytest.fixture
def container(tmp_path, migrated_template):
    database = tmp_path / "workspace.sqlite3"
    shutil.copy2(migrated_template, database)
    result = Container.create(Settings(database_url=f"sqlite:///{database}", auth_issuer=ISSUER,
        environment="development", storage_backend="local", local_storage_path=tmp_path / "objects"))
    yield result
    result.repository.sessions.kw["bind"].dispose()


def _repository_workspace(container):
    settings = replace(enable_sandbox(container), fly_repository_execution_enabled=True)
    container.settings = container.sandbox.settings = settings
    owner = account(container)
    project_id = str(uuid4())
    contents = {"app.py": "def add(a, b):\n    return a + b\n", "test_app.py": PASSING}
    entries = []
    with container.repository.sessions.begin() as db:
        workspace_id = db.scalar(select(Workspace.id).where(Workspace.owner_id == owner))
        db.add(Project(id=project_id, owner_id=owner, idempotency_key=str(uuid4()),
                       fingerprint="f" * 64, name="Private Python tests"))
        db.flush()
        for path, content in sorted(contents.items()):
            document_id, version_id = str(uuid4()), str(uuid4())
            raw = content.encode()
            digest = hashlib.sha256(raw).hexdigest()
            object_key = f"{owner}/inputs/{document_id}/{version_id}.txt"
            container.storage.put(object_key, raw, "text/plain")
            db.add(Document(id=document_id, owner_id=owner, workspace_id=workspace_id, filename=path))
            db.flush()
            db.add(DocumentVersion(id=version_id, document_id=document_id, owner_id=owner,
                version=1, kind="txt", byte_size=len(raw), sha256=digest,
                object_key=object_key, state="uploaded", expires_at=utcnow() + timedelta(hours=1)))
            db.add(ProjectResource(project_id=project_id, owner_id=owner,
                resource_type="document", resource_id=document_id))
            entries.append({"path": path, "document_id": document_id, "version_id": version_id,
                "sha256": digest, "byte_size": len(raw), "origin": None})
        digest = canonical_sha256({"repository": "owner/repo", "branch": "main",
            "commit_sha": "a" * 40, "files": entries})
        db.add(FlyWorkspaceManifest(id=str(uuid4()), owner_id=owner, project_id=project_id,
            revision=1, repository="owner/repo", branch="main", commit_sha="a" * 40,
            files=entries, sha256=digest))
    return {"container": container, "owner": owner, "project_id": project_id,
            "digest": digest, "entries": entries,
            "files": [{"path": path, "content": value} for path, value in contents.items()],
            "runners": [{"kind": "python_unittest", "files": ["test_app.py"]}]}


@pytest.fixture
def repository(container):
    return _repository_workspace(container)


def prepare(repository, *, files=None, runners=None, key="fly-tests-once"):
    r = repository
    return r["container"].sandbox.prepare_repository_execution(r["owner"], r["project_id"],
        1, r["digest"], None, files or r["files"], runners or r["runners"], key)


def claim(repository):
    return repository["container"].sandbox.claim_executions("qualified-worker", 1,
        ["python", "repository_test"], CONTRACT)


def receipt(**changes):
    return {"version": 1, "profile": "python_unittest", "tests_run": 1,
        "failures": 0, "errors": 0, "skipped": 0, "outcome": "passed", **changes}


def observation(**changes):
    return {**completion_observation(), "executor_contract": CONTRACT,
        "repository_test": receipt(), "attempt": 1, **changes}


def test_positive_repository_report_never_becomes_verified_test_evidence(repository):
    prepared = prepare(repository)
    assert len(claim(repository)) == 1
    result = repository["container"].sandbox.complete_execution(
        "qualified-worker", prepared["execution"]["id"], observation())
    assert result["state"] == "succeeded"  # The process completed with exit zero.
    assert result["result"]["test_result_verified"] is False
    assert result["result"]["test_evidence_trust"] == "untrusted_framework_report"


def mutate_source(repository, mutation):
    r = repository
    with r["container"].repository.sessions.begin() as db:
        version = db.get(DocumentVersion, r["entries"][0]["version_id"])
        if mutation == "expired":
            version.expires_at = utcnow() - timedelta(seconds=1)
        elif mutation == "deleted":
            db.get(Document, version.document_id).deleted = True
        elif mutation == "unlinked":
            db.delete(db.get(ProjectResource, (r["project_id"], "document", version.document_id)))
        elif mutation == "bytes":
            r["container"].storage.put(version.object_key, b"tampered", "text/plain")
        elif mutation == "manifest":
            manifest = db.scalar(select(FlyWorkspaceManifest).where(FlyWorkspaceManifest.project_id == r["project_id"]))
            manifest.revision += 1


def test_repository_admission_matches_supplied_bytes_to_live_manifest(repository):
    files = [dict(item) for item in repository["files"]]
    files[0]["content"] = "print('different snapshot')\n"
    with pytest.raises(CoworkerError) as denied:
        prepare(repository, files=files)
    assert denied.value.code == "fly_repository_source_mismatch"
    with repository["container"].repository.sessions() as db:
        assert db.scalar(select(SandboxExecution)) is None


def test_repository_replay_does_not_wait_on_worker_session_under_workspace_lock(repository):
    """A replay must not request the inverse of the worker's row-lock order.

    SQLite ignores FOR UPDATE, so enforce this conflicting lock request at the
    ORM boundary. This is a deterministic lock-intent regression, not a claim
    that SQLite reproduces PostgreSQL deadlocks.
    """
    prepared = prepare(repository)
    claimed = claim(repository)[0]
    workspace_locked = False

    def reject_inverted_wait(state):
        nonlocal workspace_locked
        statement = state.statement
        if not state.is_select or getattr(statement, "_for_update_arg", None) is None:
            return
        entities = {item.get("entity") for item in statement.column_descriptions}
        if Project in entities or FlyWorkspaceManifest in entities:
            workspace_locked = True
        if workspace_locked and (SandboxSession in entities or SandboxExecution in entities):
            raise RuntimeError("Admission waits on a worker row while holding the workspace row")

    event.listen(Session, "do_orm_execute", reject_inverted_wait)
    try:
        replay = prepare(repository)
    finally:
        event.remove(Session, "do_orm_execute", reject_inverted_wait)

    assert workspace_locked
    assert replay["idempotent"] is True
    assert replay["session_id"] == prepared["session_id"]
    assert replay["execution"]["id"] == claimed["id"]
    assert replay["execution"]["state"] == "running"
    assert repository["container"].sandbox.worker_control(
        "qualified-worker", claimed["id"], attempt=claimed["attempt"],
    )["action"] == "continue"
    with repository["container"].repository.sessions() as db:
        assert len(db.scalars(select(SandboxExecution)).all()) == 1


@pytest.mark.parametrize("mutation", ["expired", "deleted", "unlinked", "bytes"])
def test_repository_admission_revalidates_source_versions(repository, mutation):
    mutate_source(repository, mutation)
    with pytest.raises(CoworkerError):
        prepare(repository)


@pytest.mark.parametrize("profile", ["node_test", "node_ts_test"])
def test_repository_rejects_unqualified_node_profiles(repository, profile):
    with pytest.raises(CoworkerError) as denied:
        prepare(repository, runners=[{"kind": profile, "files": ["test_app.py"]}])
    assert denied.value.code == "fly_test_runner_invalid"


def test_repository_claim_requires_versioned_contract_and_preserves_python_workers(repository):
    prepared = prepare(repository)
    sandbox = repository["container"].sandbox
    assert sandbox.claim_executions("legacy") == []
    assert sandbox.claim_executions("old-repository", 1, ["python", "repository_test"]) == []
    result = claim(repository)
    assert len(result) == 1 and result[0]["id"] == prepared["execution"]["id"]
    assert result[0]["policy"]["executor"]["contract"] == CONTRACT
    assert SandboxWorkerClaim(worker_id="legacy").repository_executor_contract is None


@pytest.mark.parametrize("mutation", ["expired", "deleted", "unlinked", "bytes", "manifest"])
@pytest.mark.parametrize("boundary", ["claim", "control", "complete"])
def test_repository_rechecks_live_sources_at_every_boundary(repository, mutation, boundary):
    prepared = prepare(repository)
    execution_id = prepared["execution"]["id"]
    if boundary != "claim":
        assert claim(repository)
    mutate_source(repository, mutation)
    sandbox = repository["container"].sandbox
    if boundary == "claim":
        assert claim(repository) == []
    elif boundary == "control":
        assert sandbox.worker_control("qualified-worker", execution_id, attempt=1)["action"] == "stop"
    else:
        with pytest.raises(CoworkerError):
            sandbox.complete_execution("qualified-worker", execution_id, observation())
    with repository["container"].repository.sessions() as db:
        execution = db.get(SandboxExecution, execution_id)
        assert execution.state == "failed"
        assert execution.request_spec == {"source_scrubbed": True}
        assert execution.lease_until is None
        assert db.get(SandboxSession, prepared["session_id"]).state == "failed"


def test_repository_results_preserve_exact_workspace_and_runner_evidence(repository):
    prepared = prepare(repository)
    assert prepare(repository)["idempotent"] is True
    assert claim(repository)
    result = repository["container"].sandbox.complete_execution("qualified-worker",
        prepared["execution"]["id"], observation(stdout="ran one test\n"))
    assert result["state"] == "succeeded"
    assert result["fly_manifest_sha256"] == repository["digest"]
    assert result["fly_workspace_revision"] == 1
    assert result["result"]["repository_test"]["tests_run"] == 1
    assert result["result"]["test_runners"] == repository["runners"]
    assert result["result"]["stdout_sha256"] == hashlib.sha256(b"ran one test\n").hexdigest()
    assert prepare(repository)["execution"]["id"] == result["id"]


@pytest.mark.parametrize("invalid", [None, receipt(tests_run=0), receipt(tests_run=True),
    receipt(failures=1), receipt(skipped=1), receipt(outcome="failed")])
def test_repository_zero_exit_requires_valid_positive_test_evidence(repository, invalid):
    prepared = prepare(repository)
    assert claim(repository)
    with pytest.raises(CoworkerError) as denied:
        repository["container"].sandbox.complete_execution("qualified-worker",
            prepared["execution"]["id"], observation(repository_test=invalid))
    assert denied.value.code == "sandbox_repository_result_invalid"


def test_repository_cancellation_and_lost_lease_reject_late_success(repository):
    prepared = prepare(repository)
    assert claim(repository)
    repository["container"].sandbox.cancel(repository["owner"], prepared["session_id"])
    with pytest.raises(CoworkerError):
        repository["container"].sandbox.complete_execution("qualified-worker",
            prepared["execution"]["id"], observation())
    with repository["container"].repository.sessions() as db:
        assert db.get(SandboxExecution, prepared["execution"]["id"]).state == "cancelled"


@pytest.mark.parametrize("boundary", ["control", "complete", "fail"])
def test_repository_reclaimed_same_worker_rejects_old_attempt(repository, boundary):
    prepared = prepare(repository)
    execution_id = prepared["execution"]["id"]
    assert claim(repository)[0]["attempt"] == 1
    with repository["container"].repository.sessions.begin() as db:
        db.get(SandboxExecution, execution_id).lease_until = utcnow() - timedelta(seconds=1)
    assert claim(repository)[0]["attempt"] == 2
    sandbox = repository["container"].sandbox
    with pytest.raises(CoworkerError) as denied:
        if boundary == "complete":
            sandbox.complete_execution("qualified-worker", execution_id, observation(attempt=1))
        elif boundary == "control":
            sandbox.worker_control("qualified-worker", execution_id, attempt=1)
        else:
            sandbox.fail_execution("qualified-worker", execution_id, "sandbox_timeout", True, attempt=1)
    assert denied.value.code == "sandbox_worker_claim_invalid"
    with repository["container"].repository.sessions() as db:
        assert db.get(SandboxExecution, execution_id).state == "running"


def local_repository_launch(monkeypatch):
    observed = {}
    def build(source_path, scratch_path, policy, **kwargs):
        repository_path = kwargs["repository_path"]
        observed.update(source=source_path, scratch=scratch_path, repository=repository_path)
        launcher = [str(kwargs["launcher_path"])] if kwargs.get("launcher_path") else []
        return [sys.executable, "-I", "-S", "-B", *launcher, str(source_path),
            str(repository_path), str(scratch_path / "shuddho-repository-result.json")]
    monkeypatch.setattr(worker, "build_bwrap_command", build)
    return observed


def execute_context_fixture(repository, monkeypatch, files, selected, *, kind="repository_test"):
    """Exercise the real supervisor and cwd contract without claiming isolation."""
    observed = {}
    build_command = worker.build_bwrap_command
    wrapper = ("import os, runpy, sys\n"
               "os.chdir(sys.argv[1])\n"
               "sys.argv = sys.argv[2:]\n"
               "runpy.run_path(sys.argv[0], run_name='__main__')\n")
    def build(source_path, scratch_path, policy, **kwargs):
        command = build_command(source_path, scratch_path, policy, **kwargs)
        cwd = command[command.index("--chdir") + 1]
        mapped_cwd = {"/work": source_path.parent, "/repo": kwargs.get("repository_path")}[cwd]
        observed.update(source=source_path, scratch=scratch_path, cwd=cwd)
        local = [sys.executable, "-I", "-S", "-B", "-c", wrapper,
                 str(mapped_cwd), str(kwargs["launcher_path"]), str(source_path)]
        if kind == "repository_test":
            local.extend([str(kwargs["repository_path"]), str(scratch_path / "shuddho-repository-result.json")])
        return local
    monkeypatch.setattr(worker, "build_bwrap_command", build)
    policy = repository["container"].sandbox._repository_policy()
    if kind == "repository_test":
        source = _build_repository_test_source(
            [{"path": path, "content": content} for path, content in files.items()],
            [{"kind": "python_unittest", "files": selected}], 5)
    else:
        source = files["main.py"]
        policy = dict(policy, executor=dict(policy["executor"], contract=worker.PYTHON_EXECUTOR_CONTRACT))
    completions = []
    class Client:
        def post(self, path, value):
            if path.endswith("/control"):
                return {"action": "continue"}
            assert path.endswith("/complete")
            assert not observed["source"].parent.exists()
            assert not observed["scratch"].exists()
            completions.append(value)
            return {}
    worker.execute_claim(Client(), "qualified-worker", {
        "id": "repository-context", "kind": kind, "runtime": "python311", "attempt": 1,
        "purpose": "code_task", "source": source, "source_bytes": len(source.encode()),
        "source_sha256": hashlib.sha256(source.encode()).hexdigest(), "policy": policy,
    }, "/usr/bin/bwrap")
    assert len(completions) == 1
    SandboxWorkerCompletion.model_validate(completions[0])
    return completions[0], observed


@pytest.mark.parametrize("files, selected", [
    ({"tests/__init__.py": "# Test package.\n", "tests/unit/__init__.py": "# Nested package.\n",
      "tests/helper.py": "VALUE = 42\n", "tests/unit/test_value.py":
          "import unittest\nfrom ..helper import VALUE\n"
          "class Value(unittest.TestCase):\n def test_value(self):\n  self.assertEqual(VALUE, 42)\n"},
     "tests/unit/test_value.py"),
    ({"data/value.txt": "42\n", "test_value.py":
          "import unittest\nfrom pathlib import Path\n"
          "class Value(unittest.TestCase):\n def test_value(self):\n"
          "  self.assertEqual(Path('data/value.txt').read_text(), '42\\n')\n"},
     "test_value.py"),
], ids=["package-relative-import", "repository-relative-data"])
def test_repository_runner_preserves_file_context(repository, monkeypatch, tmp_path, files, selected):
    reference = tmp_path / "reference"
    reference.mkdir()
    for relative, content in files.items():
        target = reference / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    ordinary = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover"],
        cwd=reference, text=True, capture_output=True, timeout=10, check=False)
    assert ordinary.returncode == 0 and "Ran 1 test" in ordinary.stderr, ordinary.stderr
    result, observed = execute_context_fixture(repository, monkeypatch, files, [selected])
    assert result["exit_code"] == 0, result
    assert result["repository_test"] == receipt()
    assert observed["cwd"] == "/repo"


@pytest.mark.parametrize("cached_name, decoy_path", [
    ("tests.test_selected", "decoy.py"), ("tests", "decoy/__init__.py"),
], ids=["selected-module", "parent-package"])
def test_repository_runner_rejects_foreign_cached_origins(repository, monkeypatch, cached_name, decoy_path):
    seed = ("import importlib.util, pathlib, sys\n"
            f"spec = importlib.util.spec_from_file_location({cached_name!r}, pathlib.Path(__file__).parent / {decoy_path!r})\n"
            "module = importlib.util.module_from_spec(spec)\n"
            f"sys.modules[{cached_name!r}] = module\n"
            "spec.loader.exec_module(module)\n")
    files = {"test_seed.py": seed, decoy_path: "# A different source was already imported.\n",
        "tests/__init__.py": "# Test package.\n",
        "tests/test_selected.py": "import unittest\nprint('SELECTED_BODY_EXECUTED')\n"
            "class Selected(unittest.TestCase):\n def test_selected(self):\n  self.assertTrue(True)\n"}
    result, _ = execute_context_fixture(repository, monkeypatch, files, ["test_seed.py", "tests/test_selected.py"])
    assert result["exit_code"] != 0, result
    assert result["repository_test"]["outcome"] == "failed"
    assert result["repository_test"]["errors"] == 1
    assert "SELECTED_BODY_EXECUTED" not in result["stdout"]


def test_repository_runner_accepts_matching_cached_package_and_module(repository, monkeypatch):
    files = {"tests/__init__.py": "from . import test_selected\n", "tests/helper.py": "VALUE = 42\n",
        "tests/test_selected.py": "import builtins, unittest\nfrom .helper import VALUE\n"
            "assert not getattr(builtins, '_selected_loaded', False), 'Selected module executed twice'\n"
            "builtins._selected_loaded = True\n"
            "class Selected(unittest.TestCase):\n def test_selected(self):\n  self.assertEqual(VALUE, 42)\n"}
    result, _ = execute_context_fixture(repository, monkeypatch, files, ["tests/test_selected.py"])
    assert result["exit_code"] == 0, result
    assert result["repository_test"] == receipt()


@pytest.mark.parametrize("selected", ["test odd-name.py", "loose/test-file.py", "test.case.py"])
def test_repository_runner_selects_only_explicit_files_with_arbitrary_names(repository, monkeypatch, selected):
    files = {selected: "import unittest\nclass Selected(unittest.TestCase):\n"
            " def test_selected(self):\n  self.assertTrue(True)\n",
        "test_unselected.py": "raise AssertionError('Unselected test module imported')\n"}
    result, _ = execute_context_fixture(repository, monkeypatch, files, [selected])
    assert result["exit_code"] == 0, result
    assert result["repository_test"] == receipt()


def test_direct_python_keeps_work_directory(repository, monkeypatch):
    result, observed = execute_context_fixture(repository, monkeypatch, {
        "main.py": "from pathlib import Path\nassert Path('main.py').is_file()\nprint('WORK_DIRECTORY_OK')\n",
    }, [], kind="python")
    assert observed["cwd"] == "/work"
    assert result["exit_code"] == 0, result
    assert "WORK_DIRECTORY_OK" in result["stdout"]
    assert "repository_test" not in result


@pytest.mark.parametrize("kind", ["repository_test", "python"])
def test_worker_bootstraps_with_same_uid_siblings_then_blocks_project_processes(repository, monkeypatch, kind):
    # These checks run immediately when untrusted source is loaded, including
    # legacy Python. Seccomp now rejects fork with EPERM before NPROC's EAGAIN;
    # hard NPROC=1 is also asserted. An unexpected child must still be reaped.
    source = ("import errno, os, resource\n"
              "assert resource.getrlimit(resource.RLIMIT_NPROC) == (1, 1)\n"
              "try:\n"
              " child = os.fork()\n"
              "except OSError as error:\n"
              " assert error.errno == errno.EPERM\n"
              "else:\n"
              " if child == 0: os._exit(0)\n"
              " os.waitpid(child, 0)\n"
              " raise AssertionError('Project process creation was allowed')\n"
              "import unittest\n"
              "class Limits(unittest.TestCase):\n"
              " def test_hard_limit_cannot_be_raised(self):\n"
              "  with self.assertRaises(ValueError):\n"
              "   resource.setrlimit(resource.RLIMIT_NPROC, (2, 2))\n")
    payload = (_build_repository_test_source(
        [{"path": "test_app.py", "content": source}], repository["runners"], 5)
        if kind == "repository_test" else source)
    observed = {}
    # Replace only namespace launch: a real trusted setup fork must work while
    # unrelated processes share the host UID, before the immutable launcher
    # lowers both process limits. RLIMIT_NPROC is not scoped to a container.
    wrapper = ("import os, runpy, sys\n"
               "child = os.fork()\n"
               "if child == 0: os._exit(0)\n"
               "assert os.waitpid(child, 0)[1] == 0\n"
               "sys.argv = sys.argv[1:]\n"
               "runpy.run_path(sys.argv[0], run_name='__main__')\n")
    def build(source_path, scratch_path, policy, **kwargs):
        observed.update(source=source_path, scratch=scratch_path)
        command = [sys.executable, "-I", "-S", "-B", "-c", wrapper,
                   str(kwargs["launcher_path"]), str(source_path)]
        if kind == "repository_test":
            command.extend([str(kwargs["repository_path"]), str(scratch_path / "shuddho-repository-result.json")])
        return command
    monkeypatch.setattr(worker, "build_bwrap_command", build)
    completions = []
    class Client:
        def post(self, path, value):
            if path.endswith("/control"):
                return {"action": "continue"}
            completions.append(value)
            return {}
    policy = repository["container"].sandbox._repository_policy()
    if kind == "python":
        policy = dict(policy, executor=dict(policy["executor"], contract=worker.PYTHON_EXECUTOR_CONTRACT))
    siblings = []
    try:
        for _ in range(12):
            siblings.append(subprocess.Popen(
                [sys.executable, "-I", "-S", "-c", "import sys; sys.stdin.buffer.read()"],
                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            ))
        worker.execute_claim(Client(), "qualified-worker", {
            "id": "setup-then-inner-limit", "kind": kind, "runtime": "python311", "attempt": 1,
            "purpose": "code_task", "source": payload, "source_bytes": len(payload.encode()),
            "source_sha256": hashlib.sha256(payload.encode()).hexdigest(), "policy": policy,
        }, "/usr/bin/bwrap")
    finally:
        for sibling in siblings:
            sibling.stdin.close()
        for sibling in siblings:
            try:
                sibling.wait(timeout=5)
            except subprocess.TimeoutExpired:
                sibling.kill()
                sibling.wait(timeout=5)
    assert completions[0]["exit_code"] == 0, completions[0]
    if kind == "repository_test":
        assert completions[0]["repository_test"]["tests_run"] == 1
    else:
        assert "repository_test" not in completions[0]
    assert not observed["source"].parent.exists() and not observed["scratch"].exists()


@pytest.mark.parametrize("source, expected, count", [
    (PASSING, "passed", 1),
    (PASSING.replace(", 5)", ", 99)"), "failed", 1),
    ("# no cases\n", "failed", 0),
    ("", "failed", 0),
    ("raise SystemExit(0)\n", "failed", 0),
])
def test_real_python_profile_reports_cases_and_never_passes_zero_tests(repository, monkeypatch, source, expected, count):
    files = [{"path": "app.py", "content": "def add(a, b):\n    return a + b\n"},
        {"path": "package/__init__.py", "content": ""},
        {"path": "test_app.py", "content": source}]
    payload = _build_repository_test_source(files, repository["runners"], 5)
    policy = repository["container"].sandbox._repository_policy()
    claim_data = {"id": "local-test", "kind": "repository_test", "runtime": "python311", "attempt": 1,
        "purpose": "code_task", "source": payload, "source_bytes": len(payload.encode()),
        "source_sha256": hashlib.sha256(payload.encode()).hexdigest(), "policy": policy}
    observed = local_repository_launch(monkeypatch)
    completions = []
    class Client:
        def post(self, path, value):
            if path.endswith("/control"):
                return {"action": "continue"}
            assert path.endswith("/complete")
            assert not observed["source"].parent.exists()
            assert not observed["scratch"].exists()
            completions.append(value)
            return {}
    worker.execute_claim(Client(), "qualified-worker", claim_data, "/usr/bin/bwrap")
    result = completions[0]["repository_test"]
    assert result["tests_run"] == count
    assert result["outcome"] == expected
    assert (completions[0]["exit_code"] == 0) is (expected == "passed")
    SandboxWorkerCompletion.model_validate(completions[0])


def test_printed_success_without_dedicated_runner_receipt_cannot_pass(repository, monkeypatch):
    files = [{"path": "test_app.py", "content": "import os\nprint('FLY_TESTS_RESULT=passed', flush=True)\nos._exit(0)\n"}]
    source = _build_repository_test_source(files, repository["runners"], 5)
    local_repository_launch(monkeypatch)
    claim_data = {"id": "forged-log", "kind": "repository_test", "runtime": "python311", "attempt": 1,
        "purpose": "code_task", "source": source, "source_bytes": len(source.encode()),
        "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
        "policy": repository["container"].sandbox._repository_policy()}
    class Client:
        def post(self, path, value):
            assert path.endswith("/control"), "A forged log must not publish completion"
            return {"action": "continue"}
    with pytest.raises(worker.WorkerError, match="sandbox_repository_result_invalid"):
        worker.execute_claim(Client(), "qualified-worker", claim_data, "/usr/bin/bwrap")


def test_no_test_module_forgery_remains_an_unverified_framework_report(repository, monkeypatch):
    # There are deliberately no tests. Arbitrary Python in the framework's
    # interpreter can forge this report. The API must never authenticate it.
    forged = ("import json, os, pathlib, sys\n"
              "pathlib.Path(sys.argv[2]).write_text(json.dumps(" + repr(receipt()) + "))\n"
              "os._exit(0)\n")
    raw = forged.encode()
    digest = hashlib.sha256(raw).hexdigest()
    container = repository["container"]
    with container.repository.sessions.begin() as db:
        manifest = db.scalar(select(FlyWorkspaceManifest).where(FlyWorkspaceManifest.project_id == repository["project_id"]))
        entries = [dict(item) for item in manifest.files]
        entry = next(item for item in entries if item["path"] == "test_app.py")
        version = db.get(DocumentVersion, entry["version_id"])
        container.storage.put(version.object_key, raw, "text/plain")
        version.sha256, version.byte_size = digest, len(raw)
        entry.update(sha256=digest, byte_size=len(raw))
        manifest.files = entries
        manifest.sha256 = canonical_sha256({"repository": manifest.repository, "branch": manifest.branch,
            "commit_sha": manifest.commit_sha, "files": entries})
        repository["digest"] = manifest.sha256
    repository["files"] = [{"path": item["path"], "content": forged if item["path"] == "test_app.py" else item["content"]}
                            for item in repository["files"]]
    prepared = prepare(repository)
    execution_id = prepared["execution"]["id"]
    claim_data = claim(repository)[0]
    local_repository_launch(monkeypatch)
    class Client:
        def post(self, path, payload):
            if path.endswith("/control"):
                return container.sandbox.worker_control("qualified-worker", execution_id, attempt=payload["attempt"])
            return container.sandbox.complete_execution("qualified-worker", execution_id, payload)
    worker.execute_claim(Client(), "qualified-worker", claim_data, "/usr/bin/bwrap")
    with container.repository.sessions() as db:
        execution = db.get(SandboxExecution, execution_id)
        assert execution.state == "succeeded"  # Process completion, not test verification.
        assert execution.result["repository_test"]["tests_run"] == 1  # A forged self-report.
        assert execution.result["test_result_verified"] is False
        assert execution.result["test_evidence_trust"] == "untrusted_framework_report"


def test_repository_namespace_mounts_snapshot_readonly_without_node(repository, tmp_path):
    source, scratch, files = tmp_path / "main.py", tmp_path / "scratch", tmp_path / "repository"
    source.write_text("pass\n")
    scratch.mkdir(); files.mkdir()
    command = worker.build_bwrap_command(source, scratch, repository["container"].sandbox._repository_policy(),
        repository_path=files)
    mounts = [tuple(command[i:i + 3]) for i, part in enumerate(command) if part in {"--bind", "--ro-bind", "--ro-bind-try"}]
    assert ("--ro-bind", str(files.resolve()), "/repo") in mounts
    assert not any(mount[1] == "/usr/local" for mount in mounts)
    assert "--unshare-net" in command and "--clearenv" in command


def test_namespace_root_and_device_mounts_are_readonly_with_no_supervisor_proc(repository, tmp_path):
    source, scratch, files, launcher = (tmp_path / name for name in ("main.py", "scratch", "repository", "launcher.py"))
    source.write_text("pass\n")
    launcher.write_text(worker.ISOLATED_PYTHON_LAUNCHER)
    scratch.mkdir(); files.mkdir()
    command = worker.build_bwrap_command(source, scratch, repository["container"].sandbox._repository_policy(),
        repository_path=files, launcher_path=launcher)
    options = command[:command.index("--")]
    assert "--proc" not in options, "A fresh procfs cannot bypass Docker's protected system paths"
    assert ("--dir", "/proc") in list(zip(options, options[1:]))
    assert options[-6:] == ["--remount-ro", "/dev/pts", "--remount-ro", "/dev", "--remount-ro", "/"]
    mounts = [tuple(options[i:i + 3]) for i, part in enumerate(options) if part in {"--bind", "--ro-bind", "--ro-bind-try"}]
    assert [mount for mount in mounts if mount[0] == "--bind"] == [("--bind", str(scratch.resolve()), "/tmp")]
    assert not any(mount[1] == "/proc" for mount in mounts)


def _run_inner_launcher(tmp_path, source, *, prefix=""):
    """Real local seccomp process; this does not qualify namespace isolation."""
    launcher = tmp_path / "launcher.py"
    candidate = tmp_path / "candidate.py"
    launcher.write_text(prefix + worker.ISOLATED_PYTHON_LAUNCHER, encoding="utf-8")
    candidate.write_text(source, encoding="utf-8")
    return subprocess.run([sys.executable, "-I", "-S", "-B", str(launcher), str(candidate)],
        capture_output=True, text=True, timeout=5, check=False)


def test_inner_launcher_denies_namespace_syscalls_after_an_additional_allow_all_filter(tmp_path):
    result = _run_inner_launcher(tmp_path, r'''
import ctypes, errno, json, os
libc = ctypes.CDLL(None, use_errno=True)
assert libc.prctl(39, 0, 0, 0, 0) == 1, "no-new-privileges was not installed"
assert libc.prctl(21, 0, 0, 0, 0) == 2, "seccomp filter was not installed"
class Instruction(ctypes.Structure):
    _fields_ = [("code", ctypes.c_ushort), ("jt", ctypes.c_ubyte), ("jf", ctypes.c_ubyte), ("k", ctypes.c_uint)]
class Program(ctypes.Structure):
    _fields_ = [("length", ctypes.c_ushort), ("filter", ctypes.POINTER(Instruction))]
allow = (Instruction * 1)(Instruction(0x06, 0, 0, 0x7fff0000))
assert libc.prctl(22, 2, ctypes.byref(Program(1, allow)), 0, 0) == 0
native = os.uname().machine
calls = {"x86_64": {"unshare": 272, "setns": 308}, "aarch64": {"unshare": 97, "setns": 268}}[native]
calls.update(io_uring_setup=425, io_uring_enter=426, io_uring_register=427,
             clone3=435, open_tree=428, fsopen=430, pidfd_getfd=438, mount_setattr=442)
observed = {}
for name, number in calls.items():
    ctypes.set_errno(0)
    # Invalid inert operands cannot create a namespace/process/mount even if
    # the regression returns. The inner filter must deny before validation.
    value = libc.syscall(ctypes.c_long(number), ctypes.c_long(-1) if name in {"setns", "pidfd_getfd"} else 0, 0, 0, 0, 0, 0)
    observed[name] = [value, ctypes.get_errno()]
    assert observed[name] == [-1, errno.EPERM], (name, observed[name])
print(json.dumps(observed, sort_keys=True))
''')
    assert result.returncode == 0, result.stderr
    assert set(json.loads(result.stdout)) == {"unshare", "setns", "clone3", "open_tree", "fsopen", "pidfd_getfd", "mount_setattr",
        "io_uring_setup", "io_uring_enter", "io_uring_register"}


@pytest.mark.parametrize("operation", [
    "socket.socket(socket.AF_INET, socket.SOCK_STREAM)",
    "socket.socket(socket.AF_INET6, socket.SOCK_STREAM)",
    "socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)",
    "socket.socket(socket.AF_NETLINK, socket.SOCK_RAW | socket.SOCK_CLOEXEC, socket.NETLINK_ROUTE)",
    "socket.socketpair()",
])
def test_inner_launcher_denies_candidate_sockets_even_when_setup_needs_netlink(tmp_path, operation):
    result = _run_inner_launcher(tmp_path, "import errno, socket\n"
        "try:\n"
        f" opened = {operation}\n"
        "except OSError as error:\n"
        " assert error.errno == errno.EPERM, error\n"
        "else:\n"
        " for handle in opened if isinstance(opened, tuple) else [opened]: handle.close()\n"
        " raise AssertionError('Candidate socket authority survived setup')\n")
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("failure", ["unsupported_architecture", "no_new_privileges", "seccomp"])
def test_inner_launcher_setup_failure_never_loads_candidate(tmp_path, failure):
    marker = tmp_path / "candidate-was-loaded"
    if failure == "unsupported_architecture":
        prefix = "import os\nos.uname = lambda: type('Unsupported', (), {'machine': 'unsupported'})()\n"
    else:
        fail_at = 1 if failure == "no_new_privileges" else 2
        prefix = ("import ctypes\nclass DeniedPrctl:\n"
                  " calls = 0\n def prctl(self, *args):\n"
                  "  self.calls += 1\n"
                  f"  return -1 if self.calls == {fail_at} else 0\n"
                  "ctypes.CDLL = lambda *args, **kwargs: DeniedPrctl()\n")
    result = _run_inner_launcher(tmp_path,
        f"from pathlib import Path\nPath({str(marker)!r}).write_text('unsafe')\n", prefix=prefix)
    assert result.returncode == 125, result.stderr
    assert not marker.exists()


def test_worker_rejects_reserved_launcher_failure_without_completion(repository, monkeypatch):
    observed = {}
    def failed_setup(source, scratch, policy, **kwargs):
        observed.update(source=source, scratch=scratch)
        return [sys.executable, "-I", "-S", "-c", "raise SystemExit(125)"]
    monkeypatch.setattr(worker, "build_bwrap_command", failed_setup)
    payload = _build_repository_test_source([{"path": "test_app.py", "content": PASSING}],
        repository["runners"], 5)
    completions = []
    class Client:
        def post(self, path, value):
            if path.endswith("/control"):
                return {"action": "continue"}
            completions.append(value)
            return {}
    with pytest.raises(worker.WorkerError, match="sandbox_runner_unavailable"):
        worker.execute_claim(Client(), "qualified-worker", {
            "id": "launcher-failure", "kind": "repository_test", "runtime": "python311", "attempt": 1,
            "purpose": "code_task", "source": payload, "source_bytes": len(payload.encode()),
            "source_sha256": hashlib.sha256(payload.encode()).hexdigest(),
            "policy": repository["container"].sandbox._repository_policy(),
        }, "/usr/bin/bwrap")
    assert completions == []
    assert not observed["source"].parent.exists() and not observed["scratch"].exists()


@pytest.mark.parametrize("source, expected_error, control", [
    ("import time\ntime.sleep(3)\n", "sandbox_timeout", {"action": "continue"}),
    ("print('x' * 1000000)\n", "sandbox_output_limit", {"action": "continue"}),
    ("import time\ntime.sleep(3)\n", "worker_interrupted", {"action": "stop", "reason": "session_cancelled"}),
])
def test_real_repository_supervisor_enforces_bounds_and_removes_private_files(repository, monkeypatch, source, expected_error, control):
    payload = _build_repository_test_source([{"path": "test_app.py", "content": source}], repository["runners"], 1)
    policy = repository["container"].sandbox._repository_policy()
    policy["resource_limits"] = {**policy["resource_limits"], "wall_seconds": 1, "cpu_seconds": 1}
    observed = local_repository_launch(monkeypatch)
    claim_data = {"id": "bounded", "kind": "repository_test", "runtime": "python311", "attempt": 1,
        "purpose": "code_task", "source": payload, "source_bytes": len(payload.encode()),
        "source_sha256": hashlib.sha256(payload.encode()).hexdigest(), "policy": policy}
    class Client:
        def post(self, path, value):
            assert path.endswith("/control"), "An interrupted/over-limit job cannot publish completion"
            return control
    with pytest.raises(worker.WorkerError, match=expected_error):
        worker.execute_claim(Client(), "qualified-worker", claim_data, "/usr/bin/bwrap")
    assert not observed["source"].parent.exists()
    assert not observed["scratch"].exists()


@pytest.mark.parametrize("operation", ["unknown_proposal", "foreign_owner", "duplicate_path", "unsafe_path"])
def test_repository_admission_denies_forged_scope_and_file_bindings(repository, operation):
    r = repository
    args = [r["owner"], r["project_id"], 1, r["digest"], None,
            r["files"], r["runners"], "scope-denied-once"]
    if operation == "unknown_proposal":
        args[4] = str(uuid4())
    elif operation == "foreign_owner":
        args[0] = account(r["container"], "foreign-worker-test-owner")
    elif operation == "duplicate_path":
        args[5] = r["files"] + [r["files"][0]]
    else:
        args[5] = [{"path": "../outside.py", "content": "pass\n"}]
    with pytest.raises(CoworkerError):
        r["container"].sandbox.prepare_repository_execution(*args)
    with r["container"].repository.sessions() as db:
        assert db.scalar(select(SandboxExecution)) is None


@pytest.mark.parametrize("boundary,deadline", [
    ("claim", "session"), ("control", "session"), ("complete", "session"),
    ("control", "lease"), ("complete", "lease"),
])
@pytest.mark.parametrize("delay_at", ["rows", "sources"])
def test_repository_deadlines_are_checked_after_blocking_verification(
    repository, monkeypatch, boundary, deadline, delay_at,
):
    """Neither a row wait nor private object I/O extends execution authority.

    The database queries, storage reads and worker entry points stay real. Only
    the clock advances, avoiding a sleep while reproducing the exact boundary.
    SQLite does not model PostgreSQL lock contention in this regression.
    """
    from services.coworker import sandbox as sandbox_module
    from services.coworker.time import aware

    prepared = prepare(repository)
    sandbox = repository["container"].sandbox
    if boundary != "claim":
        assert claim(repository)
    initial_time = utcnow()
    deadline_time = initial_time + timedelta(seconds=2)
    current_time = initial_time
    with repository["container"].repository.sessions.begin() as db:
        session = db.get(SandboxSession, prepared["session_id"])
        execution = db.get(SandboxExecution, prepared["execution"]["id"])
        session.expires_at = deadline_time if deadline == "session" else initial_time + timedelta(minutes=2)
        if boundary != "claim":
            execution.lease_until = deadline_time if deadline == "lease" else initial_time + timedelta(minutes=2)
    monkeypatch.setattr(sandbox_module, "utcnow", lambda: current_time)

    if delay_at == "sources":
        original_get = repository["container"].storage.get

        def delayed_get(*args, **kwargs):
            nonlocal current_time
            data = original_get(*args, **kwargs)
            current_time = deadline_time
            return data

        monkeypatch.setattr(repository["container"].storage, "get", delayed_get)
    else:
        method = "scalars" if boundary == "claim" else "scalar"
        original_query = getattr(Session, method)

        def delayed_query(db, statement, *args, **kwargs):
            nonlocal current_time
            result = original_query(db, statement, *args, **kwargs)
            if getattr(statement, "_for_update_arg", None) is not None:
                entities = {item.get("entity") for item in statement.column_descriptions}
                if (boundary == "claim" and SandboxExecution in entities
                        and getattr(statement, "_limit_clause", None) is not None
                        or boundary != "claim" and SandboxSession in entities):
                    current_time = deadline_time
            return result

        monkeypatch.setattr(Session, method, delayed_query)

    if boundary == "claim":
        assert claim(repository) == []
    elif boundary == "control" and deadline == "session":
        assert sandbox.worker_control("qualified-worker", prepared["execution"]["id"], attempt=1) == {
            "action": "stop", "reason": "session_expired",
        }
    else:
        with pytest.raises(CoworkerError) as denied:
            if boundary == "control":
                sandbox.worker_control("qualified-worker", prepared["execution"]["id"], attempt=1)
            else:
                sandbox.complete_execution("qualified-worker", prepared["execution"]["id"], observation())
        assert denied.value.code == (
            "sandbox_session_closed" if deadline == "session" else "sandbox_worker_claim_invalid"
        )

    assert current_time == deadline_time
    with repository["container"].repository.sessions() as db:
        execution = db.get(SandboxExecution, prepared["execution"]["id"])
        session = db.get(SandboxSession, prepared["session_id"])
        assert not execution.result.get("repository_test")
        if deadline == "session":
            assert session.state == "expired" and session.cancel_requested is True
            assert execution.state == "failed" and execution.error_code == "session_expired"
            assert execution.request_spec == {"source_scrubbed": True}
            assert execution.lease_until is None and execution.claimed_by is None
            assert aware(execution.finished_at) >= deadline_time
            # The current lifecycle contract retains conservative cleanup
            # even when expiry prevents the first claim from being published.
            assert session.cleanup_state == "required"
        else:
            # A stale attempt cannot renew, complete, or close the still-live
            # session; the normal lease recovery path remains available.
            assert execution.state == "running" and session.state == "running"
            assert aware(execution.lease_until) == deadline_time
            assert execution.finished_at is None and execution.attempts == 1


def test_repository_claim_batch_omits_sources_expiring_while_later_files_are_read(repository, monkeypatch):
    from services.coworker import sandbox as sandbox_module

    first = prepare(repository, key="deadline-first-claim")
    second = prepare(repository, key="deadline-second-claim")
    initial_time = utcnow()
    current_time = initial_time
    with repository["container"].repository.sessions.begin() as db:
        db.get(SandboxExecution, first["execution"]["id"]).created_at = initial_time - timedelta(seconds=2)
        db.get(SandboxExecution, second["execution"]["id"]).created_at = initial_time - timedelta(seconds=1)
        db.get(SandboxSession, first["session_id"]).expires_at = initial_time + timedelta(seconds=2)
        db.get(SandboxSession, second["session_id"]).expires_at = initial_time + timedelta(minutes=2)
    monkeypatch.setattr(sandbox_module, "utcnow", lambda: current_time)
    original_get = repository["container"].storage.get
    reads = 0

    def delayed_get(*args, **kwargs):
        nonlocal current_time, reads
        data = original_get(*args, **kwargs)
        reads += 1
        if reads > len(repository["files"]):
            current_time = initial_time + timedelta(seconds=3)
        return data

    monkeypatch.setattr(repository["container"].storage, "get", delayed_get)
    claims = repository["container"].sandbox.claim_executions(
        "qualified-worker", 2, ["repository_test"], CONTRACT,
    )
    assert [item["id"] for item in claims] == [second["execution"]["id"]]
    with repository["container"].repository.sessions() as db:
        expired = db.get(SandboxExecution, first["execution"]["id"])
        assert expired.state == "failed" and expired.error_code == "session_expired"
        assert expired.request_spec == {"source_scrubbed": True}
        assert db.get(SandboxSession, first["session_id"]).state == "expired"
        assert db.get(SandboxExecution, second["execution"]["id"]).state == "running"


@pytest.mark.parametrize("limit,source_ttl,expected_claims", [
    (1, 5, 1), (2, 5, 0), (2, 8, 0), (2, 9, 2),
])
def test_repository_batch_grant_rechecks_pinned_source_expiry_without_object_rereads(
    repository, monkeypatch, limit, source_ttl, expected_claims,
):
    from services.coworker import fly_workspace, sandbox as sandbox_module

    prepared = [prepare(repository, key=f"source-expiry-{index}") for index in range(limit)]
    initial_time = utcnow()
    current_time = initial_time
    sandbox = repository["container"].sandbox
    with sandbox.sessions.begin() as db:
        for index, item in enumerate(prepared):
            db.get(SandboxExecution, item["execution"]["id"]).created_at = initial_time + timedelta(microseconds=index)
        for item in repository["entries"]:
            db.get(DocumentVersion, item["version_id"]).expires_at = initial_time + timedelta(seconds=source_ttl)
    monkeypatch.setattr(sandbox_module, "utcnow", lambda: current_time)
    monkeypatch.setattr(fly_workspace, "utcnow", lambda: current_time)
    original_get = repository["container"].storage.get
    reads = 0

    def delayed_get(*args, **kwargs):
        nonlocal current_time, reads
        data = original_get(*args, **kwargs)
        reads += 1
        current_time += timedelta(seconds=2)
        return data

    monkeypatch.setattr(repository["container"].storage, "get", delayed_get)
    claims = sandbox.claim_executions("qualified-worker", limit, ["repository_test"], CONTRACT)
    # Each candidate owns two real private reads. The first candidate finishes
    # at +4s; later reads can outlive its pinned versions while sessions live.
    assert len(claims) == expected_claims
    assert reads <= limit * len(repository["files"]), "The final grant must not repeat slow object reads"
    if expected_claims:
        assert [item["id"] for item in claims] == [item["execution"]["id"] for item in prepared]
    else:
        with sandbox.sessions() as db:
            for index, item in enumerate(prepared):
                execution = db.get(SandboxExecution, item["execution"]["id"])
                session = db.get(SandboxSession, item["session_id"])
                assert execution.state == "failed" and execution.error_code == "fly_workspace_source_expired"
                assert execution.request_spec == {"source_scrubbed": True}
                assert execution.lease_until is None and execution.claimed_by is None
                assert session.state == "failed"
                # The first candidate was verified before later reads crossed
                # expiry; the second failed during its own source verification.
                assert session.cleanup_state == ("required" if index == 0 else "not_required")


def test_repository_batch_revokes_earlier_claim_when_later_sibling_fails(repository):
    sandbox = repository["container"].sandbox
    earlier = prepare(repository)
    # Both preparations use supported APIs. The legacy sibling cannot satisfy
    # this repository session's policy and closes the session during claim.
    later = sandbox.prepare_execution(repository["owner"], earlier["session_id"],
        SandboxExecutionCreate(source="print('later sibling')"))
    claims = sandbox.claim_executions("qualified-worker", 2, ["repository_test", "python"], CONTRACT)
    assert claims == []
    with sandbox.sessions() as db:
        first = db.get(SandboxExecution, earlier["execution"]["id"])
        second = db.get(SandboxExecution, later["id"])
        session = db.get(SandboxSession, earlier["session_id"])
        assert session.state == "failed" and session.cleanup_state == "required"
        assert first.state == "failed" and first.error_code == "sandbox_session_closed"
        assert first.request_spec == {"source_scrubbed": True}
        assert first.lease_until is None and first.claimed_by is None
        assert second.state == "failed" and second.error_code == "sandbox_source_integrity_failed"


def test_batch_revocation_preserves_cleanup_required_by_recovered_sibling(repository):
    container = repository["container"]
    sandbox = container.sandbox
    session_id = create_session(container, repository["owner"])["id"]
    first = sandbox.prepare_execution(repository["owner"], session_id, SandboxExecutionCreate(source="print(101)"))
    second = sandbox.prepare_execution(repository["owner"], session_id, SandboxExecutionCreate(source="print(202)"))
    with sandbox.sessions.begin() as db:
        # A previously dispatched sibling is eligible for lease recovery, but
        # its stored source now fails integrity. Its old process may still live.
        row = db.get(SandboxExecution, second["id"])
        row.state, row.claimed_by, row.attempts = "running", "previous-worker", 1
        row.lease_until = utcnow() - timedelta(seconds=1)
        row.request_spec = {**row.request_spec, "source": "print(999)"}
    assert sandbox.claim_executions("qualified-worker", 2) == []
    with sandbox.sessions() as db:
        session = db.get(SandboxSession, session_id)
        assert session.state == "failed" and session.cleanup_state == "required"
        for item, reason in ((first, "sandbox_session_closed"), (second, "sandbox_source_integrity_failed")):
            row = db.get(SandboxExecution, item["id"])
            assert row.state == "failed" and row.error_code == reason
            assert row.request_spec == {"source_scrubbed": True}
            assert row.lease_until is None and row.claimed_by is None


def test_live_shared_session_batch_still_grants_each_execution(repository):
    container = repository["container"]
    sandbox = container.sandbox
    session_id = create_session(container, repository["owner"])["id"]
    prepared = [sandbox.prepare_execution(repository["owner"], session_id,
        SandboxExecutionCreate(source=f"print({index})")) for index in (1, 2)]
    claims = sandbox.claim_executions("qualified-worker", 2)
    assert [item["id"] for item in claims] == [item["id"] for item in prepared]
    with sandbox.sessions() as db:
        assert db.get(SandboxSession, session_id).state == "running"
        assert all(db.get(SandboxExecution, item["id"]).state == "running" for item in prepared)


@pytest.mark.parametrize("boundary", ["claim", "control", "complete"])
def test_repository_verification_within_deadline_preserves_work(repository, monkeypatch, boundary):
    from services.coworker import sandbox as sandbox_module

    prepared = prepare(repository)
    if boundary != "claim":
        assert claim(repository)
    initial_time = utcnow()
    current_time = initial_time
    with repository["container"].repository.sessions.begin() as db:
        db.get(SandboxSession, prepared["session_id"]).expires_at = initial_time + timedelta(seconds=2)
        if boundary != "claim":
            db.get(SandboxExecution, prepared["execution"]["id"]).lease_until = initial_time + timedelta(seconds=2)
    monkeypatch.setattr(sandbox_module, "utcnow", lambda: current_time)
    original_get = repository["container"].storage.get

    def delayed_get(*args, **kwargs):
        nonlocal current_time
        data = original_get(*args, **kwargs)
        current_time = initial_time + timedelta(seconds=1)
        return data

    monkeypatch.setattr(repository["container"].storage, "get", delayed_get)
    sandbox = repository["container"].sandbox
    if boundary == "claim":
        assert [item["id"] for item in claim(repository)] == [prepared["execution"]["id"]]
    elif boundary == "control":
        assert sandbox.worker_control("qualified-worker", prepared["execution"]["id"], attempt=1)["action"] == "continue"
    else:
        completed = sandbox.complete_execution("qualified-worker", prepared["execution"]["id"], observation())
        assert completed["state"] == "succeeded"
        assert completed["result"]["test_result_verified"] is False
        assert completed["fly_manifest_sha256"] == repository["digest"]


def test_repository_failure_after_waiting_past_lease_cannot_close_a_live_session(repository, monkeypatch):
    from services.coworker import sandbox as sandbox_module
    from services.coworker.time import aware

    prepared = prepare(repository)
    assert claim(repository)
    initial_time = utcnow()
    deadline_time = initial_time + timedelta(seconds=2)
    current_time = initial_time
    with repository["container"].repository.sessions.begin() as db:
        db.get(SandboxExecution, prepared["execution"]["id"]).lease_until = deadline_time
    monkeypatch.setattr(sandbox_module, "utcnow", lambda: current_time)
    original_scalar = Session.scalar

    def delayed_session(db, statement, *args, **kwargs):
        nonlocal current_time
        result = original_scalar(db, statement, *args, **kwargs)
        if (getattr(statement, "_for_update_arg", None) is not None
                and SandboxSession in {item.get("entity") for item in statement.column_descriptions}):
            current_time = deadline_time
        return result

    monkeypatch.setattr(Session, "scalar", delayed_session)
    with pytest.raises(CoworkerError) as denied:
        repository["container"].sandbox.fail_execution(
            "qualified-worker", prepared["execution"]["id"], "sandbox_timeout", True, attempt=1,
        )
    assert denied.value.code == "sandbox_worker_claim_invalid"
    with repository["container"].repository.sessions() as db:
        execution = db.get(SandboxExecution, prepared["execution"]["id"])
        assert execution.state == "running" and execution.finished_at is None
        assert aware(execution.lease_until) == deadline_time
        assert not execution.result
        assert db.get(SandboxSession, prepared["session_id"]).state == "running"
