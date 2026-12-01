# Day 9 Blinded Output Provenance Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bind the exact candidate and competitor response bytes and reviewer packet to each blinded comparative judgment/adjudication, then reconcile the candidate hash against Day 10's original first-run ledger.

**Architecture:** Generate per-response SHA-256 hashes in the anonymized reviewer packet and a separate D-only receipt containing the mapping and exact packet/output-file digests. Require every review/adjudication to echo the packet and response hashes, verify them against the receipt, and preserve the mapping in the private report. Day 10 cross-checks candidate hashes against the immutable first-run case-run receipts.

**Tech Stack:** Python 3.12, existing JSON canonicalization and SHA-256 helpers, pytest, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-01-day9-blind-output-provenance-design.md`

## Global Constraints

- Keep the reviewer packet free of product identity, candidate mapping, source revision, release ID, manifest digest, run IDs, and blinding key.
- Store packet receipt, original packet, outputs, reviewer evidence and private notes outside the repository under D custody.
- Preserve the current four-dimension rubric, source-support veto, two reviewers, AB/BA swap and separate third-reviewer adjudication.
- SHA-256 is a byte-binding mechanism, not a signature or proof of human identity; D must independently authenticate the original records.
- Historical first-run reports are archival and must not be backfilled.
- No changes to acceptance thresholds, live provider operations, protected holdout access, infrastructure, telemetry or pilot activation.

## Review Focus

1. Candidate or competitor output changes after packet preparation must fail against the independently preserved JSONL and packet digests.
2. AB/BA position reversal or duplicate response hashes in one position must fail unless the actual response objects are byte-identical.
3. Missing, malformed, stale or swapped response hashes in any reviewer/adjudicator row must fail.
4. A reviewer packet with an altered row, reordered content or replaced response must fail its exact file digest.
5. Day 10 must reject candidate-output substitution even when aggregate wins/ties/losses and Wilson intervals remain unchanged.

---

### Task 1: Generate a D-only packet receipt bound to real outputs

**Files:**
- Modify: `scripts/ruke_pilot_eval.py`
- Test: `tests/test_ruke_pilot_eval.py`

**Interfaces:**
- Consumes: `candidate_ledger(cases, outputs, manifest_sha256, manifest)`, `canonical_sha256`, `immutable_write`, and `position_map`.
- Produces: `prepare_blind(..., competitor_identity, manifest_sha256, candidate_outputs_sha256, competitor_outputs_sha256) -> (packet_rows, receipt_payload)`; packet rows expose only A/B responses and response digests; receipt payload contains the D-only candidate/competitor mapping and both AB/BA digest pairs.

- [ ] **Step 1: Write failing tests** for canonical response hashes in both packet positions, exact 40-case D-only mapping, manifest/output-file digest binding, and rejection of candidate/competitor output substitution or missing outputs.
- [ ] **Step 2: Run the focused tests** and confirm failure is caused by missing packet/receipt support.
- [ ] **Step 3: Implement** strict candidate-ledger and competitor-output digest generation; preserve the AB/BA anonymization; produce packet rows and the separate D-only receipt payload.
- [ ] **Step 4: Run focused tests** and confirm valid packet creation passes and substitution/malformed fixtures fail.
- [ ] **Step 5: Commit** `feat(day9): bind blind packets to candidate and competitor outputs`.

### Task 2: Bind every judgment and adjudication to the exact packet

**Files:**
- Modify: `scripts/ruke_pilot_eval.py`
- Test: `tests/test_ruke_pilot_eval.py`

**Interfaces:**
- Consumes: Task 1's D-only receipt payload and packet digest; original comparative review rows.
- Produces: `compare(..., packet_receipt, packet_sha256, packet_receipt_sha256, candidate_output_hashes, competitor_output_hashes)` that rejects missing/mismatched packet and response hashes; private `comparison.case_results` retains each case's candidate/competitor output hashes, AB/BA side-hash mapping, packet digest and every vote's echoed hashes.

- [ ] **Step 1: Write failing tests** for correct vote echoes, altered packet digest, swapped A/B response hash, missing hash, adjudication mismatch, and a tampered receipt.
- [ ] **Step 2: Run the focused tests** and confirm they fail on the missing binding.
- [ ] **Step 3: Implement** receipt validation, vote/adjudication echo validation and private comparison provenance fields; make `comparison_evidence_recorded` reject historical or incomplete comparator receipts.
- [ ] **Step 4: Run focused tests** and confirm the new bindings pass only for the exact prepared packet.
- [ ] **Step 5: Commit** `fix(day9): require packet and response hashes on every comparison vote`.

### Task 3: Reconcile output provenance at Day 10 and document operator workflow

**Files:**
- Modify: `scripts/ruke_pilot_eval.py` (CLI packet/receipt inputs and exclusive outputs)
- Modify: `scripts/day10_release_decision.py`
- Modify: `tests/test_ruke_pilot_eval.py`
- Modify: `tests/test_day10_release_decision.py`
- Modify: `docs/coworker-roadmap/DAY9_PILOT_QUALIFICATION_2026-11-12.md`

**Interfaces:**
- Consumes: Task 1 packet and D-only receipt; Task 2 comparison provenance; Day 9 `case_run_receipts[*].output_sha256`.
- Produces: CLI `prepare-blind` writes the reviewer packet and D-only receipt to distinct external paths; CLI `evaluate` verifies the original packet/receipt and candidate/competitor output files; Day 10 checks every candidate hash against the original first-run case-run receipt.

- [ ] **Step 1: Write failing CLI and Day 10 tests** for wrong packet bytes, wrong receipt digest, missing external receipt, wrong candidate/competitor output file, and candidate output hash substitution at Day 10.
- [ ] **Step 2: Run the focused Day 9 and Day 10 tests** and confirm the new CLI/Day 10 contracts fail.
- [ ] **Step 3: Implement** distinct external `--packet-receipt` and `--blind-packet` CLI inputs/outputs, exclusive writes, exact file digest checks, and Day 10 candidate-hash reconciliation.
- [ ] **Step 4: Update the operator runbook** with the reviewer echo fields, D-only receipt custody, and exact CLI commands. State that hashes are not signatures and D authenticates the underlying bytes separately.
- [ ] **Step 5: Run** `uv run --extra coworker pytest tests/test_ruke_pilot_eval.py tests/test_day10_release_decision.py tests/test_pilot_workflow_eval.py tests/test_release_contract.py -q -rs`.
- [ ] **Step 6: Run** `uv run --extra coworker python -m scripts.ruke_pilot_eval validate-registry` and `uv run --extra coworker python -m scripts.release_contract_check`.
- [ ] **Step 7: Commit** `fix(day10): reconcile blinded comparison output hashes with first-run receipts`.

## Final verification

Run the full repository suite and exact-head GitHub Actions on the final branch SHA. Record skipped tests and any environment-limited checks honestly. Confirm the reviewer packet contains no candidate/competitor labels or mapping and that all private receipt files remain outside the checkout. No pilot or live-evidence claims.
