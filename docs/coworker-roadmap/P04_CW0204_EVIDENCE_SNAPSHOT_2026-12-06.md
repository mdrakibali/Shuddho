# Package 04 — CW-02–04 stable evidence snapshots

## Task contract

- **Objective:** Ensure a release witness binds the exact JSON bytes whose receipt identities were validated. Reject unstable or ambiguous evidence before qualification.
- **Base:** `6eed8b6206e48e69e6acb2df120baa18dea9e9c2`.
- **Branch:** `fix/package04-cw0204-evidence-snapshot`.
- **Dependencies:** Existing 16-case fault manifest, signed CW-02–04 gate, and shared bounded JSON reader. This source task requires no hosted provider or operator credentials.
- **Existing interfaces reused:** `scripts.staging_release_evidence._read_rollout_manifest`, `verify_evidence_files`, and the existing Ed25519 witness schema.
- **Files:** `scripts/cw0204_qualification_gate.py`, its existing regression module, this contract, and the progress log.
- **Interface/compatibility:** The internal `read_json_file` tuple now contains the object and its original-byte SHA-256 instead of raw bytes. All repository consumers were inspected and updated. CLI arguments, witness fields, canonical tree order, exact sixteen-file inventory, object-root requirement, and the two-MiB limit remain compatible.
- **Out of scope:** Real staging observation, provider mutation, key distribution, production activation, changes to approval scope, and directory-wide locking.

## Reproduction and repair

The previous JSON loader checked a path and then reopened it with `read_bytes`.
It could accept a file changed between those operations or during the read.
Its separate parser also accepted overflowing JSON floats and unpaired surrogate
text that the shared evidence reader already rejects.

The signed gate separately reopened the sixteen fault files after their contents
had been validated against the manifest. This allowed the later witness tree to
describe a different byte set from the validated receipt identities.

The repair uses the existing bounded no-follow descriptor reader, which parses
and hashes one stable file snapshot. Manifest, checkpoint and workflow digests
are propagated directly. The fault witness tree is computed from the manifest
digests only after the existing validators have verified the full scenario set,
filenames, receipt identities and matching raw-byte hashes. No second fault-file
read occurs during witness verification. The standalone tree helper uses the
same secure reader.

## Verification

Actual tests-first RED: **11 failed, 37 passed, zero skips**, exit 1. The failures
covered four entry-role path changes, four unstable reads, overflowing numeric
input, invalid scalar text, and a signed tree inconsistent with the validated
fault-file snapshot. Passing controls cover valid signatures and boundary cases.

After the change, the following exact working-tree command passed **110 tests,
zero failures or skips**:

```bash
uv run --locked --extra coworker pytest -q -rs --tb=short \
  tests/test_cw0204_qualification_gate.py \
  tests/test_transaction_chaos_matrix.py \
  tests/test_staging_release_evidence.py \
  --junitxml=/tmp/package04-evidence-green.xml
uv run --locked --extra coworker python -m scripts.mandatory_test_gate \
  /tmp/package04-evidence-green.xml \
  --required-module tests.test_cw0204_qualification_gate
uv run --locked --extra coworker python -m scripts.cw0204_qualification_gate --help
git diff --check
```

The mandatory gate confirmed zero skips/failures/errors. CLI help and whitespace
checks passed. The existing duplicate-key test now recognizes the shared reader's
diagnostic while retaining the same required rejection. A valid signed bundle
with noncanonical whitespace still passes, proving original-byte hashing.

Independent automated code review inspected all reader callers, digest
propagation, tree ordering, exception handling and compatibility; no blocking
finding was reported. This is not independent maintainer approval.

## Completion evidence

| Level | Status | Evidence |
| --- | --- | --- |
| Implemented | Local source fix | Secure reader reuse and verified-digest propagation |
| Locally verified | PASS | 110 tests; mandatory zero-skip gate; CLI help; diff check |
| Repository-verified | Pending exact published-head CI | Consult the PR's current head and Actions run |
| Staging-verified | BLOCKED_OPERATOR | No operated bundle or provider witness collected |
| Production-qualified | NO-GO | Existing qualification gates remain required |
| Activated | No | No runtime or capability settings changed |

These checks establish per-file snapshot consistency. They do not lock an entire
directory or guarantee that later consumers see unchanged paths. Protected
custody and subsequent verification remain required. The reviewer PEM read is
unchanged; its independently pinned DER fingerprint remains the key authority.

Fresh read-only staging inventory on 6 December 2026 showed PostgreSQL 17.11,
schema `0070`, no accounts, workers, automations, occurrences or artifacts, and
one private empty bucket. It supplies no natural schedule or live provider proof.
The next step is exact published-head CI and independent maintainer review, then
the separately approved frozen-staging exercise.

## Current-main synchronization — 6 December 2026

Current-main synchronization on 6 December: merge main `ae31abda84f08293773bb78d9dea4cfad8122def` (PRs #1027 and #1029) into the same bounded branch without rewriting its history. Preserve the new schema/restore verifiers and all incoming progress records. The published original head `107bb86293a3419c5581668a0c2590cc4acc7944` passed all five implementation jobs in CI run 47554729637, including 48 zero-skip witness-gate regressions; its merge gate lacked independent current-head approval. The evidence script and test blobs remain unchanged by this synchronization. Refreshed-head checks and independent review remain required.

The original 110-test focused/adjacent result is preserved above. The same suite passed again on this merged tree: 110 passed with zero skips/failures/errors, and the required-module JUnit gate passed. New-head CI must qualify the resulting composition. No source behavior or witness schema is changed by the merge.
