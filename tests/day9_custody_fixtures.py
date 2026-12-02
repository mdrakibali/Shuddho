"""Synthetic receipt metadata and key for the Day 9 and Day 10 tests."""

import json

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


# This key authenticates test data only. Never configure it in an operator runner.
KEY = Ed25519PrivateKey.generate()
CUSTODY_KEY_SETTING = "SHUDDHO_DAY9_CUSTODIAN_ED25519_PUBLIC_KEY"


def configure_test_custodian(monkeypatch):
    monkeypatch.setenv(CUSTODY_KEY_SETTING, KEY.public_key().public_bytes_raw().hex())


def sign_test_custody(manifest, manifest_digest, **overrides):
    claims = {
        "custodian_id": "independent-D",
        "developer_id": "developer-A",
        "corpus_author_id": "corpus-author-B",
        "independent_operator_review": "verified",
        "custodian_positive_read_test": "allowed",
        "developer_negative_read_test": "denied",
        "exposure_history_reviewed": True,
        "replacement_of_exposed_cases": True,
        "verified_at": "2026-11-11T23:59:00Z",
        "frozen_inputs_sha256": manifest["corpus_sha256"],
        "frozen_answers_sha256": manifest["answer_key_sha256"],
        "rubric_sha256": manifest["rubric_sha256"],
        "exposure_history_sha256": "d" * 64,
        "access_log_sha256": "e" * 64,
        "receipt_sha256": "f" * 64,
        **overrides,
    }
    signed = {
        "schema": "shuddho.day9.custody.v1",
        "manifest_sha256": manifest_digest,
        "candidate": {
            field: manifest[field] for field in (
                "schema_version", "release_id", "candidate_revision",
                "rollout_manifest_sha256", "run_id", "run_started_at",
                "candidate_product_version", "candidate_model", "prompt_version",
                "tool_version", "time_limit_seconds", "source_set_sha256",
                "candidate_identity",
            )
        },
        "custody": claims,
    }
    message = json.dumps(
        signed, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
    ).encode("utf-8")
    return {**claims, "signature_ed25519_hex": KEY.sign(message).hex()}
