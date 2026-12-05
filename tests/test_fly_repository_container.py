"""Opt-in real worker-image qualification, mandatory in its explicit CI lane."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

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
    state = os.environ.get("SHUDDHO_FLY_APPARMOR_STATE")
    assert state and Path(state, "receipt.json").is_file(), "Fresh enforced AppArmor hash receipt is required"
    result = subprocess.run([
        "sudo", "--preserve-env=GITHUB_ACTIONS,RUNNER_ENVIRONMENT", sys.executable, "-I", "-S",
        str(Path(__file__).resolve().parents[1] / "scripts" / "sandbox_apparmor.py"),
        "run", "--state-dir", str(Path(state).resolve()), "--image", image,
    ], text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(result.stdout)
    stdio_report = report.pop("stdio_evidence")
    assert report["host_enforcement"]["container_removed"] is True
    observed = report["host_enforcement"]["policy"]
    assert observed["global_mode"] == "enforce" and observed["apparmor_enabled"] is True
    assert set(observed["profiles"]) == {"shuddho-sandbox-worker"}
    policy_record = observed["profiles"]["shuddho-sandbox-worker"]
    assert policy_record["mode"] == "enforce"
    assert policy_record["binary_sha256"] == policy_record["kernel_raw_sha256"]
    assert report["isolation_tests"]["tests_run"] == 8
    for context in ("package_context", "repository_data_context"):
        assert report[context]["result"]["tests_run"] == 1
        assert report[context]["result"]["outcome"] == "passed"
    assert stdio_report["original_cases"]["case_plan"]["entrypoint"] == "src/main.py"
    assert report["cleanup"] == "verified"
    assert stdio_report['profile'] == 'python_stdio_v1'
    assert stdio_report['original_cases']['completion']['repository_test']['tests_run'] == 2
    assert stdio_report['original_cases']['completion']['repository_test']['outcome'] == 'passed'
    assert stdio_report['cleanup'] == 'verified'
    evidence_path = os.environ.get("SHUDDHO_FLY_WORKER_EVIDENCE")
    if evidence_path:
        Path(evidence_path).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    stdio_evidence_path = os.environ.get("SHUDDHO_FLY_STDIO_EVIDENCE")
    if stdio_evidence_path:
        Path(stdio_evidence_path).write_text(json.dumps(stdio_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
