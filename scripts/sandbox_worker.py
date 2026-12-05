from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import resource
import shutil
import stat
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

if __package__:
    from . import fly_stdio_profile as stdio_profile
else:
    import fly_stdio_profile as stdio_profile


POLICY_VERSION = "sandbox-control-v1"
PYTHON_EXECUTOR_CONTRACT = "bwrap-python311-v1"
REPOSITORY_EXECUTOR_CONTRACT = "bwrap-python311-unittest-v2"
MAX_PYTHON_SOURCE_BYTES = 262144
MAX_REPOSITORY_SOURCE_BYTES = 2097152
POLL_SECONDS = 1.0
CONTROL_SECONDS = 1.0
WORKER_ID_PATTERN = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")
LAUNCHER_SETUP_FAILURE_EXIT = 125

# Trusted bubblewrap setup retains inherited NPROC under the outer container's
# PID ceiling; NPROC counts unrelated same-UID host processes before unsharing.
# This immutable, isolated stdlib launcher lowers both process limits and removes
# namespace/mount authority irreversibly before loading project code. Keep its
# reserved setup-failure exit fail-closed; it is not a functional test observation.
ISOLATED_PYTHON_LAUNCHER = """import sys

def confine_candidate():
    import ctypes
    import os
    import resource
    resource.setrlimit(resource.RLIMIT_NPROC, (1, 1))
    architectures = {
        "x86_64": (0xc000003e, [41, 53, 56, 57, 58, 101, 155, 161, 165, 166, 272, 308, 310, 311]),
        "aarch64": (0xc00000b7, [39, 40, 41, 51, 97, 117, 198, 199, 220, 268, 270, 271]),
    }
    machine = os.uname().machine
    if machine not in architectures or ctypes.sizeof(ctypes.c_void_p) != 8 or sys.byteorder != "little":
        raise RuntimeError("unsupported sandbox ABI")
    arch, denied = architectures[machine]
    # Native Linux UAPI: sockets/socketpair, namespace/process creation, mounts,
    # and cross-process access. io_uring can create sockets without socket(2),
    # so deny its entry points too. Trusted bwrap's loopback setup runs before
    # this filter; candidate policy is network:none and NPROC=1.
    denied += [425, 426, 427, 428, 429, 430, 431, 432, 433, 435, 438, 442]
    if machine == "x86_64":
        denied += list(range(512, 548))  # pre-5.4 x32 aliases
    class Instruction(ctypes.Structure):
        _fields_ = [("code", ctypes.c_ushort), ("jt", ctypes.c_ubyte),
                    ("jf", ctypes.c_ubyte), ("k", ctypes.c_uint)]
    class Program(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ushort), ("filter", ctypes.POINTER(Instruction))]
    # Load seccomp_data.arch before nr. Kill foreign ABIs, x32, and negative
    # syscall numbers; never let an ABI switch reinterpret the deny list.
    instructions = [(0x20, 0, 0, 4), (0x15, 1, 0, arch), (0x06, 0, 0, 0x80000000),
                    (0x20, 0, 0, 0), (0x35, 0, 1, 0x40000000), (0x06, 0, 0, 0x80000000)]
    for number in denied:
        instructions.extend([(0x15, 0, 1, number), (0x06, 0, 0, 0x00050001)])  # EPERM
    instructions.append((0x06, 0, 0, 0x7fff0000))  # ALLOW remaining native calls
    filters = (Instruction * len(instructions))(*(Instruction(*value) for value in instructions))
    program = Program(len(instructions), filters)
    prctl = ctypes.CDLL(None, use_errno=True).prctl
    zero = ctypes.c_ulong(0)
    if prctl(ctypes.c_int(38), ctypes.c_ulong(1), zero, zero, zero) != 0:
        raise RuntimeError("no-new-privileges unavailable")
    program_address = ctypes.cast(ctypes.byref(program), ctypes.c_void_p).value
    if prctl(ctypes.c_int(22), ctypes.c_ulong(2), ctypes.c_ulong(program_address), zero, zero) != 0:
        raise RuntimeError("seccomp unavailable")

try:
    confine_candidate()
except BaseException:
    print("Sandbox launcher confinement unavailable", file=sys.stderr)
    raise SystemExit(125) from None

import runpy
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


class WorkerError(RuntimeError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def normalized_base_url(value: str) -> str:
    parsed = urlsplit(value.rstrip("/"))
    loopback = parsed.hostname in {"127.0.0.1", "localhost", "::1"}
    if (
        not parsed.netloc
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path not in {"", "/"}
        or parsed.scheme not in ({"https"} | ({"http"} if loopback else set()))
    ):
        raise WorkerError("sandbox_worker_api_origin_invalid")
    return value.rstrip("/")


def safe_worker_id(value: str) -> str:
    if not WORKER_ID_PATTERN.fullmatch(value):
        raise WorkerError("sandbox_worker_id_invalid")
    return value


def validate_claim_policy(claim: dict) -> dict:
    policy = claim.get("policy")
    if not isinstance(policy, dict):
        raise WorkerError("sandbox_policy_invalid")
    executor = policy.get("executor")
    limits = policy.get("resource_limits")
    kind = claim.get("kind", "python")
    expected_contract = (
        executor.get("contract") if kind == "repository_test" and isinstance(executor, dict)
        and executor.get("contract") in {REPOSITORY_EXECUTOR_CONTRACT, stdio_profile.EXECUTOR_CONTRACT}
        else PYTHON_EXECUTOR_CONTRACT if kind == "python"
        else None
    )
    if (
        policy.get("version") != POLICY_VERSION
        or policy.get("network") != "none"
        or policy.get("dependencies") != []
        or policy.get("mounts") != []
        or policy.get("host_filesystem") is not False
        or policy.get("docker_socket") is not False
        or policy.get("production_secrets") is not False
        or policy.get("connector_credentials") is not False
        or policy.get("privileged_api_bridge") is not False
        or not isinstance(executor, dict)
        or expected_contract is None
        or executor.get("contract") != expected_contract
        or executor.get("network_namespace") != "private_empty"
        or executor.get("filesystem") != "minimal_readonly_runtime"
        or executor.get("environment") != "cleared"
        or executor.get("packages") != "stdlib_only"
        or not isinstance(limits, dict)
    ):
        raise WorkerError("sandbox_policy_invalid")
    required = {"wall_seconds", "cpu_seconds", "memory_mb", "disk_mb", "output_bytes"}
    artifacts = policy.get("artifacts")
    if (
        set(limits) != required
        or not isinstance(artifacts, dict)
        or artifacts.get("interactive_html") != {
            "path": "/tmp/shuddho-preview.html",
            "content_type": "text/html; charset=utf-8",
            "max_bytes": artifacts.get("interactive_html", {}).get("max_bytes")
            if isinstance(artifacts.get("interactive_html"), dict)
            else None,
        }
        or not isinstance(artifacts["interactive_html"]["max_bytes"], int)
        or not 4096 <= artifacts["interactive_html"]["max_bytes"] <= 65536
    ):
        raise WorkerError("sandbox_policy_invalid")
    wall = limits["wall_seconds"]
    cpu = limits["cpu_seconds"]
    memory = limits["memory_mb"]
    disk = limits["disk_mb"]
    output = limits["output_bytes"]
    if not (
        isinstance(wall, int)
        and isinstance(cpu, int)
        and isinstance(memory, int)
        and isinstance(disk, int)
        and isinstance(output, int)
        and 1 <= cpu <= wall <= 120
        and 64 <= memory <= 1024
        and 16 <= disk <= 512
        and 1024 <= output <= 65536
    ):
        raise WorkerError("sandbox_policy_invalid")
    return policy


def build_bwrap_command(
    source_path: Path,
    scratch_path: Path,
    policy: dict,
    *,
    bwrap_path: str = "/usr/bin/bwrap",
    python_executable: str = sys.executable,
    include_node: bool = False,
    repository_path: Path | None = None,
    launcher_path: Path | None = None,
    stdio_entrypoint: str | None = None,
) -> list[str]:
    if include_node:
        # Node's runtime and result policy require independent qualification.
        raise WorkerError("sandbox_policy_invalid")
    validate_claim_policy({
        "policy": policy,
        "kind": "repository_test" if repository_path is not None else "python",
    })
    if stdio_entrypoint is not None:
        if (repository_path is None or not stdio_profile.safe_path(stdio_entrypoint)
                or not stdio_entrypoint.endswith(".py")
                or policy["executor"]["contract"] != stdio_profile.EXECUTOR_CONTRACT):
            raise WorkerError("sandbox_policy_invalid")
    elif policy["executor"]["contract"] == stdio_profile.EXECUTOR_CONTRACT:
        raise WorkerError("sandbox_policy_invalid")
    source = source_path.resolve()
    scratch = scratch_path.resolve()
    if not source.is_file():
        raise WorkerError("sandbox_source_missing")
    if not scratch.is_dir():
        raise WorkerError("sandbox_scratch_missing")
    if not os.path.isabs(bwrap_path) or not os.path.isabs(python_executable):
        raise WorkerError("sandbox_runner_path_invalid")
    command = [
        bwrap_path,
        "--die-with-parent",
        "--new-session",
        "--unshare-user",
        "--unshare-pid",
        "--unshare-ipc",
        "--unshare-net",
        "--unshare-uts",
        "--cap-drop",
        "ALL",
        "--dir",
        "/proc",
        "--dev",
        "/dev",
        "--dir",
        "/usr",
        "--dir",
        "/usr/bin",
        "--ro-bind",
        python_executable,
        "/usr/bin/python3.11",
        "--ro-bind-try",
        "/usr/lib",
        "/usr/lib",
        "--ro-bind-try",
        "/lib",
        "/lib",
        "--ro-bind-try",
        "/lib64",
        "/lib64",
        "--bind",
        str(scratch),
        "/tmp",
        "--dir",
        "/work",
        "--ro-bind",
        str(source),
        "/work/main.py",
        "--chdir",
        "/repo" if repository_path is not None else "/work",
        "--clearenv",
        "--setenv",
        "HOME",
        "/tmp",
        "--setenv",
        "PATH",
        "/usr/bin",
        "--setenv",
        "TMPDIR",
        "/tmp",
        "--setenv",
        "PYTHONNOUSERSITE",
        "1",
        "--setenv",
        "PYTHONDONTWRITEBYTECODE",
        "1",
        "--setenv",
        "LANG",
        "C.UTF-8",
    ]
    if repository_path is not None:
        repository = repository_path.resolve()
        if not repository.is_dir():
            raise WorkerError("sandbox_source_integrity_failed")
        command.extend([
            "--dir",
            "/repo",
            "--ro-bind",
            str(repository),
            "/repo",
        ])
    if launcher_path is not None:
        launcher = launcher_path.resolve()
        if not launcher.is_file():
            raise WorkerError("sandbox_source_missing")
        command.extend(["--ro-bind", str(launcher), "/work/launcher.py"])
    # A fresh procfs is incompatible with Docker's protected/masked proc paths;
    # leave /proc empty instead of exposing the supervisor's processes. These
    # nonrecursive remounts close root/work and device scratch escapes while
    # preserving only the separately supervised writable /tmp bind.
    command.extend(["--remount-ro", "/dev/pts", "--remount-ro", "/dev", "--remount-ro", "/"])
    command.extend([
        "--",
        "/usr/bin/python3.11",
        "-I",
        "-S",
        "-B",
    ])
    if launcher_path is not None:
        command.append("/work/launcher.py")
    command.append("/work/main.py")
    if repository_path is not None:
        command.extend(["/repo", stdio_entrypoint or "/tmp/shuddho-repository-result.json"])
    return command


def decode_repository_snapshot(source: str) -> dict:
    """Validate inert input bytes before mounting a private immutable snapshot."""
    try:
        payload = stdio_profile.strict_json(source)
        if (not isinstance(payload, dict) or set(payload) != {"version", "files", "runners", "wall_seconds"}
                or type(payload["version"]) is not int or payload["version"] not in {2, 3}
                or type(payload["wall_seconds"]) is not int or not 1 <= payload["wall_seconds"] <= 120
                or not isinstance(payload["files"], list) or not 1 <= len(payload["files"]) <= 12
                or not isinstance(payload["runners"], list) or len(payload["runners"]) != 1):
            raise ValueError("invalid snapshot")
        seen, total = set(), 0
        for item in payload["files"]:
            if not isinstance(item, dict) or set(item) != {"path", "content_b64", "sha256", "byte_size"}:
                raise ValueError("invalid file")
            path = item["path"]
            if (not isinstance(path, str) or not 1 <= len(path) <= 512 or path.startswith("/")
                    or "\\" in path or any(ord(char) < 32 for char in path)
                    or any(part in {"", ".", ".."} for part in path.split("/")) or path in seen):
                raise ValueError("unsafe path")
            seen.add(path)
            raw = base64.b64decode(item["content_b64"], validate=True)
            if (type(item["byte_size"]) is not int or not 1 <= len(raw) <= 262144
                    or len(raw) != item["byte_size"] or b"\x00" in raw
                    or hashlib.sha256(raw).hexdigest() != item["sha256"]):
                raise ValueError("invalid content")
            raw.decode("utf-8")
            total += len(raw)
            if total > 524288:
                raise ValueError("snapshot too large")
        runner = payload["runners"][0]
        stdio = payload["version"] == 3
        if (not isinstance(runner, dict) or set(runner) != {"kind", "files"}
                or runner["kind"] != (stdio_profile.PROFILE if stdio else "python_unittest")
                or not isinstance(runner["files"], list)
                or not 1 <= len(runner["files"]) <= (1 if stdio else 12)
                or any(not isinstance(path, str) or path not in seen
                       or (not stdio and not path.endswith(".py")) for path in runner["files"])
                or len(set(runner["files"])) != len(runner["files"])):
            raise ValueError("unqualified runner")
        if stdio:
            manifest_path = runner["files"][0]
            manifest = next(item for item in payload["files"] if item["path"] == manifest_path)
            stdio_profile.parse_stdio_plan(base64.b64decode(manifest["content_b64"], validate=True), seen, manifest_path)
        return payload
    except (ValueError, TypeError, KeyError, UnicodeError):
        raise WorkerError("sandbox_source_integrity_failed") from None


def repository_harness(runners: list[dict]) -> str:
    # A dedicated receipt separates a bounded report from ordinary diagnostics.
    # Project Python shares this interpreter and can forge that report. Neither
    # its count nor outcome authenticates test execution; the API and UI must
    # retain the explicit unverified boundary even after process exit zero.
    return "TEST_FILES = " + repr(runners[0]["files"]) + "\n" + r'''
import hashlib
import importlib.util
import json
import pathlib
import sys
import unittest

root = pathlib.Path(sys.argv[1]).resolve()
receipt_path = pathlib.Path(sys.argv[2])
sys.path.insert(0, str(root))
receipt = {"version": 1, "profile": "python_unittest", "tests_run": 0,
           "failures": 0, "errors": 0, "skipped": 0, "outcome": "failed"}

def load_selected_module(name, path, *, package=False):
    # Parent initializers or earlier selected files may already have imported
    # this module. Reuse its matching snapshot origin, never a different file.
    if name in sys.modules:
        module = sys.modules[name]
        spec = getattr(module, "__spec__", None)
        origins = (getattr(module, "__file__", None), getattr(spec, "origin", None))
        if any(not isinstance(origin, str) or pathlib.Path(origin).resolve() != path for origin in origins):
            raise ImportError("Cached module does not match the selected snapshot")
        if package and (
            [pathlib.Path(item).resolve() for item in getattr(module, "__path__", ())] != [path.parent]
            or [pathlib.Path(item).resolve() for item in (spec.submodule_search_locations or ())] != [path.parent]
        ):
            raise ImportError("Cached package does not match the selected snapshot")
        return module
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError("Unable to load a selected test file")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    parent, _, child = name.rpartition(".")
    if parent:
        setattr(sys.modules[parent], child, module)
    return module

try:
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for relative in TEST_FILES:
        path = root.joinpath(*relative.split("/"))
        packages = []
        directory = path.parent
        while directory != root and directory.name.isidentifier() and (directory / "__init__.py").is_file():
            packages.append(directory)
            directory = directory.parent
        package_name = ""
        for directory in reversed(packages):
            package_name = (package_name + "." if package_name else "") + directory.name
            module = load_selected_module(package_name, directory / "__init__.py", package=True)
        if not package_name or path.name != "__init__.py":
            # Keep arbitrary nonpackage filenames supported without discovering
            # other test files. Only real package members need qualified names.
            leaf = (path.stem if package_name and path.stem.isidentifier()
                    else "_fly_test_" + hashlib.sha256(relative.encode("utf-8")).hexdigest()[:16])
            module_name = (package_name + "." if package_name else "") + leaf
            module = load_selected_module(module_name, path)
        suite.addTests(loader.loadTestsFromModule(module))
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=2).run(suite)
    receipt.update(tests_run=result.testsRun, failures=len(result.failures) + len(result.unexpectedSuccesses),
                   errors=len(result.errors), skipped=len(result.skipped))
    if result.testsRun > len(result.skipped) and result.wasSuccessful():
        receipt["outcome"] = "passed"
    elif result.testsRun == 0:
        print("No unittest cases were discovered.", file=sys.stderr)
except BaseException as error:
    receipt["errors"] += 1
    print("Unittest discovery/execution failed: " + type(error).__name__, file=sys.stderr)
with receipt_path.open("x", encoding="utf-8") as handle:
    json.dump(receipt, handle, sort_keys=True, separators=(",", ":"))
raise SystemExit(0 if receipt["outcome"] == "passed" else 1)
'''


def validate_repository_result(raw: bytes, return_code: int) -> dict:
    try:
        result = json.loads(raw.decode("utf-8"))
        if (not isinstance(result, dict)
                or set(result) != {"version", "profile", "tests_run", "failures", "errors", "skipped", "outcome"}
                or type(result["version"]) is not int or result["version"] != 1
                or result["profile"] != "python_unittest"
                or result["outcome"] not in {"passed", "failed"}
                or any(type(result[key]) is not int or not 0 <= result[key] <= 100000
                       for key in ("tests_run", "failures", "errors", "skipped"))):
            raise ValueError("invalid receipt")
        passed = result["outcome"] == "passed"
        if (passed != (return_code == 0) or (passed and (
                result["tests_run"] <= result["skipped"] or result["failures"] or result["errors"]))):
            raise ValueError("invalid completion")
        return result
    except (ValueError, TypeError, KeyError, UnicodeError):
        raise WorkerError("sandbox_repository_result_invalid") from None


def resource_limiter(policy: dict, *, allow_child_processes: bool = False, namespace_setup: bool = False):
    limits = policy["resource_limits"]
    cpu_seconds = int(limits["cpu_seconds"])
    memory_bytes = int(limits["memory_mb"]) * 1024 * 1024
    disk_bytes = int(limits["disk_mb"]) * 1024 * 1024
    file_bytes = disk_bytes if allow_child_processes else min(disk_bytes, int(limits["output_bytes"]))

    def apply() -> None:
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
        resource.setrlimit(resource.RLIMIT_AS, (memory_bytes, memory_bytes))
        resource.setrlimit(resource.RLIMIT_FSIZE, (file_bytes, file_bytes))
        resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
        # Before the new user namespace, NPROC also counts unrelated processes
        # sharing the host UID (for example a database in another container).
        # Keep the inherited limit for trusted bubblewrap setup; the read-only
        # launcher lowers hard and soft NPROC to one before loading user code.
        if hasattr(resource, "RLIMIT_NPROC") and not namespace_setup:
            process_limit = 8 if allow_child_processes else 1
            resource.setrlimit(resource.RLIMIT_NPROC, (process_limit, process_limit))
        if hasattr(resource, "RLIMIT_CORE"):
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    return apply


class ApiClient:
    def __init__(self, base_url: str, token: str):
        self.base_url = normalized_base_url(base_url)
        if len(token) < 32:
            raise WorkerError("sandbox_worker_token_invalid")
        self.token = token

    def post(self, path: str, payload: dict) -> dict:
        raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        request = urllib.request.Request(
            self.base_url + path,
            data=raw,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "X-Shuddho-Sandbox-Worker-Token": self.token,
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                body = response.read(3 * 1024 * 1024)
        except urllib.error.HTTPError as error:
            body = error.read(65536)
            try:
                value = json.loads(body.decode("utf-8"))
                code = value.get("error", {}).get("code")
            except Exception:
                code = None
            raise WorkerError(code or f"http_{error.code}") from None
        except (urllib.error.URLError, TimeoutError):
            raise WorkerError("sandbox_worker_api_unavailable") from None
        try:
            value = json.loads(body.decode("utf-8")) if body else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise WorkerError("sandbox_worker_api_invalid") from None
        if not isinstance(value, dict):
            raise WorkerError("sandbox_worker_api_invalid")
        return value


def terminate_group(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        pass


def read_bounded(handle, limit: int) -> bytes:
    handle.seek(0)
    value = handle.read(limit + 1)
    if len(value) > limit:
        raise WorkerError("sandbox_output_limit")
    return value


def read_artifact_file(path: Path, limit: int) -> bytes:
    if not hasattr(os, "O_NOFOLLOW"):
        raise WorkerError("sandbox_runner_unavailable")
    flags = os.O_RDONLY | os.O_NOFOLLOW
    try:
        descriptor = os.open(path, flags)
    except FileNotFoundError:
        raise WorkerError("sandbox_artifact_missing") from None
    except OSError:
        raise WorkerError("sandbox_artifact_invalid") from None
    try:
        metadata = os.fstat(descriptor)
        if (
            not stat.S_ISREG(metadata.st_mode)
            or metadata.st_nlink != 1
            or metadata.st_size < 1
            or metadata.st_size > limit
        ):
            raise WorkerError("sandbox_artifact_invalid")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(descriptor, min(65536, limit + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            if total > limit:
                raise WorkerError("sandbox_artifact_limit")
        return b"".join(chunks)
    finally:
        os.close(descriptor)


def directory_size(path: Path, limit: int) -> int:
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += (Path(root) / name).stat().st_size
            except FileNotFoundError:
                continue
            if total > limit:
                return total
    return total


def execute_claim(client: ApiClient, worker_id: str, claim: dict, bwrap_path: str) -> None:
    policy = validate_claim_policy(claim)
    execution_id = claim.get("id")
    source = claim.get("source")
    expected_hash = claim.get("source_sha256")
    expected_bytes = claim.get("source_bytes")
    runtime = claim.get("runtime")
    purpose = claim.get("purpose")
    kind = claim.get("kind", "python")
    if (
        not isinstance(execution_id, str)
        or not isinstance(source, str)
        or not isinstance(expected_hash, str)
        or not isinstance(expected_bytes, int)
        or runtime != "python311"
        or kind not in {"python", "repository_test"}
        or (kind == "repository_test" and (
            type(claim.get("attempt")) is not int or claim["attempt"] < 1))
        or purpose not in {"data_analysis", "code_task", "interactive_artifact"}
    ):
        raise WorkerError("sandbox_claim_invalid")
    source_bytes = source.encode("utf-8")
    source_limit = MAX_REPOSITORY_SOURCE_BYTES if kind == "repository_test" else MAX_PYTHON_SOURCE_BYTES
    if (
        len(source_bytes) > source_limit
        or len(source_bytes) != expected_bytes
        or hashlib.sha256(source_bytes).hexdigest() != expected_hash
    ):
        raise WorkerError("sandbox_source_integrity_failed")
    if kind == "repository_test" and policy["executor"]["contract"] == stdio_profile.EXECUTOR_CONTRACT:
        snapshot = decode_repository_snapshot(source)
        if snapshot["version"] != 3:
            raise WorkerError("sandbox_source_integrity_failed")
        manifest_path = snapshot["runners"][0]["files"][0]
        manifest = next(item for item in snapshot["files"] if item["path"] == manifest_path)
        try:
            plan = stdio_profile.parse_stdio_plan(base64.b64decode(manifest["content_b64"], validate=True),
                {item["path"] for item in snapshot["files"]}, manifest_path,
                cpu_seconds=policy["resource_limits"]["cpu_seconds"])
        except (ValueError, TypeError, UnicodeError):
            raise WorkerError("sandbox_source_integrity_failed") from None

        def control() -> None:
            try:
                value = client.post(f"/api/v1/internal/sandbox-worker/executions/{execution_id}/control",
                    {"worker_id": worker_id, "attempt": claim["attempt"]})
            except WorkerError:
                raise WorkerError("worker_interrupted") from None
            if not isinstance(value, dict) or value.get("action") != "continue":
                raise WorkerError("worker_interrupted")

        try:
            result = stdio_profile.execute_stdio_snapshot(snapshot, plan, policy,
                snapshot_sha256=expected_hash, attempt=claim["attempt"], bwrap_path=bwrap_path,
                python_executable=sys.executable, build_command=build_bwrap_command,
                resource_limiter=resource_limiter, control=control, terminate_group=terminate_group,
                directory_size=directory_size, launcher_source=ISOLATED_PYTHON_LAUNCHER,
                control_seconds=CONTROL_SECONDS)
        except stdio_profile.StdioExecutionError as error:
            raise WorkerError(error.code) from None
        client.post(f"/api/v1/internal/sandbox-worker/executions/{execution_id}/complete", {
            "worker_id": worker_id, "attempt": claim["attempt"], "policy_version": POLICY_VERSION,
            "executor_contract": stdio_profile.EXECUTOR_CONTRACT, **result,
            "sandbox_destroyed": True, "network_isolated": True,
            "filesystem_isolated": True, "environment_sanitized": True, "artifact": None,
        })
        return
    output_limit = int(policy["resource_limits"]["output_bytes"])
    wall_seconds = int(policy["resource_limits"]["wall_seconds"])
    disk_limit = int(policy["resource_limits"]["disk_mb"]) * 1024 * 1024

    with (
        tempfile.TemporaryDirectory(prefix="shuddho-sandbox-source-") as folder,
        tempfile.TemporaryDirectory(prefix="shuddho-sandbox-scratch-") as scratch_folder,
    ):
        source_path = Path(folder) / "main.py"
        launcher_path = Path(folder) / "launcher.py"
        launcher_path.write_text(ISOLATED_PYTHON_LAUNCHER, encoding="utf-8")
        launcher_path.chmod(0o400)
        scratch_path = Path(scratch_folder)
        is_repository = kind == "repository_test"
        repository_path = None
        if is_repository:
            snapshot = decode_repository_snapshot(source)
            if snapshot["version"] != 2:
                raise WorkerError("sandbox_source_integrity_failed")
            repository_path = Path(folder) / "repository"
            repository_path.mkdir(mode=0o700)
            try:
                for item in snapshot["files"]:
                    target = repository_path.joinpath(*item["path"].split("/"))
                    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                    with target.open("xb") as handle:
                        handle.write(base64.b64decode(item["content_b64"], validate=True))
                    target.chmod(0o400)
            except (OSError, ValueError):
                raise WorkerError("sandbox_source_integrity_failed") from None
            source_path.write_text(repository_harness(snapshot["runners"]), encoding="utf-8")
        else:
            source_path.write_bytes(source_bytes)
        source_path.chmod(0o400)
        executor_contract = REPOSITORY_EXECUTOR_CONTRACT if is_repository else PYTHON_EXECUTOR_CONTRACT
        command = build_bwrap_command(
            source_path,
            scratch_path,
            policy,
            bwrap_path=bwrap_path,
            python_executable=sys.executable,
            launcher_path=launcher_path,
            **({"repository_path": repository_path} if is_repository else {}),
        )
        with tempfile.TemporaryFile() as stdout_file, tempfile.TemporaryFile() as stderr_file:
            started = time.monotonic()
            try:
                process = subprocess.Popen(
                    command,
                    stdin=subprocess.DEVNULL,
                    stdout=stdout_file,
                    stderr=stderr_file,
                    env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
                    preexec_fn=resource_limiter(policy, namespace_setup=True),
                    start_new_session=True,
                    close_fds=True,
                )
            except (OSError, subprocess.SubprocessError):
                raise WorkerError("sandbox_runner_unavailable") from None

            monitor_stop = threading.Event()
            monitor_errors: list[str] = []

            def enforce_limits() -> None:
                while not monitor_stop.wait(0.05):
                    try:
                        code = (
                            "sandbox_timeout" if time.monotonic() - started >= wall_seconds
                            else "sandbox_output_limit"
                            if is_repository and any(os.fstat(handle.fileno()).st_size >= output_limit
                                for handle in (stdout_file, stderr_file))
                            else "sandbox_resource_limit"
                            if directory_size(scratch_path, disk_limit) > disk_limit
                            else None
                        )
                    except Exception:
                        # Inability to inspect the reviewed filesystem bound is
                        # not authority to leave untrusted code running. This
                        # includes deep-tree RecursionError on Python 3.11.
                        code = "sandbox_resource_limit"
                    if code is not None:
                        if process.poll() is None:
                            monitor_errors.append(code)
                            terminate_group(process)
                        return

            monitor = threading.Thread(target=enforce_limits, daemon=True)
            try:
                monitor.start()
                next_control = started
                interrupted = None
                timed_out = False
                while process.poll() is None:
                    now = time.monotonic()
                    if now - started >= wall_seconds:
                        timed_out = True
                        terminate_group(process)
                        break
                    if directory_size(scratch_path, disk_limit) > disk_limit:
                        terminate_group(process)
                        raise WorkerError("sandbox_resource_limit")
                    if now >= next_control:
                        try:
                            control = client.post(
                                f"/api/v1/internal/sandbox-worker/executions/{execution_id}/control",
                                {"worker_id": worker_id,
                                 **({"attempt": claim["attempt"]} if is_repository else {})},
                            )
                        except WorkerError as error:
                            # A failed heartbeat cannot renew the worker's lease.
                            # The server may already have revoked authorization,
                            # and a lost/invalid response does not prove otherwise.
                            interrupted = (
                                "claim_lost"
                                if error.code == "sandbox_worker_claim_invalid"
                                else "control_unavailable"
                            )
                            terminate_group(process)
                            break
                        else:
                            if control.get("action") == "stop":
                                interrupted = str(control.get("reason") or "worker_interrupted")
                                terminate_group(process)
                                break
                            if control.get("action") != "continue":
                                # Do not interpret an unexpected or empty response
                                # as a grant to keep running untrusted code.
                                interrupted = "control_invalid"
                                terminate_group(process)
                                break
                        next_control = now + CONTROL_SECONDS
                    time.sleep(0.1)

                if monitor_errors:
                    raise WorkerError(monitor_errors[0])

                elapsed_ms = max(0, int((time.monotonic() - started) * 1000))
                if timed_out:
                    raise WorkerError("sandbox_timeout")
                if interrupted:
                    raise WorkerError("worker_interrupted")

                return_code = process.wait()
                try:
                    stdout_raw = read_bounded(stdout_file, output_limit)
                    stderr_raw = read_bounded(stderr_file, output_limit)
                except WorkerError:
                    raise
                if return_code == LAUNCHER_SETUP_FAILURE_EXIT:
                    raise WorkerError("sandbox_runner_unavailable")
                if return_code == -getattr(signal, "SIGXFSZ", 25):
                    raise WorkerError("sandbox_output_limit")
                if return_code in {
                    -getattr(signal, "SIGKILL", 9),
                    -getattr(signal, "SIGSEGV", 11),
                }:
                    raise WorkerError("sandbox_resource_limit")

                stdout = stdout_raw.decode("utf-8", errors="replace")
                stderr = stderr_raw.decode("utf-8", errors="replace")
                repository_test = None
                if is_repository:
                    if len(stdout_raw) >= output_limit or len(stderr_raw) >= output_limit:
                        raise WorkerError("sandbox_output_limit")
                    try:
                        raw_result = read_artifact_file(scratch_path / "shuddho-repository-result.json", 4096)
                    except WorkerError:
                        raise WorkerError("sandbox_repository_result_invalid") from None
                    repository_test = validate_repository_result(raw_result, return_code)
                artifact = None
                if return_code == 0 and purpose == "interactive_artifact":
                    artifact_limit = int(policy["artifacts"]["interactive_html"]["max_bytes"])
                    artifact_body = read_artifact_file(
                        scratch_path / "shuddho-preview.html",
                        artifact_limit,
                    )
                    artifact = {
                        "kind": "interactive_html",
                        "body_b64": base64.b64encode(artifact_body).decode("ascii"),
                        "sha256": hashlib.sha256(artifact_body).hexdigest(),
                        "byte_size": len(artifact_body),
                    }
                completion = {
                    "worker_id": worker_id,
                    "policy_version": POLICY_VERSION,
                    "executor_contract": executor_contract,
                    "exit_code": return_code,
                    "stdout": stdout,
                    "stderr": stderr,
                    "elapsed_ms": elapsed_ms,
                    "sandbox_destroyed": True,
                    "network_isolated": True,
                    "filesystem_isolated": True,
                    "environment_sanitized": True,
                    "artifact": artifact,
                }
                if repository_test is not None:
                    completion["repository_test"] = repository_test
                    completion["attempt"] = claim["attempt"]
            finally:
                # Every exit, including an unexpected transport/filesystem
                # exception, must reap the process before removing its files.
                monitor_stop.set()
                if process.poll() is None:
                    terminate_group(process)
                if monitor.ident is not None:
                    monitor.join()

    # Destruction is attested only after output handles and both private
    # directories have closed successfully. A lost response cannot leave the
    # source/scratch behind after the server accepted this observation.
    if monitor_errors:
        raise WorkerError(monitor_errors[0])
    client.post(
        f"/api/v1/internal/sandbox-worker/executions/{execution_id}/complete",
        completion,
    )


def main() -> int:
    try:
        api_base = os.environ.get("SHUDDHO_SANDBOX_API_BASE_URL", "")
        token = os.environ.get("SHUDDHO_SANDBOX_WORKER_TOKEN", "")
        worker_id = safe_worker_id(
            os.environ.get("SHUDDHO_SANDBOX_WORKER_ID")
            or f"sandbox-{os.uname().nodename[:48]}"
        )
        bwrap_path = os.environ.get("SHUDDHO_SANDBOX_BWRAP_PATH", "/usr/bin/bwrap")
        if not os.path.isabs(bwrap_path) or shutil.which(bwrap_path) != bwrap_path:
            raise WorkerError("sandbox_runner_unavailable")
        client = ApiClient(api_base, token)
    except WorkerError as error:
        sys.stderr.write(f"Sandbox worker startup refused: {error.code}\n")
        return 1

    while True:
        try:
            value = client.post(
                "/api/v1/internal/sandbox-worker/claim",
                {"worker_id": worker_id, "limit": 1, "supported_kinds": ["python", "repository_test"],
                 "repository_executor_contract": REPOSITORY_EXECUTOR_CONTRACT,
                 "repository_executor_contracts": [REPOSITORY_EXECUTOR_CONTRACT, stdio_profile.EXECUTOR_CONTRACT]},
            )
            execution = (value.get("executions") or [None])[0]
            if execution:
                try:
                    execute_claim(client, worker_id, execution, bwrap_path)
                except WorkerError as error:
                    try:
                        client.post(
                            f"/api/v1/internal/sandbox-worker/executions/{execution['id']}/fail",
                            {
                                "worker_id": worker_id,
                                **({"attempt": execution["attempt"]}
                                   if execution.get("kind") == "repository_test" else {}),
                                "error_code": error.code
                                if error.code
                                in {
                                    "sandbox_timeout",
                                    "sandbox_output_limit",
                                    "sandbox_resource_limit",
                                    "sandbox_runner_unavailable",
                                    "sandbox_policy_invalid",
                                    "sandbox_source_integrity_failed",
                                    "sandbox_repository_result_invalid",
                                    "sandbox_artifact_missing",
                                    "sandbox_artifact_invalid",
                                    "sandbox_artifact_unsafe",
                                    "sandbox_artifact_limit",
                                    "sandbox_artifact_encoding",
                                    "sandbox_artifact_integrity_failed",
                                    "worker_interrupted",
                                }
                                else "sandbox_execution_failed",
                                "sandbox_destroyed": True,
                            },
                        )
                    except (WorkerError, KeyError):
                        pass
            else:
                time.sleep(POLL_SECONDS)
        except KeyboardInterrupt:
            return 0
        except WorkerError as error:
            if error.code in {
                "sandbox_worker_unauthorized",
                "sandbox_worker_api_origin_invalid",
                "sandbox_worker_token_invalid",
            }:
                sys.stderr.write("Sandbox worker authentication or policy check failed; refusing to continue.\n")
                return 1
            time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    raise SystemExit(main())
