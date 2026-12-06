"""Compile, attest and manage only the reviewed disposable-CI sandbox profiles.

This is not a deployment tool. Kernel mutations require an explicit disposable
GitHub-hosted-runner context and root; compilation/readback have no such mutation.
Profiles are added, never replaced. Cleanup refuses a different live policy hash.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import time
from uuid import uuid4

CONTRACT = "shuddho-sandbox-apparmor-seccomp-v2"
SETUP_PROFILE = "shuddho-sandbox-worker"
PROFILES = (SETUP_PROFILE,)
PROFILE_SOURCES = {SETUP_PROFILE: "sandbox-worker.apparmor"}
SOURCE_FILES = tuple(PROFILE_SOURCES.values())
APPARMOR_ROOT = Path("/sys/kernel/security/apparmor")
APPARMOR_PARAMETERS = Path("/sys/module/apparmor/parameters")
HEX_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
RAW_POLICY_PREFIX = b"\x04\x08\x00version\x00"


class PolicyError(RuntimeError):
    pass


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def source_hashes(directory: Path) -> dict[str, str]:
    try:
        return {name: _sha256((directory / name).read_bytes()) for name in SOURCE_FILES}
    except OSError as error:
        raise PolicyError("sandbox_apparmor_source_unavailable") from error


def _invoke(command: list[str]) -> subprocess.CompletedProcess:
    try:
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            check=False, timeout=30, env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"})
    except (OSError, subprocess.SubprocessError) as error:
        raise PolicyError("sandbox_apparmor_parser_unavailable") from error
    if result.returncode:
        detail = result.stderr[:4096].decode("utf-8", errors="replace").strip()
        raise PolicyError(f"sandbox_apparmor_parser_failed: {detail}")
    return result


def compile_profiles(directory: Path, output: Path, *, parser: str = "apparmor_parser",
        include_dirs: list[Path] | None = None, kernel_features: Path | None = None) -> dict:
    """Compile each profile as a distinct load buffer, without loading the kernel."""
    output.mkdir(parents=True, exist_ok=False)
    snapshot = output / "sources"
    snapshot.mkdir()
    # The parser and the recorded source hashes use the same private snapshot.
    for name in SOURCE_FILES:
        (snapshot / name).write_bytes((directory / name).read_bytes())
        (snapshot / name).chmod(0o444)
    command = [parser, "--config-file", "/dev/null", "-Q", "-K", "-j", "1",
        "--abort-on-error", "-I", str(snapshot.resolve()),
        "--warn=rule-not-enforced", "--warn=rule-downgraded",
        "--Werror=rule-not-enforced", "--Werror=rule-downgraded"]
    # AppArmor 5 defaults to a Zstd container whose bytes differ from the
    # decompressed policy hashed by kernel raw_sha256. Request the original
    # kernel serialization where supported; legacy parsers already emit it.
    help_text = _invoke([parser, "--config-file", "/dev/null", "--help"]).stdout
    if b"--zstd-compress-level" in help_text:
        command.append("--zstd-compress-level=0")
    for include in include_dirs or []:
        command.extend(["-I", str(include.resolve())])
    if kernel_features is not None:
        command.extend(["--kernel-features", str(kernel_features.resolve())])
    manifest = {"version": CONTRACT, "serialization": "raw-kernel-policy",
        "sources": source_hashes(snapshot), "profiles": {},
        "kernel": platform.release(),
        "parser": _invoke([parser, "--config-file", "/dev/null", "--version"]).stdout.decode().splitlines()[0]}
    for name in PROFILES:
        source = snapshot / PROFILE_SOURCES[name]
        names = _invoke(command + ["-N", str(source)]).stdout.decode().splitlines()
        if names != [name]:
            raise PolicyError("sandbox_apparmor_unexpected_profile_names")
        raw = _invoke(command + ["-S", str(source)]).stdout
        if not raw.startswith(RAW_POLICY_PREFIX):
            raise PolicyError("sandbox_apparmor_raw_serialization_required")
        path = output / (name + ".bin")
        path.write_bytes(raw)
        path.chmod(0o444)
        manifest["profiles"][name] = {"binary_sha256": _sha256(raw)}
    return manifest


def _profile_directories(root: Path) -> dict[str, Path]:
    profiles = root / "policy" / "profiles"
    if not profiles.is_dir():
        raise PolicyError("sandbox_apparmor_policy_readback_unavailable")
    found: dict[str, Path] = {}
    try:
        for folder in profiles.iterdir():
            name_file = folder / "name"
            if not name_file.is_file():
                continue
            name = name_file.read_text().strip()
            if name in PROFILES:
                if name in found:
                    raise PolicyError("sandbox_apparmor_duplicate_profile")
                found[name] = folder
    except OSError as error:
        raise PolicyError("sandbox_apparmor_policy_readback_unavailable") from error
    return found


def require_profiles_absent(root: Path) -> None:
    if _profile_directories(root):
        raise PolicyError("sandbox_apparmor_profile_already_loaded")


def _host_enforcement() -> dict:
    # Per-profile mode/labels do not override the kernel's global complain mode.
    # Observe these root-controlled parameters; never alter global host policy.
    try:
        enabled = (APPARMOR_PARAMETERS / "enabled").read_text().strip() == "Y"
        mode = (APPARMOR_PARAMETERS / "mode").read_text().strip()
    except OSError as error:
        raise PolicyError("sandbox_apparmor_global_mode_unavailable") from error
    if not enabled or mode != "enforce":
        raise PolicyError("sandbox_apparmor_global_enforcement_required")
    return {"apparmor_enabled": True, "global_mode": "enforce"}


def _verified_record(folder: Path, expected: dict) -> dict:
    digest = expected.get("binary_sha256")
    if not isinstance(digest, str) or not HEX_SHA256.fullmatch(digest):
        raise PolicyError("sandbox_apparmor_manifest_invalid")
    try:
        mode = (folder / "mode").read_text().strip()
        raw_hash = (folder / "raw_sha256").read_text().strip()
    except OSError as error:
        raise PolicyError("sandbox_apparmor_kernel_hash_unavailable") from error
    if mode != "enforce" or raw_hash != digest:
        detail = {"profile": folder.name, "mode": mode[:32],
            "expected_raw_sha256": digest, "observed_raw_sha256": raw_hash[:128]}
        raise PolicyError("sandbox_apparmor_kernel_policy_mismatch: " + json.dumps(detail, sort_keys=True))
    return {"binary_sha256": digest, "kernel_raw_sha256": raw_hash, "mode": mode}


def verify_kernel_policy(root: Path, manifest: dict) -> dict:
    if manifest.get("version") != CONTRACT or set(manifest.get("profiles", {})) != set(PROFILES):
        raise PolicyError("sandbox_apparmor_manifest_invalid")
    folders = _profile_directories(root)
    if set(folders) != set(PROFILES):
        raise PolicyError("sandbox_apparmor_required_profile_missing")
    records = {name: _verified_record(folders[name], manifest["profiles"][name]) for name in PROFILES}
    return dict(manifest, profiles=records, observed_at=time.time(), **_host_enforcement())


def _write_json(path: Path, value: dict) -> None:
    temporary = path.with_suffix(".tmp")
    with temporary.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, sort_keys=True, indent=2)
        handle.write("\n")
    temporary.chmod(0o444)
    temporary.replace(path)


def _require_disposable_ci() -> None:
    if os.geteuid() != 0 or os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
        raise PolicyError("sandbox_apparmor_disposable_host_authorization_required")


def _state(state: Path) -> dict:
    try:
        info = state.stat()
        if info.st_uid != 0 or info.st_mode & 0o022 or not state.is_dir() or state.is_symlink():
            raise PolicyError("sandbox_apparmor_state_not_root_owned")
        manifest = json.loads((state / "state.json").read_text())
        if manifest.get("version") != CONTRACT or set(manifest.get("profiles", {})) != set(PROFILES):
            raise PolicyError("sandbox_apparmor_manifest_invalid")
        if manifest.get("sources") != source_hashes(state / "sources"):
            raise PolicyError("sandbox_apparmor_source_changed")
        for name, record in manifest["profiles"].items():
            if _sha256((state / (name + ".bin")).read_bytes()) != record["binary_sha256"]:
                raise PolicyError("sandbox_apparmor_binary_changed")
        for field in ("loaded", "attempted"):
            values = manifest.get(field)
            if not isinstance(values, list) or len(values) != len(set(values)) or not set(values).issubset(PROFILES):
                raise PolicyError("sandbox_apparmor_manifest_invalid")
        if not set(manifest["loaded"]).issubset(manifest["attempted"]):
            raise PolicyError("sandbox_apparmor_manifest_invalid")
        if not re.fullmatch(r"[0-9a-f]{32}", manifest.get("owner_nonce", "")):
            raise PolicyError("sandbox_apparmor_manifest_invalid")
        return manifest
    except (OSError, KeyError, TypeError, ValueError) as error:
        raise PolicyError("sandbox_apparmor_state_invalid") from error


def load_profiles(directory: Path, state: Path, *, parser: str) -> dict:
    _require_disposable_ci()
    _host_enforcement()
    require_profiles_absent(APPARMOR_ROOT)
    # Refuse a pre-existing path, including a symlink. Root owns every compiled
    # byte and receipt used after this point; no pre-existing policy is replaced.
    if state.exists() or state.is_symlink():
        raise PolicyError("sandbox_apparmor_state_already_exists")
    manifest = compile_profiles(directory, state, parser=parser)
    state.chmod(0o755)
    manifest.update(loaded=[], attempted=[], owner_nonce=uuid4().hex)
    _write_json(state / "state.json", manifest)
    for name in reversed(PROFILES):
        if name in _profile_directories(APPARMOR_ROOT):
            raise PolicyError("sandbox_apparmor_profile_already_loaded")
        # A successful kernel add may lose its userspace acknowledgement. Record
        # intent first; cleanup reconciles only these exact names and byte hashes.
        manifest["attempted"].append(name)
        _write_json(state / "state.json", manifest)
        _invoke([parser, "--config-file", "/dev/null", "-K", "-a", "-B", str(state / (name + ".bin"))])
        manifest["loaded"].append(name)
        _write_json(state / "state.json", manifest)
        _verified_record(_profile_directories(APPARMOR_ROOT)[name], manifest["profiles"][name])
    receipt = verify_kernel_policy(APPARMOR_ROOT, manifest)
    _write_json(state / "receipt.json", receipt)
    return receipt


def readback_profiles(state: Path) -> dict:
    receipt = verify_kernel_policy(APPARMOR_ROOT, _state(state))
    _write_json(state / "receipt.json", receipt)
    return receipt


def _docker(arguments: list[str], *, timeout: int = 30) -> subprocess.CompletedProcess:
    try:
        result = subprocess.run(["docker", *arguments], capture_output=True, timeout=timeout,
            env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"}, check=False)
    except (OSError, subprocess.SubprocessError) as error:
        raise PolicyError("sandbox_apparmor_docker_response_uncertain") from error
    if result.returncode:
        detail = result.stderr[-4096:].decode("utf-8", errors="replace").strip()
        raise PolicyError(f"sandbox_apparmor_docker_failed: {detail}")
    return result


def _container_ids() -> list[str]:
    values = _docker(["ps", "--all", "--quiet", "--no-trunc"]).stdout.decode().splitlines()
    if any(not HEX_SHA256.fullmatch(value) for value in values):
        raise PolicyError("sandbox_apparmor_container_readback_invalid")
    return values


def _inspect_container(container_id: str) -> dict:
    # Read only identity/configuration fields, never environment values or logs
    # belonging to other services on the disposable runner.
    template = "\n".join("{{json ." + field + "}}" for field in
        ("Id", "Name", "AppArmorProfile", "Config.Labels", "Image", "State.Running"))
    try:
        values = [json.loads(line) for line in _docker(["inspect", "--type=container", "--format", template, container_id]).stdout.decode().splitlines()]
        if len(values) != 6 or values[0] != container_id:
            raise ValueError
        return dict(zip(("id", "name", "profile", "labels", "image", "running"), values))
    except (ValueError, UnicodeError) as error:
        raise PolicyError("sandbox_apparmor_container_readback_invalid") from error


def _ensure_no_policy_containers() -> None:
    for container_id in _container_ids():
        if _inspect_container(container_id)["profile"] in PROFILES:
            # Even an exited container is retained until its removal is proved.
            raise PolicyError("sandbox_apparmor_container_still_exists")


def cleanup_container(state: Path, manifest: dict) -> None:
    binding = manifest.get("container")
    if binding is None:
        return
    expected_name = "shuddho-sandbox-ci-" + manifest["owner_nonce"]
    if (not isinstance(binding, dict) or binding.get("name") != expected_name
            or not re.fullmatch(r"sha256:[0-9a-f]{64}", binding.get("image", ""))
            or binding.get("id") is not None and not HEX_SHA256.fullmatch(binding["id"])):
        raise PolicyError("sandbox_apparmor_container_binding_invalid")
    owned = []
    for container_id in _container_ids():
        current = _inspect_container(container_id)
        if current["name"] == "/" + expected_name or container_id == binding.get("id"):
            if (current["name"] != "/" + expected_name or current["profile"] != SETUP_PROFILE
                    or not isinstance(current["labels"], dict)
                    or current["labels"].get("org.shuddho.apparmor.owner") != manifest["owner_nonce"]
                    or current["image"] != binding["image"]
                    or binding.get("id") not in (None, container_id)):
                raise PolicyError("sandbox_apparmor_container_binding_changed")
            owned.append(container_id)
    if len(owned) > 1:
        raise PolicyError("sandbox_apparmor_container_binding_changed")
    if owned:
        # Reconcile a created container even if docker create's reply was lost.
        binding.update(id=owned[0], phase="removing")
        _write_json(state / "state.json", manifest)
        _docker(["rm", "--force", owned[0]])
        if owned[0] in _container_ids():
            raise PolicyError("sandbox_apparmor_container_cleanup_failed")
    binding["phase"] = "removed"
    _write_json(state / "state.json", manifest)


def run_container(state: Path, image: str) -> dict:
    """Run only the fixed image qualifier and prove daemon-side destruction."""
    _require_disposable_ci()
    manifest = _state(state)
    if manifest.get("container") is not None:
        raise PolicyError("sandbox_apparmor_container_already_attempted")
    if not image or image.startswith("-") or re.search(r"\s", image):
        raise PolicyError("sandbox_apparmor_image_invalid")
    image_id = _docker(["image", "inspect", "--format", "{{.Id}}", image]).stdout.decode().strip()
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image_id):
        raise PolicyError("sandbox_apparmor_image_invalid")
    readback_profiles(state)
    name = "shuddho-sandbox-ci-" + manifest["owner_nonce"]
    manifest["container"] = {"name": name, "image": image_id, "id": None, "phase": "creating"}
    _write_json(state / "state.json", manifest)
    try:
        created = _docker(["create", "--name", name,
            "--label", "org.shuddho.apparmor.owner=" + manifest["owner_nonce"],
            "--network", "none", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--security-opt", "seccomp=unconfined", "--security-opt", "apparmor=" + SETUP_PROFILE,
            "--mount", f"type=bind,src={(state / 'receipt.json').resolve()},dst=/run/shuddho-sandbox/apparmor.json,readonly",
            "--pids-limit", "64", "--memory", "768m", "--cpus", "1",
            "--env", "SHUDDHO_TEST_CANARY_SECRET=controlled-canary-value", image_id, "qualify"])
        container_id = created.stdout.decode().strip()
        if not HEX_SHA256.fullmatch(container_id):
            raise PolicyError("sandbox_apparmor_container_readback_invalid")
        manifest["container"].update(id=container_id, phase="created")
        _write_json(state / "state.json", manifest)
        result = _docker(["start", "--attach", container_id], timeout=90)
        try:
            # Preserve both original, fixed qualifier reports. Candidate output
            # is captured by the worker; it cannot add a host evidence envelope.
            reports = [json.loads(line) for line in result.stdout.decode().splitlines() if line.strip()]
            if (len(reports) != 2 or not isinstance(reports[0], dict)
                    or set(reports[0]) != {"stdio_evidence"}
                    or not isinstance(reports[0]["stdio_evidence"], dict)
                    or not isinstance(reports[1], dict)
                    or "stdio_evidence" in reports[1] or "host_enforcement" in reports[1]):
                raise ValueError
            report = dict(reports[1], stdio_evidence=reports[0]["stdio_evidence"])
        except (IndexError, ValueError, UnicodeError) as error:
            raise PolicyError("sandbox_apparmor_image_report_invalid") from error
    finally:
        cleanup_container(state, manifest)
    _ensure_no_policy_containers()
    after = readback_profiles(state)
    report["host_enforcement"] = {"image_id": image_id, "container_id": container_id,
        "container_removed": True, "policy": after}
    _write_json(state / "run.json", report)
    return report


def unload_profiles(state: Path, *, parser: str) -> dict:
    _require_disposable_ci()
    manifest = _state(state)
    cleanup_container(state, manifest)
    # Removing AppArmor profiles can deconfine live tasks. Never unload around a
    # live or indeterminately retained container, including an untracked one.
    _ensure_no_policy_containers()
    removed = []
    for name in PROFILES:
        if name not in manifest["attempted"]:
            continue
        folders = _profile_directories(APPARMOR_ROOT)
        if name not in folders:
            if name in manifest["loaded"]:
                raise PolicyError("sandbox_apparmor_loaded_policy_disappeared")
            manifest["attempted"].remove(name)
            _write_json(state / "state.json", manifest)
            continue
        _verified_record(folders[name], manifest["profiles"][name])
        # Parse the immutable single-profile snapshot for removal. Neither a
        # wildcard nor the system docker-default policy is ever submitted.
        _invoke([parser, "--config-file", "/dev/null", "-K", "-R", "-I", str(state / "sources"),
            str(state / "sources" / PROFILE_SOURCES[name])])
        if name in _profile_directories(APPARMOR_ROOT):
            raise PolicyError("sandbox_apparmor_cleanup_failed")
        if name in manifest["loaded"]:
            manifest["loaded"].remove(name)
        manifest["attempted"].remove(name)
        _write_json(state / "state.json", manifest)
        removed.append(name)
    require_profiles_absent(APPARMOR_ROOT)
    result = {"version": CONTRACT, "removed": removed, "kernel": platform.release()}
    _write_json(state / "cleanup.json", result)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("compile", "load", "readback", "run", "unload"))
    parser.add_argument("--policy-dir", type=Path, default=Path(__file__).resolve().parents[1] / "infra")
    parser.add_argument("--state-dir", type=Path, required=True)
    parser.add_argument("--parser", default=shutil.which("apparmor_parser") or "/usr/sbin/apparmor_parser")
    parser.add_argument("--image")
    args = parser.parse_args(argv)
    try:
        if args.action == "compile":
            result = compile_profiles(args.policy_dir, args.state_dir, parser=args.parser)
        elif args.action == "load":
            result = load_profiles(args.policy_dir, args.state_dir, parser=args.parser)
        elif args.action == "readback":
            result = readback_profiles(args.state_dir)
        elif args.action == "run":
            result = run_container(args.state_dir, args.image)
        else:
            result = unload_profiles(args.state_dir, parser=args.parser)
        print(json.dumps(result, sort_keys=True))
    except (PolicyError, OSError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
