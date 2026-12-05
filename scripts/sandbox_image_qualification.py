"""Fixed synthetic worker-image fixtures; never executes caller-supplied commands."""
import base64
import hashlib
import json
import os
from pathlib import Path
import socket
import tempfile
import sandbox_worker
from sandbox_worker import execute_claim, WorkerError
from sandbox_apparmor import PROFILES, SETUP_PROFILE

# Keep the worker identity distinct from root and co-located services.
# Trusted setup inherits host limits; the launcher constrains payloads.
assert os.geteuid() not in {0, 999, 10001}, "Worker UID shares another service's process quota"
assert os.getegid() not in {0, 999, 10001}, "Worker GID is not reserved for sandbox execution"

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
outer_namespaces = {name: os.readlink('/proc/self/ns/' + name)
    for name in ('user', 'mnt', 'pid', 'net', 'ipc', 'uts')}
outer_label = Path('/proc/self/attr/current').read_text().strip()
assert outer_label == SETUP_PROFILE + ' (enforce)'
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
def run(name, content, *, wall=8, kind="repository_test"):
    limits = dict(policy["resource_limits"], wall_seconds=wall, cpu_seconds=min(wall, 5))
    current_policy = dict(policy, resource_limits=limits)
    if kind == "python":
        current_policy["executor"] = dict(policy["executor"], contract="bwrap-python311-v1")
        source = content
    else:
        raw = content.encode()
        source = json.dumps({"version": 2, "wall_seconds": wall,
            "files": [{"path": "test_case.py", "content_b64": base64.b64encode(raw).decode(),
                "sha256": hashlib.sha256(raw).hexdigest(), "byte_size": len(raw)}],
            "runners": [{"kind": "python_unittest", "files": ["test_case.py"]}]},
            sort_keys=True, separators=(",", ":"))
    runner_output.clear()
    try:
        execute_claim(Client(), "image-qualified-worker", {"id": name, "kind": kind,
            "runtime": "python311", "purpose": "code_task", "attempt": 1,
            "source": source, "source_bytes": len(source.encode()),
            "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
            "policy": current_policy}, "/usr/bin/bwrap")
    except WorkerError as error:
        if error.code == 'sandbox_repository_result_invalid':
            import sys
            label_path = Path('/proc/self/attr/current')
            try:
                label = label_path.read_text()[:256].strip()
            except OSError:
                label = 'unavailable'
            # Preserve the real worker stderr. The historical broad /usr + true
            # probes are deliberately outside this profile's executable/mount
            # allowlist and cannot qualify its narrower worker path.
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
    def test_credentials_are_absent(self):
        self.assertNotIn('SHUDDHO_TEST_CANARY_SECRET', os.environ)
        self.assertNotIn('controlled-canary-value', repr(dict(os.environ)))
    def test_private_empty_network(self):
        with self.assertRaises(OSError):
            with socket.socket() as client:
                client.settimeout(0.2)
                client.connect(('127.0.0.1', PORT))
    def test_all_namespaces_are_private(self):
        for name, outer in OUTER_NAMESPACES.items():
            self.assertNotEqual(os.readlink('/proc/self/ns/' + name), outer)
    def test_payload_profile_is_stacked_and_enforced(self):
        label = Path('/proc/self/attr/current').read_text().strip()
        self.assertTrue(label.endswith(' (enforce)'), label)
        self.assertEqual(set(label.removesuffix(' (enforce)').split('//&')), set(EXPECTED_PROFILES))
        fields = dict(line.split(':', 1) for line in Path('/proc/self/status').read_text().splitlines() if ':' in line)
        self.assertEqual(fields['NoNewPrivs'].strip(), '1')
        self.assertEqual(int(fields['CapEff'], 16), 0)
        print('CONTROLLED_PAYLOAD_LABEL=' + label)
    def test_payload_cannot_drop_the_profile(self):
        with self.assertRaises(OSError):
            Path('/proc/self/attr/current').write_text('changeprofile shuddho-sandbox-setup-v1')
        with self.assertRaises(OSError):
            Path('/proc/self/attr/exec').write_text('exec shuddho-sandbox-setup-v1')
    def test_payload_cannot_mount(self):
        import ctypes
        import errno
        libc = ctypes.CDLL(None, use_errno=True)
        result = libc.mount(None, b'/tmp', None, 4096 | 32, None)
        self.assertEqual(result, -1)
        self.assertIn(ctypes.get_errno(), (errno.EPERM, errno.EACCES))
    def test_only_scratch_is_writable(self):
        target = Path('/tmp/owned-scratch.txt')
        target.write_text('temporary')
        self.assertEqual(target.read_text(), 'temporary')
        for outside in ('/unreviewed-write', '/work/unreviewed-write', '/usr/unreviewed-write',
                        '/dev/unreviewed-write', '/dev/shm/unreviewed-write'):
            with self.assertRaises(OSError):
                Path(outside).write_text('outside the monitored scratch')
        self.assertEqual(Path('/dev/null').write_bytes(b'controlled device write'), 23)
        mounts = [line.split(' - ', 1)[0].split() for line in Path('/proc/self/mountinfo').read_text().splitlines()]
        options = {parts[4]: set(parts[5].split(',')) for parts in mounts}
        for target in ('/', '/dev', '/repo', '/work/main.py', '/work/launcher.py'):
            self.assertIn('ro', options[target])
        self.assertIn('rw', options['/tmp'])
    def test_process_creation_is_denied_after_namespace_setup(self):
        import resource
        self.assertEqual(resource.getrlimit(resource.RLIMIT_NPROC), (1, 1))
        with self.assertRaises(OSError):
            os.fork()
"""
import textwrap
# The first line has no incidental indentation; normalize subsequent lines.
code = code.splitlines()[0] + '\n' + textwrap.dedent('\n'.join(code.splitlines()[1:]))
code = code.replace('PORT', str(port)).replace('OUTER_NAMESPACES', repr(outer_namespaces)).replace('EXPECTED_PROFILES', repr(PROFILES))
passed = run('isolation', code)
assert passed['repository_test']['outcome'] == 'passed', passed
assert passed['repository_test']['tests_run'] == 10
payload_labels = [line.removeprefix('CONTROLLED_PAYLOAD_LABEL=') for line in passed['stdout'].splitlines()
    if line.startswith('CONTROLLED_PAYLOAD_LABEL=')]
assert len(payload_labels) == 1
assert set(payload_labels[0].removesuffix(' (enforce)').split('//&')) == set(PROFILES)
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
direct = run('legacy-python', "from __future__ import annotations\nimport resource\nassert resource.getrlimit(resource.RLIMIT_NPROC) == (1, 1)\nprint('legacy Python retained')\n", kind='python')
assert direct['exit_code'] == 0 and direct['executor_contract'] == 'bwrap-python311-v1'
assert 'repository_test' not in direct
reexec_code = ("from pathlib import Path\nimport resource\n"
    "assert resource.getrlimit(resource.RLIMIT_NPROC) == (1, 1)\n"
    "label=Path('/proc/self/attr/current').read_text().strip()\n"
    "assert label.endswith(' (enforce)')\n"
    f"assert set(label.removesuffix(' (enforce)').split('//&')) == set({PROFILES!r})\n"
    "print('stack retained across re-exec')\n")
reexec = run('legacy-python-reexec', f"import os, sys\nos.execv(sys.executable, [sys.executable, '-I', '-S', '-B', '-c', {reexec_code!r}])\n", kind='python')
assert reexec['exit_code'] == 0 and 'stack retained across re-exec' in reexec['stdout']
print(json.dumps({'evidence_scope': 'Controlled real image isolation fixtures; arbitrary unittest reports remain unverified',
    'worker_identity': {'uid': os.geteuid(), 'gid': os.getegid()},
    'apparmor': {'outer_label': outer_label, 'payload_label': payload_labels[0], 'reexec': 'stack retained'},
    'outer_namespaces': outer_namespaces,
    'isolation_tests': passed['repository_test'],
    'snapshot_sha256': passed['snapshot_sha256'],
    'stdout_sha256': passed['stdout_sha256'], 'stderr_sha256': passed['stderr_sha256'],
    'failing_tests': failed['repository_test'], 'zero_tests': empty['repository_test'],
    'timeout': 'rejected', 'legacy_python': 'passed', 'cleanup': 'verified'}))
