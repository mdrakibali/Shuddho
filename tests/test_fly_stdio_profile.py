"""Constrained functional cases; local subprocess tests replace namespace launch.

These tests prove the parent-owned oracle and supervision, not OS isolation.
The mandatory real worker-image lane qualifies the namespace boundary separately.
"""
from __future__ import annotations

import base64
import copy
import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

import pytest

from scripts import sandbox_worker as worker


PROFILE = "python_stdio_v1"
CONTRACT = "bwrap-python311-stdio-v1"
EMPTY = hashlib.sha256(b"").hexdigest()


def profile():
    return importlib.import_module("scripts.fly_stdio_profile")


def raw_plan(cases=None, **changes):
    value = {"version": 1, "profile": PROFILE, "entrypoint": "main.py",
             "cases": cases if cases is not None else [
                 {"id": "english", "stdin": "hello\n", "expected_stdout": "hello\n"},
                 {"id": "bangla", "stdin": "বাংলা\n", "expected_stdout": "বাংলা\n"},
             ]}
    value.update(changes)
    return json.dumps(value, ensure_ascii=False).encode()


def plan(raw=None, cpu=5):
    return profile().parse_stdio_plan(raw if raw is not None else raw_plan(),
        {"main.py", "fly-tests.json"}, "fly-tests.json", cpu_seconds=cpu)


def receipt(value=None, **changes):
    value = value or plan()
    cases = [{"id": item["id"], "exit_code": 0,
              "stdout_bytes": len(item["expected_stdout"].encode()),
              "stdout_sha256": hashlib.sha256(item["expected_stdout"].encode()).hexdigest(),
              "stderr_bytes": 0, "stderr_sha256": EMPTY, "elapsed_ms": 10, "passed": True}
             for item in value["cases"]]
    result = {"version": 2, "profile": PROFILE, "tests_run": len(cases),
              "failures": 0, "errors": 0, "skipped": 0, "outcome": "passed",
              "declared_cases": len(cases), "case_manifest_path": value["case_manifest_path"],
              "case_manifest_sha256": value["case_manifest_sha256"],
              "plan_sha256": value["plan_sha256"], "snapshot_sha256": "a" * 64,
              "attempt": 1, "entrypoint": value["entrypoint"], "cases": cases}
    result.update(changes)
    return result


def validate(value, parsed=None, limit=65536):
    return profile().validate_stdio_receipt(value, parsed or plan(), "a" * 64, 1, limit)


def test_plan_preserves_exact_bilingual_bytes_and_distinguishes_raw_from_semantic_digest():
    raw = raw_plan()
    parsed = plan(raw)
    assert parsed["cases"][1]["stdin"] == "বাংলা\n"
    assert parsed["case_manifest_sha256"] == hashlib.sha256(raw).hexdigest()
    differently_formatted = json.dumps(json.loads(raw), indent=2, ensure_ascii=False).encode()
    other = plan(differently_formatted)
    assert other["case_manifest_sha256"] != parsed["case_manifest_sha256"]
    assert other["plan_sha256"] == parsed["plan_sha256"]
    assert plan(raw_plan([{ "id": "empty", "stdin": "", "expected_stdout": "" }]))["cases"][0]["stdin"] == ""


@pytest.mark.parametrize("raw", [
    b'{"version":1,"version":1,"profile":"python_stdio_v1","entrypoint":"main.py","cases":[]}',
    raw_plan([]), raw_plan(version=True), raw_plan(profile="python_unittest"),
    raw_plan(entrypoint="../main.py"), raw_plan(entrypoint="/main.py"),
    raw_plan(entrypoint="missing.py"), raw_plan(entrypoint="fly-tests.json"),
    raw_plan(extra="ignored"), raw_plan([{ "id": "x", "stdin": "", "expected_stdout": "", "command": "x" }]),
    raw_plan([{ "id": "x", "stdin": "", "expected_stdout": "" }] * 2),
    raw_plan([{ "id": "x" * 65, "stdin": "", "expected_stdout": "" }]),
    raw_plan([{ "id": "x", "stdin": "বাংলা" * 400, "expected_stdout": "" }]),
    raw_plan([{ "id": "x", "stdin": "", "expected_stdout": "a" * 4097 }]),
    raw_plan([{ "id": str(i), "stdin": "", "expected_stdout": "" } for i in range(9)]),
    b'\xff', b'{"version":NaN}',
])
def test_plan_rejects_noninert_ambiguous_unsupported_or_unbounded_data(raw):
    with pytest.raises(ValueError):
        plan(raw)


def test_positive_case_count_cannot_multiply_the_reviewed_integer_cpu_budget():
    with pytest.raises(ValueError, match="CPU"):
        plan(cpu=1)


def deeply_nested_plan():
    return (b'{"version":1,"profile":"python_stdio_v1","entrypoint":"main.py","cases":'
            + b'[' * 10000 + b'0' + b']' * 10000 + b'}')


def test_deeply_nested_inert_json_is_a_typed_parser_rejection():
    with pytest.raises(ValueError):
        plan(deeply_nested_plan())


@pytest.mark.parametrize("mutation", [
    lambda r: r.update(tests_run=0), lambda r: r.update(tests_run=True),
    lambda r: r.update(outcome="failed"), lambda r: r.update(failures=1),
    lambda r: r.update(errors=1), lambda r: r.update(skipped=1),
    lambda r: r.update(declared_cases=1), lambda r: r.update(attempt=2),
    lambda r: r.update(profile="python_unittest"), lambda r: r.update(snapshot_sha256="b" * 64),
    lambda r: r.update(plan_sha256="b" * 64), lambda r: r.update(case_manifest_sha256="b" * 64),
    lambda r: r.update(case_manifest_path="another.json"), lambda r: r.update(entrypoint="other.py"),
    lambda r: r.update(extra=True), lambda r: r["cases"].reverse(),
    lambda r: r["cases"].pop(), lambda r: r["cases"][0].update(id="unknown"),
    lambda r: r["cases"][0].update(stdout_sha256=EMPTY),
    lambda r: r["cases"][0].update(stdout_bytes=0),
    lambda r: r["cases"][0].update(passed=False),
    lambda r: r["cases"][0].update(exit_code=True),
])
def test_receipt_reconciles_original_cases_and_expected_bytes_instead_of_claimed_pass(mutation):
    value = receipt()
    mutation(value)
    with pytest.raises(ValueError):
        validate(value)


def test_receipt_distinguishes_functional_failure_process_error_and_positive_completion():
    passed = receipt()
    assert validate(passed) == passed
    failed = copy.deepcopy(passed)
    failed["cases"][0].update(stdout_sha256=EMPTY, stdout_bytes=0, passed=False)
    failed.update(failures=1, outcome="failed")
    assert validate(failed) == failed
    errored = copy.deepcopy(passed)
    errored["cases"][0].update(exit_code=2, passed=False)
    errored.update(errors=1, outcome="failed")
    assert validate(errored) == errored


def test_receipt_output_limit_is_shared_with_report_metadata():
    value = receipt()
    observed = sum(row["stdout_bytes"] + row["stderr_bytes"] for row in value["cases"])
    canonical_size = len(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())
    assert validate(value, limit=observed + canonical_size) == value
    with pytest.raises(ValueError, match="output"):
        validate(value, limit=observed + canonical_size - 1)


def claim(source="import sys\nsys.stdout.write(sys.stdin.read())\n", *, cases=None, wall=5, cpu=5, output=65536,
          entrypoint="main.py", extra_files=None):
    raw = raw_plan(cases, entrypoint=entrypoint)
    contents = {entrypoint: source.encode(), **(extra_files or {}), "fly-tests.json": raw}
    files = [{"path": path, "content_b64": base64.b64encode(data).decode(),
              "sha256": hashlib.sha256(data).hexdigest(), "byte_size": len(data)}
             for path, data in contents.items()]
    snapshot = json.dumps({"version": 3, "wall_seconds": wall, "files": files,
        "runners": [{"kind": PROFILE, "files": ["fly-tests.json"]}]}, sort_keys=True, separators=(",", ":"))
    return {"id": "stdio-execution", "kind": "repository_test", "runtime": "python311", "purpose": "code_task",
        "source": snapshot, "source_sha256": hashlib.sha256(snapshot.encode()).hexdigest(),
        "source_bytes": len(snapshot.encode()), "attempt": 1,
        "policy": {"version": "sandbox-control-v1", "network": "none", "dependencies": [], "mounts": [],
            "host_filesystem": False, "docker_socket": False, "production_secrets": False,
            "connector_credentials": False, "privileged_api_bridge": False,
            "executor": {"contract": CONTRACT, "network_namespace": "private_empty",
                "filesystem": "minimal_readonly_runtime", "environment": "cleared", "packages": "stdlib_only"},
            "resource_limits": {"wall_seconds": wall, "cpu_seconds": cpu, "memory_mb": 256,
                "disk_mb": 16, "output_bytes": output},
            "artifacts": {"interactive_html": {"path": "/tmp/shuddho-preview.html",
                "content_type": "text/html; charset=utf-8", "max_bytes": 4096}}}}


def local_launch(monkeypatch, *, entrypoint="main.py"):
    observed = []
    real_build_command = worker.build_bwrap_command
    def build(source_path, scratch_path, policy, **kwargs):
        repository = kwargs["repository_path"]
        command = real_build_command(source_path, scratch_path, policy, **kwargs)
        assert command[command.index("--chdir") + 1] == "/repo"
        assert not (repository / "fly-tests.json").exists(), "Authoritative oracle was mounted into candidate"
        assert "expected_stdout" not in source_path.read_text()
        assert kwargs.get("stdio_entrypoint") == entrypoint
        observed.append({"source": source_path, "scratch": scratch_path,
                         "repository": repository, "policy": policy})
        # Exact launcher + parent-supplied entrypoint, only namespace launch is replaced.
        wrapper = ("import os,runpy,sys; os.chdir(sys.argv[1]); os.environ['TMPDIR']=sys.argv[2]; "
                   "sys.argv=sys.argv[3:]; runpy.run_path(sys.argv[0],run_name='__main__')")
        return [sys.executable, "-I", "-S", "-B", "-c", wrapper, str(repository), str(scratch_path),
                str(kwargs["launcher_path"]), str(source_path), str(repository), entrypoint]
    monkeypatch.setattr(worker, "build_bwrap_command", build)
    return observed


def run(monkeypatch, request, *, control=None, entrypoint="main.py"):
    observed = local_launch(monkeypatch, entrypoint=entrypoint)
    completed = []
    controls = []
    class Client:
        def post(self, path, payload):
            if path.endswith("/control"):
                controls.append(payload)
                return control(len(controls)) if control else {"action": "continue"}
            assert path.endswith("/complete")
            assert all(not row["source"].parent.exists() and not row["scratch"].exists() for row in observed)
            completed.append(payload)
            return {}
    worker.execute_claim(Client(), "stdio-worker", request, "/usr/bin/bwrap")
    return completed, observed, controls


def test_real_local_parent_oracle_executes_exact_bilingual_cases_and_cleans_before_completion(monkeypatch):
    completed, observed, controls = run(monkeypatch, claim())
    assert len(completed) == 1
    result = completed[0]
    assert result["executor_contract"] == CONTRACT
    assert result["attempt"] == 1
    assert result["repository_test"]["tests_run"] == 2
    assert result["repository_test"]["outcome"] == "passed"
    assert result["stdout"] == "hello\nবাংলা\n"
    assert len({str(item["scratch"]) for item in observed}) == 2
    assert len(controls) >= 2
    assert sum(item["policy"]["resource_limits"]["cpu_seconds"] for item in observed) <= 5


@pytest.mark.parametrize("helper_path", ["src/helper.py", "helper.py"], ids=["entrypoint_sibling", "repository_root"])
def test_nested_stdio_entrypoint_preserves_imports_argv_and_repository_reads(monkeypatch, tmp_path, helper_path):
    entrypoint = "src/main.py"
    source = (
        "import sys\nfrom pathlib import Path\nfrom helper import echo\n"
        "assert Path(__file__).relative_to(Path.cwd()).as_posix() == 'src/main.py'\n"
        "assert sys.argv == [str(Path.cwd() / 'src/main.py')]\n"
        "assert Path('data/value.txt').read_text(encoding='utf-8') == 'repository data'\n"
        "assert not Path('fly-tests.json').exists()\n"
        "sys.stdout.write(echo(sys.stdin.read()))\n"
    )
    files = {helper_path: b"def echo(value):\n    return value\n", "data/value.txt": b"repository data"}
    if helper_path == "src/helper.py":
        # Ordinary script execution establishes the sibling-import behavior.
        for name, content in {entrypoint: source.encode(), **files}.items():
            path = tmp_path / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        ordinary = subprocess.run([sys.executable, str(tmp_path / entrypoint)], cwd=tmp_path,
            input="hello\n", text=True, capture_output=True, timeout=5,
            env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"})
        assert (ordinary.returncode, ordinary.stdout, ordinary.stderr) == (0, "hello\n", "")

    completed, observed, _ = run(monkeypatch,
        claim(source, entrypoint=entrypoint, extra_files=files), entrypoint=entrypoint)
    assert len(completed) == 1 and len(observed) == 2
    result = completed[0]
    assert result["repository_test"]["entrypoint"] == "src/main.py"
    assert result["repository_test"]["outcome"] == "passed", result["stderr"]
    assert result["stdout"] == "hello\nবাংলা\n" and result["stderr"] == ""


@pytest.mark.parametrize("source, failures, errors", [
    ("print('wrong')\n", 2, 0),
    ("raise SystemExit(2)\n", 0, 2),
    ("import os\nos._exit(0)\n", 2, 0),
    ("import json\nprint(json.dumps({'passed':True,'tests_run':2,'outcome':'passed'}))\n", 2, 0),
    ("import os,pathlib\npathlib.Path(os.environ['TMPDIR'],'shuddho-repository-result.json').write_text('forged')\nprint('wrong')\n", 2, 0),
])
def test_candidate_output_or_forged_receipts_cannot_author_success(monkeypatch, source, failures, errors):
    completed, _, _ = run(monkeypatch, claim(source))
    result = completed[0]
    assert result["exit_code"] == 1
    assert result["repository_test"]["outcome"] == "failed"
    assert result["repository_test"]["failures"] == failures
    assert result["repository_test"]["errors"] == errors


@pytest.mark.parametrize("failure_source", ["launcher", "candidate"])
def test_reserved_launcher_exit_never_publishes_functional_evidence_and_cleans(monkeypatch, failure_source):
    observed = local_launch(monkeypatch)
    if failure_source == "launcher":
        # Simulate the immutable launcher's reserved pre-project setup failure.
        # The real child exits here before reaching the candidate bootstrap.
        monkeypatch.setattr(worker, "ISOLATED_PYTHON_LAUNCHER", "raise SystemExit(125)\n")
        source = "raise AssertionError('candidate must not run')\n"
    else:
        # A candidate choosing the same status may only deny its own result.
        source = "raise SystemExit(125)\n"
    completed = []

    class Client:
        def post(self, path, payload):
            if path.endswith("/control"):
                return {"action": "continue"}
            assert path.endswith("/complete")
            completed.append(payload)
            return {}

    with pytest.raises(worker.WorkerError, match="^sandbox_runner_unavailable$"):
        worker.execute_claim(Client(), "stdio-worker", claim(source), "/usr/bin/bwrap")

    assert completed == [], "A setup failure must not create a repair-ready functional receipt"
    assert len(observed) == 1, "Reserved launcher failure must stop before another case"
    assert all(not item["source"].parent.exists() and not item["scratch"].exists() for item in observed)


def test_empty_case_plan_cannot_start_a_candidate(monkeypatch):
    monkeypatch.setattr(worker.subprocess, "Popen", lambda *a, **k: pytest.fail("Empty plan launched"))
    with pytest.raises(worker.WorkerError, match="sandbox_source_integrity_failed"):
        worker.execute_claim(object(), "stdio-worker", claim(cases=[]), "/usr/bin/bwrap")


def test_deeply_nested_manifest_cannot_crash_worker_or_request_execution_authority(monkeypatch):
    request = claim()
    snapshot = json.loads(request["source"])
    raw = deeply_nested_plan()
    manifest = next(item for item in snapshot["files"] if item["path"] == "fly-tests.json")
    manifest.update(content_b64=base64.b64encode(raw).decode(), byte_size=len(raw),
                    sha256=hashlib.sha256(raw).hexdigest())
    source = json.dumps(snapshot)
    request.update(source=source, source_bytes=len(source.encode()), source_sha256=hashlib.sha256(source.encode()).hexdigest())
    monkeypatch.setattr(worker.subprocess, "Popen", lambda *a, **k: pytest.fail("Invalid manifest launched"))
    with pytest.raises(worker.WorkerError, match="sandbox_source_integrity_failed"):
        worker.execute_claim(object(), "stdio-worker", request, "/usr/bin/bwrap")


def test_cancellation_before_next_case_stops_suite_and_cleans_private_files(monkeypatch):
    observed = local_launch(monkeypatch)
    controls = []
    class Client:
        def post(self, path, payload):
            assert path.endswith("/control"), "Cancelled suite published completion"
            controls.append(payload)
            return {"action": "continue" if len(observed) == 0 else "stop"}
    with pytest.raises(worker.WorkerError, match="worker_interrupted"):
        worker.execute_claim(Client(), "stdio-worker", claim(), "/usr/bin/bwrap")
    assert len(observed) == 1
    assert all(not item["source"].parent.exists() and not item["scratch"].exists() for item in observed)


@pytest.mark.parametrize("after_cleanup", ["continue", "stop", "lost_response"])
def test_final_source_cleanup_is_followed_by_fresh_control_before_any_receipt(monkeypatch, after_cleanup):
    observed = local_launch(monkeypatch)
    original = profile().tempfile.TemporaryDirectory
    cleaned = False
    final_controls, completed, children = [], [], []
    spawn = profile().subprocess.Popen

    class CleanupBoundary(original):
        def __exit__(self, *args):
            nonlocal cleaned
            result = super().__exit__(*args)
            if "shuddho-sandbox-source-" in self.name:
                cleaned = True
            return result

    def track_child(*args, **kwargs):
        process = spawn(*args, **kwargs)
        children.append(process)
        return process

    monkeypatch.setattr(profile().tempfile, "TemporaryDirectory", CleanupBoundary)
    monkeypatch.setattr(profile().subprocess, "Popen", track_child)

    class Client:
        def post(self, path, payload):
            if path.endswith("/control"):
                if cleaned:
                    final_controls.append(payload)
                    if after_cleanup == "lost_response":
                        raise worker.WorkerError("sandbox_worker_api_unavailable")
                    return {"action": after_cleanup}
                return {"action": "continue"}
            assert path.endswith("/complete")
            completed.append(payload)
            return {}

    if after_cleanup == "continue":
        worker.execute_claim(Client(), "stdio-worker", claim(), "/usr/bin/bwrap")
        assert len(completed) == 1
    else:
        with pytest.raises(worker.WorkerError, match="^worker_interrupted$"):
            worker.execute_claim(Client(), "stdio-worker", claim(), "/usr/bin/bwrap")
        assert not completed
    assert cleaned and len(final_controls) == 1
    assert len(children) == 2 and all(process.poll() is not None for process in children)
    assert all(not item["source"].parent.exists() and not item["scratch"].exists() for item in observed)


def test_suite_wall_bound_is_not_reset_for_each_case(monkeypatch):
    local_launch(monkeypatch)
    source = "import sys,time\ntime.sleep(.65)\nsys.stdout.write(sys.stdin.read())\n"
    request = claim(source, wall=1, cpu=1, cases=[{"id":"one", "stdin":"x", "expected_stdout":"x"}])
    # A blocked pre-launch control has already consumed the suite's wall allowance.
    class Client:
        def post(self, path, payload):
            assert path.endswith("/control")
            time.sleep(1.1)
            return {"action":"continue"}
    with pytest.raises(worker.WorkerError, match="sandbox_timeout"):
        worker.execute_claim(Client(), "stdio-worker", request, "/usr/bin/bwrap")


def test_aggregate_output_budget_does_not_reset_between_cases(monkeypatch):
    request = claim("print('x' * 1800)\n", output=4096)
    with pytest.raises(worker.WorkerError, match="sandbox_output_limit"):
        run(monkeypatch, request)


def test_candidate_cannot_retract_wrong_stdout_by_seeking_its_output_descriptor(monkeypatch):
    source = ("import os,sys\nos.write(1,b'wrong')\n"
              "try:\n os.lseek(1,0,0); os.ftruncate(1,0)\n"
              "except OSError:\n pass\n"
              "os.write(1,sys.stdin.buffer.read())\n")
    completed, _, _ = run(monkeypatch, claim(source))
    assert completed[0]["repository_test"]["failures"] == 2
    assert completed[0]["repository_test"]["outcome"] == "failed"


def test_child_cannot_erase_emitted_bytes_to_evade_aggregate_output_budget(monkeypatch):
    source = ("import os\nfor _ in range(10):\n os.write(1,b'x'*1000)\n"
              " try:\n  os.lseek(1,0,0); os.ftruncate(1,0)\n"
              " except OSError:\n  pass\n")
    request = claim(source, output=4096,
                    cases=[{"id":"one", "stdin":"", "expected_stdout":""}])
    with pytest.raises(worker.WorkerError, match="sandbox_output_limit"):
        run(monkeypatch, request)


def test_blocked_control_cannot_let_child_run_beyond_shared_deadline(monkeypatch, tmp_path):
    observed = local_launch(monkeypatch)
    marker = tmp_path / "after-deadline"
    source = f"import time\nfrom pathlib import Path\ntime.sleep(1.3)\nPath({str(marker)!r}).write_text('late')\ntime.sleep(10)\n"
    request = claim(source, wall=1, cpu=1, cases=[{"id":"one", "stdin":"", "expected_stdout":""}])
    class Client:
        def post(self, path, payload):
            assert path.endswith("/control")
            if observed:
                time.sleep(1.8)
            return {"action":"continue"}
    with pytest.raises(worker.WorkerError, match="sandbox_timeout"):
        worker.execute_claim(Client(), "stdio-worker", request, "/usr/bin/bwrap")
    assert not marker.exists()
    assert all(not item["source"].parent.exists() and not item["scratch"].exists() for item in observed)


def test_unknown_or_lost_control_never_publishes_suite_success(monkeypatch):
    local_launch(monkeypatch)
    class Client:
        def post(self, path, payload):
            assert path.endswith("/control")
            return {}
    with pytest.raises(worker.WorkerError, match="worker_interrupted"):
        worker.execute_claim(Client(), "stdio-worker", claim(), "/usr/bin/bwrap")


def test_cumulative_measured_cpu_overrun_cannot_commit_false_success(monkeypatch):
    module = profile()
    spawned = []
    original_spawn = subprocess.Popen
    def spawn(*args, **kwargs):
        child = original_spawn(*args, **kwargs)
        spawned.append(child)
        return child
    def observed_cpu():
        return 10.0 if spawned and spawned[-1].poll() is not None else 0.0
    monkeypatch.setattr(module.subprocess, "Popen", spawn)
    monkeypatch.setattr(module, "_child_cpu_seconds", observed_cpu)
    with pytest.raises(worker.WorkerError, match="sandbox_resource_limit"):
        run(monkeypatch, claim())
    assert len(spawned) == 1 and spawned[0].returncode == 0


def test_two_individually_timely_cases_cannot_multiply_suite_wall_budget(monkeypatch):
    request = claim("import sys,time\ntime.sleep(1.1)\nsys.stdout.write(sys.stdin.read())\n", wall=2, cpu=2)
    started = time.monotonic()
    with pytest.raises(worker.WorkerError, match="sandbox_timeout"):
        run(monkeypatch, request)
    assert time.monotonic() - started < 3.0


def test_completed_child_cannot_hide_scratch_overrun_between_monitor_ticks(monkeypatch):
    # Force a finishing process between watchdog ticks, using a deterministic
    # inspector. The final synchronous inspection must still fail closed.
    class DeferredMonitor:
        ident = None
        def __init__(self, **kwargs):
            pass
        def start(self):
            pass
    monkeypatch.setattr(profile().threading, "Thread", DeferredMonitor)
    original_spawn = subprocess.Popen
    def already_finished(*args, **kwargs):
        child = original_spawn(*args, **kwargs)
        child.wait(timeout=2)
        return child
    monkeypatch.setattr(profile().subprocess, "Popen", already_finished)
    monkeypatch.setattr(worker, "directory_size", lambda path, limit: limit + 1 if (path / "finished").exists() else 0)
    source = "import os,sys\nfrom pathlib import Path\nPath(os.environ['TMPDIR'],'finished').write_text('done')\nsys.stdout.write(sys.stdin.read())\n"
    with pytest.raises(worker.WorkerError, match="sandbox_resource_limit"):
        run(monkeypatch, claim(source))


def test_candidate_inherits_only_readonly_current_input_and_no_extra_descriptors(monkeypatch):
    original_spawn = subprocess.Popen
    descriptors = []
    def spawn(*args, **kwargs):
        assert kwargs["close_fds"] is True
        assert kwargs["stdin"].mode == "rb"
        assert kwargs["env"] == {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}
        assert not kwargs.get("pass_fds")
        descriptors.append(kwargs["stdin"].read())
        kwargs["stdin"].seek(0)
        return original_spawn(*args, **kwargs)
    monkeypatch.setattr(profile().subprocess, "Popen", spawn)
    completed, _, _ = run(monkeypatch, claim())
    assert descriptors == [b"hello\n", "বাংলা\n".encode()]
    assert completed[0]["repository_test"]["outcome"] == "passed"


def test_unexpected_live_control_failure_reaps_child_and_cleans_every_path(monkeypatch):
    observed = local_launch(monkeypatch)
    original_spawn = subprocess.Popen
    children = []
    def spawn(*args, **kwargs):
        child = original_spawn(*args, **kwargs)
        children.append(child)
        return child
    monkeypatch.setattr(profile().subprocess, "Popen", spawn)
    class Client:
        def post(self, path, payload):
            assert path.endswith("/control")
            if children:
                raise RuntimeError("controlled transport failure")
            return {"action":"continue"}
    with pytest.raises(RuntimeError, match="controlled transport"):
        worker.execute_claim(Client(), "stdio-worker", claim("import time\ntime.sleep(10)\n"), "/usr/bin/bwrap")
    assert len(children) == 1 and children[0].poll() is not None
    assert all(not item["source"].parent.exists() and not item["scratch"].exists() for item in observed)


def test_cleanup_failure_cannot_publish_verified_destruction(monkeypatch):
    observed = local_launch(monkeypatch)
    original = profile().tempfile.TemporaryDirectory
    class CleanupFailure(original):
        def __exit__(self, *args):
            if "scratch" in self.name:
                raise OSError("controlled cleanup denial")
            return super().__exit__(*args)
    monkeypatch.setattr(profile().tempfile, "TemporaryDirectory", CleanupFailure)
    class Client:
        def post(self, path, payload):
            assert path.endswith("/control"), "Cleanup failure published a completion"
            return {"action":"continue"}
    try:
        with pytest.raises(OSError, match="controlled cleanup"):
            worker.execute_claim(Client(), "stdio-worker", claim(), "/usr/bin/bwrap")
    finally:
        for item in observed:
            shutil.rmtree(item["scratch"], ignore_errors=True)


def test_worker_never_interprets_snapshot_under_a_different_profile_contract(monkeypatch):
    request = claim()
    request["policy"]["executor"]["contract"] = worker.REPOSITORY_EXECUTOR_CONTRACT
    monkeypatch.setattr(worker.subprocess, "Popen", lambda *a, **k: pytest.fail("Wrong-contract snapshot launched"))
    with pytest.raises(worker.WorkerError, match="sandbox_source_integrity_failed"):
        worker.execute_claim(object(), "stdio-worker", request, "/usr/bin/bwrap")


def test_new_worker_advertises_old_and_new_contracts_without_losing_legacy_identity(monkeypatch):
    observed = []
    class Client:
        def __init__(self, *args):
            pass
        def post(self, path, payload):
            observed.append(payload)
            raise KeyboardInterrupt()
    monkeypatch.setattr(worker, "ApiClient", Client)
    monkeypatch.setattr(worker.shutil, "which", lambda value: value)
    assert worker.main() == 0
    assert observed == [{"worker_id": observed[0]["worker_id"], "limit": 1,
        "supported_kinds": ["python", "repository_test"],
        "repository_executor_contract": worker.REPOSITORY_EXECUTOR_CONTRACT,
        "repository_executor_contracts": [worker.REPOSITORY_EXECUTOR_CONTRACT, CONTRACT]}]
