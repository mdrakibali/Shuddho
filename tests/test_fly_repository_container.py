"""Opt-in real worker-image qualification, mandatory in its explicit CI lane."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import textwrap

import pytest


def test_fly_repository_isolated_worker_container():
    image = os.environ.get("SHUDDHO_FLY_WORKER_IMAGE")
    required = os.environ.get("SHUDDHO_REQUIRE_FLY_WORKER_ISOLATION") == "true"
    if not image and not required:
        pytest.skip("Real worker-image qualification runs in the explicit isolated-container lane")
    assert image, "SHUDDHO_FLY_WORKER_IMAGE is required"
    assert shutil.which("docker"), "Docker is required for the mandatory worker-image qualification"
    apparmor_profile = os.environ.get("SHUDDHO_FLY_WORKER_APPARMOR_PROFILE")
    assert apparmor_profile == "shuddho-sandbox-worker", "Load and select the reviewed per-container AppArmor profile"
    program = textwrap.dedent(r'''
        import base64
        import hashlib
        import json
        import os
        from pathlib import Path
        import socket
        import tempfile
        import sandbox_worker
        from sandbox_worker import execute_claim, WorkerError

        label = Path('/proc/self/attr/current').read_text().strip()
        status = dict(line.split(':', 1) for line in Path('/proc/self/status').read_text().splitlines() if ':' in line)
        assert (os.geteuid(), os.getegid()) == (65532, 65532)
        assert label == 'shuddho-sandbox-worker (enforce)', label
        assert status['NoNewPrivs'].strip() == '1'
        assert all(int(status[key].strip(), 16) == 0 for key in ('CapEff', 'CapPrm', 'CapBnd'))

        # Controlled fixtures contain no private input. Preserve bounded runner
        # diagnostics when startup fails before the worker can write a report;
        # the production worker's generic errors and cleanup remain unchanged.
        runner_output = []
        read_bounded = sandbox_worker.read_bounded
        def capture_runner_output(handle, limit):
            value = read_bounded(handle, limit)
            runner_output.append(value[:2048].decode('utf-8', errors='replace'))
            return value
        sandbox_worker.read_bounded = capture_runner_output

        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        port = listener.getsockname()[1]
        policy = {
            "version": "sandbox-control-v1", "network": "none", "dependencies": [],
            "mounts": [], "host_filesystem": False, "docker_socket": False,
            "production_secrets": False, "connector_credentials": False,
            "privileged_api_bridge": False,
            "resource_limits": {"wall_seconds": 8, "cpu_seconds": 5,
                "memory_mb": 256, "disk_mb": 16, "output_bytes": 65536},
            "artifacts": {"interactive_html": {"path": "/tmp/shuddho-preview.html",
                "content_type": "text/html; charset=utf-8", "max_bytes": 4096}},
            "executor": {"contract": "bwrap-python311-unittest-v2",
                "network_namespace": "private_empty", "filesystem": "minimal_readonly_runtime",
                "environment": "cleared", "packages": "stdlib_only"},
        }
        completed = []
        def private_paths():
            return set(Path(tempfile.gettempdir()).glob("shuddho-sandbox-*"))
        before = private_paths()
        class Client:
            def post(self, path, payload):
                if path.endswith("/control"):
                    return {"action": "continue"}
                assert path.endswith("/complete")
                assert private_paths() == before, "Private source/scratch survived published completion"
                completed.append(payload)
                return {}
        def run(name, content="", *, wall=8, kind="repository_test", files=None, selected=None):
            limits = dict(policy["resource_limits"], wall_seconds=wall, cpu_seconds=min(wall, 5))
            current_policy = dict(policy, resource_limits=limits)
            if kind == "python":
                current_policy["executor"] = dict(policy["executor"], contract="bwrap-python311-v1")
                source = content
            else:
                entries = []
                for path, value in sorted((files if files is not None else {"test_case.py": content}).items()):
                    raw = value.encode()
                    entries.append({"path": path, "content_b64": base64.b64encode(raw).decode(),
                        "sha256": hashlib.sha256(raw).hexdigest(), "byte_size": len(raw)})
                source = json.dumps({"version": 2, "wall_seconds": wall,
                    "files": entries,
                    "runners": [{"kind": "python_unittest", "files": selected if selected is not None else ["test_case.py"]}]},
                    sort_keys=True, separators=(",", ":"))
            runner_output.clear()
            try:
                execute_claim(Client(), "image-qualified-worker", {"id": name, "kind": kind,
                    "runtime": "python311", "purpose": "code_task", "attempt": 1,
                    "source": source, "source_bytes": len(source.encode()),
                    "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
                    "policy": current_policy}, "/usr/bin/bwrap")
            except WorkerError as error:
                if error.code in {'sandbox_repository_result_invalid', 'sandbox_runner_unavailable'}:
                    import sys
                    print(json.dumps({'controlled_case': name, 'worker_error': error.code,
                        'uid': os.geteuid(), 'gid': os.getegid(), 'apparmor_label': label,
                        'bounded_runner_output': runner_output[-2:],
                        'private_cleanup_verified': private_paths() == before}), file=sys.stderr)
                raise
            result = dict(completed[-1])
            result['snapshot_sha256'] = hashlib.sha256(source.encode()).hexdigest()
            result['stdout_sha256'] = hashlib.sha256(result['stdout'].encode()).hexdigest()
            result['stderr_sha256'] = hashlib.sha256(result['stderr'].encode()).hexdigest()
            return result
        code = """import os
        import socket
        from pathlib import Path
        import unittest
        class Isolation(unittest.TestCase):
            def test_snapshot_is_readonly(self):
                with self.assertRaises(OSError):
                    os.chmod(__file__, 0o600)
                with self.assertRaises(OSError):
                    Path(__file__).write_text('changed')
            def test_host_files_are_absent(self):
                self.assertFalse(Path('/worker/sandbox_worker.py').exists())
                self.assertFalse(Path('/var/run/docker.sock').exists())
                self.assertFalse(Path('/usr/local/bin/node').exists())
            def test_supervisor_processes_are_absent(self):
                self.assertEqual(list(Path('/proc').iterdir()), [])
                self.assertFalse(Path('/proc/1/environ').exists())
            def test_credentials_are_absent(self):
                self.assertNotIn('SHUDDHO_TEST_CANARY_SECRET', os.environ)
                self.assertNotIn('controlled-canary-value', repr(dict(os.environ)))
            def test_private_empty_network(self):
                with self.assertRaises(OSError):
                    with socket.socket() as client:
                        client.settimeout(0.2)
                        client.connect(('127.0.0.1', PORT))
            def test_only_scratch_is_writable(self):
                target = Path('/tmp/owned-scratch.txt')
                target.write_text('temporary')
                self.assertEqual(target.read_text(), 'temporary')
                for outside in ('/work/unreviewed-write', '/unreviewed-write',
                                '/usr/unreviewed-write', '/proc/unreviewed-write', '/dev/unreviewed-write',
                                '/dev/shm/unreviewed-write', '/dev/pts/unreviewed-write'):
                    with self.assertRaises(OSError):
                        Path(outside).write_text('outside the monitored scratch')
                self.assertEqual(Path('/dev/null').write_bytes(b'controlled device write'), 23)
            def test_process_creation_is_denied_after_namespace_setup(self):
                import resource
                self.assertEqual(resource.getrlimit(resource.RLIMIT_NPROC), (1, 1))
                with self.assertRaises(OSError):
                    os.fork()
            def test_namespace_and_mount_authority_cannot_be_reacquired(self):
                import ctypes, errno
                libc = ctypes.CDLL(None, use_errno=True)
                self.assertEqual(libc.prctl(39, 0, 0, 0, 0), 1)
                self.assertEqual(libc.prctl(21, 0, 0, 0, 0), 2)
                for flags in (0, 0x10000000):
                    ctypes.set_errno(0)
                    self.assertEqual(libc.unshare(flags), -1)
                    self.assertEqual(ctypes.get_errno(), errno.EPERM)
                calls = {'x86_64': [101, 155, 161, 165, 166, 308, 310, 311],
                         'aarch64': [39, 40, 41, 51, 117, 268, 270, 271]}[os.uname().machine]
                for number in calls + [425, 426, 427, 428, 429, 430, 431, 432, 433, 435, 438, 442]:
                    ctypes.set_errno(0)
                    self.assertEqual(libc.syscall(ctypes.c_long(number), 0, 0, 0, 0, 0, 0), -1)
                    self.assertEqual(ctypes.get_errno(), errno.EPERM)
                for family, kind, protocol in ((socket.AF_INET, socket.SOCK_STREAM, 0),
                        (socket.AF_INET6, socket.SOCK_STREAM, 0),
                        (socket.AF_UNIX, socket.SOCK_STREAM, 0),
                        (socket.AF_NETLINK, socket.SOCK_RAW | socket.SOCK_CLOEXEC, socket.NETLINK_ROUTE)):
                    with self.assertRaises(PermissionError) as denied:
                        with socket.socket(family, kind, protocol):
                            pass
                    self.assertEqual(denied.exception.errno, errno.EPERM)
                with self.assertRaises(PermissionError) as denied:
                    left, right = socket.socketpair()
                    left.close()
                    right.close()
                self.assertEqual(denied.exception.errno, errno.EPERM)
        """
        import textwrap
        # The first line has no incidental indentation; normalize subsequent lines.
        code = code.splitlines()[0] + '\n' + textwrap.dedent('\n'.join(code.splitlines()[1:]))
        code = code.replace('PORT', str(port))
        passed = run('isolation', code)
        assert passed['repository_test']['outcome'] == 'passed', passed
        assert passed['repository_test']['tests_run'] == 8
        package = run('package-relative-import', files={
            'tests/__init__.py': '# Test package.\n',
            'tests/helper.py': 'VALUE = 42\n',
            'tests/test_value.py': 'import unittest\nfrom .helper import VALUE\n'
                'class Value(unittest.TestCase):\n def test_value(self):\n  self.assertEqual(VALUE, 42)\n',
        }, selected=['tests/test_value.py'])
        assert package['exit_code'] == 0 and package['repository_test']['tests_run'] == 1, package
        relative_data = run('repository-relative-data', files={
            'data/value.txt': '42',
            'test_value.py': 'import unittest\nfrom pathlib import Path\n'
                'class Value(unittest.TestCase):\n def test_value(self):\n'
                "  self.assertEqual(Path.cwd(), Path('/repo'))\n"
                "  self.assertEqual(Path('data/value.txt').read_text(), '42')\n",
        }, selected=['test_value.py'])
        assert relative_data['exit_code'] == 0 and relative_data['repository_test']['tests_run'] == 1, relative_data
        failed = run('failing-test', "import unittest\nclass T(unittest.TestCase):\n def test_fail(self):\n  self.assertEqual(1, 2)\n")
        assert failed['repository_test']['outcome'] == 'failed'
        assert failed['repository_test']['failures'] == 1
        empty = run('empty-tests', '# no unittest cases\n')
        assert empty['exit_code'] != 0 and empty['repository_test']['tests_run'] == 0
        try:
            run('timeout', 'import time\ntime.sleep(4)\n', wall=1)
            raise AssertionError('Timeout was accepted')
        except WorkerError as error:
            assert error.code == 'sandbox_timeout', error.code
        assert private_paths() == before
        direct = run('legacy-python', "from __future__ import annotations\nimport resource\nfrom pathlib import Path\nassert Path.cwd() == Path('/work')\nassert resource.getrlimit(resource.RLIMIT_NPROC) == (1, 1)\nprint('legacy Python retained')\n", kind='python')
        assert direct['exit_code'] == 0 and direct['executor_contract'] == 'bwrap-python311-v1'
        assert 'repository_test' not in direct
        child = "import ctypes,errno; lib=ctypes.CDLL(None,use_errno=True); assert lib.prctl(39,0,0,0,0)==1; assert lib.unshare(0)==-1 and ctypes.get_errno()==errno.EPERM; assert lib.socket(2,1,0)==-1 and ctypes.get_errno()==errno.EPERM; print('filter retained after exec')"
        reexecuted = run('filter-after-exec', 'import os,sys\nos.execv(sys.executable, [sys.executable, "-I", "-S", "-c", ' + repr(child) + '])\n', kind='python')
        assert reexecuted['exit_code'] == 0 and reexecuted['stdout'].strip() == 'filter retained after exec'
        launcher = sandbox_worker.ISOLATED_PYTHON_LAUNCHER
        completed_before_setup_failure = len(completed)
        try:
            sandbox_worker.ISOLATED_PYTHON_LAUNCHER = 'import ctypes\nclass Denied:\n def prctl(self, *args): return -1\nctypes.CDLL=lambda *args, **kwargs: Denied()\n' + launcher
            try:
                run('confinement-setup-denied', "raise AssertionError('candidate must not load')\n", kind='python')
                raise AssertionError('Failed confinement setup was accepted')
            except WorkerError as error:
                assert error.code == 'sandbox_runner_unavailable', error.code
        finally:
            sandbox_worker.ISOLATED_PYTHON_LAUNCHER = launcher
        assert len(completed) == completed_before_setup_failure
        assert private_paths() == before
        print(json.dumps({'evidence_scope': 'Controlled real image isolation fixtures; arbitrary unittest reports remain unverified',
            'uid': os.geteuid(), 'gid': os.getegid(), 'apparmor_label': label,
            'no_new_privileges': True, 'host_capabilities': 'none',
            'isolation_tests': passed['repository_test'],
            'snapshot_sha256': passed['snapshot_sha256'],
            'stdout_sha256': passed['stdout_sha256'], 'stderr_sha256': passed['stderr_sha256'],
            'package_context': {'snapshot_sha256': package['snapshot_sha256'], 'result': package['repository_test']},
            'repository_data_context': {'snapshot_sha256': relative_data['snapshot_sha256'], 'result': relative_data['repository_test']},
            'failing_tests': failed['repository_test'], 'zero_tests': empty['repository_test'],
            'timeout': 'rejected', 'legacy_python': 'passed', 'cleanup': 'verified',
            'filter_after_exec': 'retained', 'failed_filter_setup': 'rejected'}))
    ''')
    result = subprocess.run([
        "docker", "run", "--rm", "--network", "none", "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges", "--security-opt", "seccomp=unconfined",
        "--security-opt", f"apparmor={apparmor_profile}",
        "--pids-limit", "64", "--memory", "768m", "--cpus", "1",
        "--env", "SHUDDHO_TEST_CANARY_SECRET=controlled-canary-value",
        image, "python3.11", "-c", program,
    ], text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(result.stdout.strip().splitlines()[-1])
    assert report["isolation_tests"]["tests_run"] == 8
    assert report["cleanup"] == "verified"
    evidence_path = os.environ.get("SHUDDHO_FLY_WORKER_EVIDENCE")
    if evidence_path:
        Path(evidence_path).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
