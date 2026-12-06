"""Fixed image entry: reject absent, stale or mismatched confinement evidence."""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import sys
import time

# -I entry excludes arbitrary Python paths; the image-owned module is selected
# explicitly. This directory and every dispatched program must be root-owned.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import sandbox_apparmor as policy
else:
    from . import sandbox_apparmor as policy

RECEIPT = Path("/run/shuddho-sandbox/apparmor.json")
IMAGE_ROOT = Path("/worker")


def validate_enforcement(*, label: str, status: str, mountinfo: str, receipt: dict,
        expected_sources: dict, now: float) -> None:
    if label.strip() != policy.SETUP_PROFILE + " (enforce)":
        raise policy.PolicyError("sandbox_apparmor_setup_label_required")
    fields = dict(line.split(":", 1) for line in status.splitlines() if ":" in line)
    try:
        if (fields.get("NoNewPrivs", "").strip() != "1"
                or any(int(fields.get(name, "invalid"), 16) != 0 for name in ("CapEff", "CapPrm", "CapBnd"))):
            raise ValueError
    except ValueError:
        raise policy.PolicyError("sandbox_apparmor_privilege_controls_required") from None
    mounts = [line.split(" - ", 1)[0].split() for line in mountinfo.splitlines()]
    if not any(len(parts) >= 6 and parts[4] == str(RECEIPT) and "ro" in parts[5].split(",") for parts in mounts):
        raise policy.PolicyError("sandbox_apparmor_readonly_receipt_required")
    if not isinstance(receipt, dict) or receipt.get("version") != policy.CONTRACT or receipt.get("sources") != expected_sources:
        raise policy.PolicyError("sandbox_apparmor_source_receipt_mismatch")
    if receipt.get("apparmor_enabled") is not True or receipt.get("global_mode") != "enforce":
        raise policy.PolicyError("sandbox_apparmor_global_enforcement_required")
    profiles = receipt.get("profiles")
    if not isinstance(profiles, dict) or set(profiles) != set(policy.PROFILES):
        raise policy.PolicyError("sandbox_apparmor_profile_receipt_mismatch")
    for record in profiles.values():
        if not isinstance(record, dict):
            raise policy.PolicyError("sandbox_apparmor_profile_receipt_mismatch")
        digest = record.get("binary_sha256")
        if (not isinstance(digest, str) or not policy.HEX_SHA256.fullmatch(digest)
                or record.get("kernel_raw_sha256") != digest or record.get("mode") != "enforce"):
            raise policy.PolicyError("sandbox_apparmor_profile_receipt_mismatch")
    observed = receipt.get("observed_at")
    if not isinstance(observed, (int, float)) or not -5 <= now - observed <= 300:
        raise policy.PolicyError("sandbox_apparmor_fresh_readback_required")


def _root_owned_regular(path: Path) -> None:
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
        raise policy.PolicyError("sandbox_apparmor_root_owned_image_required")


def check_image_environment() -> None:
    if (os.geteuid(), os.getegid()) != (65532, 65532):
        raise policy.PolicyError("sandbox_apparmor_worker_identity_required")
    for filename in ("sandbox_entrypoint.py", "sandbox_apparmor.py", "sandbox_worker.py", "fly_stdio_profile.py", "sandbox_image_qualification.py"):
        _root_owned_regular(IMAGE_ROOT / filename)
    for filename in policy.SOURCE_FILES:
        _root_owned_regular(IMAGE_ROOT / "apparmor" / filename)
    _root_owned_regular(RECEIPT)
    validate_enforcement(label=Path("/proc/self/attr/current").read_text(),
        status=Path("/proc/self/status").read_text(), mountinfo=Path("/proc/self/mountinfo").read_text(),
        receipt=json.loads(RECEIPT.read_text()), expected_sources=policy.source_hashes(IMAGE_ROOT / "apparmor"), now=time.time())


def trusted_command(arguments: list[str]) -> list[str]:
    if not arguments:
        script = "sandbox_worker.py"
    elif arguments == ["qualify"]:
        script = "sandbox_image_qualification.py"
    else:
        raise policy.PolicyError("sandbox_apparmor_untrusted_command_rejected")
    return ["/usr/bin/python3.11", "-S", "-B", str(IMAGE_ROOT / script)]


def main(argv: list[str] | None = None) -> int:
    try:
        command = trusted_command(list(sys.argv[1:] if argv is None else argv))
        check_image_environment()
        environment = {name: value for name, value in os.environ.items()
            if not name.startswith(("PYTHON", "LD_"))}
        os.execve(command[0], command, environment)
    except (policy.PolicyError, OSError, ValueError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        return 78
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
