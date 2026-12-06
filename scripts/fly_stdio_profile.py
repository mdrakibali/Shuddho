"""Constrained functional cases, with an oracle outside candidate execution.

The pure parser/receipt functions are shared by the API and standalone worker.
The supervisor imports no candidate module and accepts no candidate test report.
Actual namespace isolation remains the existing worker launcher responsibility.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import signal
import subprocess
import tempfile
import threading
import time


PROFILE = "python_stdio_v1"
EXECUTOR_CONTRACT = "bwrap-python311-stdio-v1"
# Reserved by the immutable launcher for failure before candidate execution.
LAUNCHER_SETUP_FAILURE_EXIT = 125
MAX_CASES = 8
MAX_CASE_BYTES = 4096
MAX_MANIFEST_BYTES = 262144
_SHA = re.compile(r"^[a-f0-9]{64}$")
_EMPTY_SHA = hashlib.sha256(b"").hexdigest()
_PLAN_KEYS = {"version", "profile", "entrypoint", "cases"}
_PLAN_METADATA = {"case_manifest_path", "case_manifest_sha256", "plan_sha256"}
_CASE_KEYS = {"id", "stdin", "expected_stdout"}
_RESULT_KEYS = {"version", "profile", "tests_run", "failures", "errors", "skipped", "outcome",
                "declared_cases", "case_manifest_path", "case_manifest_sha256", "plan_sha256",
                "snapshot_sha256", "attempt", "entrypoint", "cases"}
_OBSERVATION_KEYS = {"id", "exit_code", "stdout_bytes", "stdout_sha256", "stderr_bytes",
                     "stderr_sha256", "elapsed_ms", "passed"}


def canonical_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _uint(value: object) -> bool:
    return type(value) is int and value >= 0


def _sha(value: object) -> bool:
    return type(value) is str and _SHA.fullmatch(value) is not None


def safe_path(value: object) -> bool:
    return (type(value) is str and 1 <= len(value) <= 512 and not value.startswith("/")
            and "\\" not in value and not any(ord(c) < 32 or ord(c) == 127 for c in value)
            and all(part not in {"", ".", ".."} for part in value.split("/")))


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "Duplicate JSON keys are not allowed.")
        result[key] = value
    return result


def strict_json(raw: bytes | str):
    def invalid_constant(_value):
        raise ValueError("Non-finite JSON values are not allowed.")
    try:
        return json.loads(raw, object_pairs_hook=_unique_pairs, parse_constant=invalid_constant)
    except RecursionError:
        raise ValueError("JSON nesting exceeds the supported inert input depth.") from None


def parse_stdio_plan(raw: bytes | str, available_paths, case_manifest_path: str,
                     *, cpu_seconds: int | None = None) -> dict:
    """Validate inert source bytes and return original cases plus derived hashes.

    The returned dict has the four input keys plus case_manifest_path,
    case_manifest_sha256 (exact raw bytes), and plan_sha256 (canonical input).
    Callers admitting/executing work must supply the suite's integer CPU budget.
    No executable expressions, shell commands or comparison callbacks exist.
    """
    _require(type(raw) in (bytes, str), "The case manifest must be UTF-8 JSON bytes.")
    encoded = raw.encode("utf-8") if isinstance(raw, str) else raw
    _require(0 < len(encoded) <= MAX_MANIFEST_BYTES, "The case manifest is empty or oversized.")
    _require(safe_path(case_manifest_path), "The case manifest path is unsafe.")
    _require(not isinstance(available_paths, (str, bytes)), "Available paths must be a collection.")
    paths = set(available_paths)
    _require(case_manifest_path in paths and all(safe_path(path) for path in paths),
             "The case manifest must belong to the exact verified snapshot.")
    value = strict_json(encoded.decode("utf-8"))
    _require(type(value) is dict and set(value) == _PLAN_KEYS, "The case manifest keys are invalid.")
    _require(type(value["version"]) is int and value["version"] == 1 and value["profile"] == PROFILE,
             "The functional profile version is unsupported.")
    entrypoint = value["entrypoint"]
    _require(safe_path(entrypoint) and entrypoint.endswith(".py") and entrypoint in paths
             and entrypoint != case_manifest_path, "The entrypoint must be a selected Python file.")
    cases = value["cases"]
    _require(type(cases) is list and 1 <= len(cases) <= MAX_CASES, "Declare 1–8 functional cases.")
    if cpu_seconds is not None:
        _require(type(cpu_seconds) is int and len(cases) <= cpu_seconds <= 120,
                 "Each functional case needs an allocation within the suite CPU budget.")
    seen = set()
    for case in cases:
        _require(type(case) is dict and set(case) == _CASE_KEYS, "Functional case keys are invalid.")
        identifier = case["id"]
        _require(type(identifier) is str and 1 <= len(identifier) <= 64 and identifier.strip() == identifier
                 and not any(ord(c) < 32 or ord(c) == 127 for c in identifier)
                 and identifier not in seen, "Functional case IDs must be unique bounded text.")
        seen.add(identifier)
        for key in ("stdin", "expected_stdout"):
            _require(type(case[key]) is str and len(case[key].encode("utf-8")) <= MAX_CASE_BYTES,
                     "Functional inputs and expectations must be bounded UTF-8 text.")
    return {**value, "case_manifest_path": case_manifest_path,
            "case_manifest_sha256": hashlib.sha256(encoded).hexdigest(),
            "plan_sha256": hashlib.sha256(canonical_bytes(value)).hexdigest()}


def validate_stdio_receipt(receipt: object, plan: dict, snapshot_sha256: str,
                           attempt: int, output_limit: int) -> dict:
    """Derive outcomes/counts from original expectations and actual observations.

    The child is never a source of counts, outcomes or expected output. The API
    supplies its current verified plan, stored snapshot/attempt and policy limit.
    Returns a canonical defensive copy; inconsistent/missing evidence raises ValueError.
    """
    _require(type(plan) is dict and set(plan) == _PLAN_KEYS | _PLAN_METADATA,
             "A parsed functional plan is required.")
    _require(plan["plan_sha256"] == hashlib.sha256(canonical_bytes(
        {key: plan[key] for key in _PLAN_KEYS})).hexdigest(), "Functional plan digest changed.")
    _require(type(receipt) is dict and set(receipt) == _RESULT_KEYS, "Functional receipt keys are invalid.")
    _require(_sha(snapshot_sha256) and type(attempt) is int and attempt >= 1
             and type(output_limit) is int and output_limit > 0, "Expected receipt identity is invalid.")
    _require(type(receipt["version"]) is int and receipt["version"] == 2
             and receipt["profile"] == PROFILE, "Functional receipt profile/version is invalid.")
    for key in ("case_manifest_path", "case_manifest_sha256", "plan_sha256", "entrypoint"):
        _require(receipt[key] == plan[key], "Functional receipt does not match the original plan.")
    _require(receipt["snapshot_sha256"] == snapshot_sha256 and type(receipt["attempt"]) is int
             and receipt["attempt"] == attempt, "Functional receipt does not match the exact snapshot/attempt.")
    rows = receipt["cases"]
    _require(type(rows) is list and len(rows) == len(plan["cases"]) and 1 <= len(rows) <= MAX_CASES,
             "Functional receipt must contain every original case exactly once.")
    failures = errors = output_bytes = 0
    for expected, row in zip(plan["cases"], rows):
        _require(type(row) is dict and set(row) == _OBSERVATION_KEYS and row["id"] == expected["id"],
                 "Functional receipt case inventory is invalid.")
        _require(type(row["exit_code"]) is int and -255 <= row["exit_code"] <= 255
                 and _uint(row["elapsed_ms"]) and row["elapsed_ms"] <= 120000
                 and type(row["passed"]) is bool, "Functional observation types are invalid.")
        _require(row["exit_code"] != LAUNCHER_SETUP_FAILURE_EXIT,
                 "Launcher setup failure is not a functional case observation.")
        for stream in ("stdout", "stderr"):
            size, digest = row[stream + "_bytes"], row[stream + "_sha256"]
            _require(_uint(size) and _sha(digest) and (size > 0 or digest == _EMPTY_SHA),
                     "Functional output observation is invalid.")
            output_bytes += size
        expected_bytes = expected["expected_stdout"].encode("utf-8")
        passed = (row["exit_code"] == 0 and row["stdout_bytes"] == len(expected_bytes)
                  and row["stdout_sha256"] == hashlib.sha256(expected_bytes).hexdigest())
        _require(row["passed"] is passed, "Functional outcome contradicts the original expectation.")
        errors += row["exit_code"] != 0
        failures += row["exit_code"] == 0 and not passed
    counts = {"declared_cases": len(rows), "tests_run": len(rows), "failures": failures,
              "errors": errors, "skipped": 0}
    for key, expected in counts.items():
        _require(_uint(receipt[key]) and receipt[key] == expected, "Functional counts contradict original cases.")
    _require(receipt["outcome"] == ("failed" if failures or errors else "passed"),
             "Functional suite outcome contradicts original cases.")
    _require(output_bytes + len(canonical_bytes(receipt)) <= output_limit,
             "Functional output exceeds the shared output budget.")
    return strict_json(canonical_bytes(receipt))


class StdioExecutionError(RuntimeError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _child_cpu_seconds() -> float:
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return usage.ru_utime + usage.ru_stime


_CANDIDATE_BOOTSTRAP = """import pathlib
import runpy
import sys
root = pathlib.Path(sys.argv[1])
entrypoint = root.joinpath(*sys.argv[2].split('/'))
sys.path.insert(0, str(root))
sys.path.insert(0, str(entrypoint.parent))
sys.argv = [str(entrypoint)]
runpy.run_path(str(entrypoint), run_name='__main__')
"""


def execute_stdio_snapshot(snapshot: dict, plan: dict, policy: dict, *, snapshot_sha256: str,
                           attempt: int, bwrap_path: str, python_executable: str,
                           build_command, resource_limiter, control, terminate_group,
                           directory_size, launcher_source: str, control_seconds: float = 1.0) -> dict:
    """Execute one bounded suite, returning only after private cleanup succeeds.

    Hooks reuse the existing production launch, limits, control and kill paths.
    Tests may substitute namespace launch only; that is not isolation evidence.
    """
    limits = policy["resource_limits"]
    output_limit = int(limits["output_bytes"])
    cpu_limit = int(limits["cpu_seconds"])
    disk_limit = int(limits["disk_mb"]) * 1024 * 1024
    count = len(plan["cases"])
    if not 1 <= count <= min(MAX_CASES, cpu_limit):
        raise StdioExecutionError("sandbox_source_integrity_failed")
    started = time.monotonic()
    deadline = started + int(limits["wall_seconds"])
    cpu_start = _child_cpu_seconds()
    used_output = 0
    stdout_parts: list[bytes] = []
    stderr_parts: list[bytes] = []
    observations = []

    def check_budget() -> None:
        if time.monotonic() >= deadline:
            raise StdioExecutionError("sandbox_timeout")
        if _child_cpu_seconds() - cpu_start > cpu_limit:
            raise StdioExecutionError("sandbox_resource_limit")

    with tempfile.TemporaryDirectory(prefix="shuddho-sandbox-source-") as folder:
        root = Path(folder)
        repository = root / "repository"
        repository.mkdir(mode=0o700)
        for item in snapshot["files"]:
            if item["path"] == plan["case_manifest_path"]:
                continue  # The authoritative oracle is never in the child mount.
            if not safe_path(item["path"]):
                raise StdioExecutionError("sandbox_source_integrity_failed")
            path = repository.joinpath(*item["path"].split("/"))
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with path.open("xb") as handle:
                handle.write(base64.b64decode(item["content_b64"], validate=True))
            path.chmod(0o400)
        source_path, launcher_path = root / "main.py", root / "launcher.py"
        source_path.write_text(_CANDIDATE_BOOTSTRAP, encoding="utf-8")
        launcher_path.write_text(launcher_source, encoding="utf-8")
        source_path.chmod(0o400); launcher_path.chmod(0o400)
        for index, case in enumerate(plan["cases"]):
            check_budget()
            control()  # Each case needs fresh authority; prior continue is not a grant.
            check_budget()
            allocation = cpu_limit // count + (index < cpu_limit % count)
            case_policy = {**policy, "resource_limits": {**limits, "cpu_seconds": allocation}}
            input_path = root / f"input-{index}"
            input_path.write_bytes(case["stdin"].encode("utf-8"))
            input_path.chmod(0o400)
            with (tempfile.TemporaryDirectory(prefix="shuddho-sandbox-scratch-") as scratch_folder,
                  input_path.open("rb") as stdin_file):
                scratch = Path(scratch_folder)
                command = build_command(source_path, scratch, case_policy, bwrap_path=bwrap_path,
                    python_executable=python_executable, launcher_path=launcher_path,
                    repository_path=repository, stdio_entrypoint=plan["entrypoint"])
                check_budget()
                case_started = time.monotonic()
                try:
                    process = subprocess.Popen(command, stdin=stdin_file, stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE, env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
                        preexec_fn=resource_limiter(case_policy, namespace_setup=True),
                        start_new_session=True, close_fds=True, bufsize=0)
                except (OSError, subprocess.SubprocessError):
                    raise StdioExecutionError("sandbox_runner_unavailable") from None
                stop = threading.Event()
                monitor_errors: list[str] = []
                pipes = (process.stdout, process.stderr)
                buffers = (bytearray(), bytearray())
                open_streams = {0, 1}
                current_output = 0

                def drain_output() -> None:
                    nonlocal current_output
                    # Only the watchdog drains while it is live. The main
                    # thread drains after join, so no candidate-controlled
                    # seek/truncate can retract an already observed byte.
                    for stream in tuple(open_streams):
                        while True:
                            try:
                                raw = os.read(pipes[stream].fileno(), 4096)
                            except BlockingIOError:
                                break
                            if not raw:
                                open_streams.discard(stream)
                                break
                            current_output += len(raw)
                            if used_output + current_output > output_limit:
                                raise StdioExecutionError("sandbox_output_limit")
                            buffers[stream].extend(raw)

                def inspect_limits() -> str | None:
                    if time.monotonic() >= deadline:
                        return "sandbox_timeout"
                    if used_output + current_output > output_limit:
                        return "sandbox_output_limit"
                    if directory_size(scratch, disk_limit) > disk_limit:
                        return "sandbox_resource_limit"
                    return None

                def monitor_limits() -> None:
                    while not stop.is_set():
                        try:
                            drain_output()
                            code = inspect_limits()
                        except StdioExecutionError as error:
                            code = error.code
                        except Exception:
                            code = "sandbox_resource_limit"
                        if code is not None:
                            monitor_errors.append(code)
                            terminate_group(process)
                            return
                        if process.poll() is not None and not open_streams:
                            return
                        stop.wait(0.01)

                monitor = threading.Thread(target=monitor_limits, daemon=True)
                try:
                    for pipe in pipes:
                        os.set_blocking(pipe.fileno(), False)
                    monitor.start()
                    next_control = case_started  # Bound a blocked first live heartbeat too.
                    while process.poll() is None:
                        code = inspect_limits()
                        if code:
                            raise StdioExecutionError(code)
                        if time.monotonic() >= next_control:
                            control()
                            next_control = time.monotonic() + control_seconds
                        time.sleep(0.025)
                    return_code = process.wait()
                    if monitor.ident is not None:
                        # The reader/watchdog cannot block on untrusted output:
                        # both pipes are nonblocking and the shared deadline is
                        # enforced even after a child's exit.
                        monitor.join()
                    if monitor_errors:
                        raise StdioExecutionError(monitor_errors[0])
                    drain_output()
                    if open_streams:
                        raise StdioExecutionError("sandbox_resource_limit")
                    # A short-lived process can finish between watchdog ticks.
                    # Final disk/output/time inspection is still mandatory.
                    final_limit = inspect_limits()
                    if final_limit:
                        raise StdioExecutionError(final_limit)
                    check_budget()
                    if return_code == LAUNCHER_SETUP_FAILURE_EXIT:
                        # Failed launcher isolation setup is not a functional
                        # case. Candidate use of 125 only denies its own result.
                        raise StdioExecutionError("sandbox_runner_unavailable")
                    if return_code == -getattr(signal, "SIGXFSZ", 25):
                        raise StdioExecutionError("sandbox_output_limit")
                    if return_code in {-signal.SIGKILL, -signal.SIGSEGV, -getattr(signal, "SIGXCPU", 24)}:
                        raise StdioExecutionError("sandbox_resource_limit")
                    used_output += current_output
                    stdout_raw, stderr_raw = map(bytes, buffers)
                    passed = return_code == 0 and stdout_raw == case["expected_stdout"].encode("utf-8")
                    observations.append({"id": case["id"], "exit_code": return_code,
                        "stdout_bytes": len(stdout_raw), "stdout_sha256": hashlib.sha256(stdout_raw).hexdigest(),
                        "stderr_bytes": len(stderr_raw), "stderr_sha256": hashlib.sha256(stderr_raw).hexdigest(),
                        "elapsed_ms": max(0, int((time.monotonic() - case_started) * 1000)), "passed": passed})
                    stdout_parts.append(stdout_raw); stderr_parts.append(stderr_raw)
                finally:
                    stop.set()
                    if process.poll() is None:
                        terminate_group(process)
                    if monitor.ident is not None:
                        monitor.join()
                    for pipe in pipes:
                        pipe.close()
                if monitor_errors:
                    raise StdioExecutionError(monitor_errors[0])
            input_path.unlink()
            check_budget()
        check_budget()
    # Both read-only input/source and every per-case scratch have been removed.
    control()  # Cleanup may block or overlap revocation; obtain fresh authority.
    check_budget()
    errors = sum(row["exit_code"] != 0 for row in observations)
    failures = sum(row["exit_code"] == 0 and not row["passed"] for row in observations)
    receipt = {"version": 2, "profile": PROFILE, "tests_run": count,
        "failures": failures, "errors": errors, "skipped": 0,
        "outcome": "failed" if failures or errors else "passed", "declared_cases": count,
        **{key: plan[key] for key in _PLAN_METADATA}, "entrypoint": plan["entrypoint"],
        "snapshot_sha256": snapshot_sha256, "attempt": attempt, "cases": observations}
    stdout = b"".join(stdout_parts).decode("utf-8", errors="replace")
    stderr = b"".join(stderr_parts).decode("utf-8", errors="replace")
    if len(stdout.encode()) + len(stderr.encode()) + len(canonical_bytes(receipt)) > output_limit:
        raise StdioExecutionError("sandbox_output_limit")
    receipt = validate_stdio_receipt(receipt, plan, snapshot_sha256, attempt, output_limit)
    return {"exit_code": 1 if failures or errors else 0, "stdout": stdout, "stderr": stderr,
            "elapsed_ms": max(0, int((time.monotonic() - started) * 1000)), "repository_test": receipt}
