# Day 9 blinded-output provenance — design

**Date:** 2026-12-01  
**Scope:** WP05 / Day 9 Task 6 and Day 10 original-evidence reconciliation  
**Status:** implementation proposal executed under the user's explicit instruction to proceed without an approval pause

## Intent

Bind every blinded comparative judgment and third-party adjudication to the exact candidate and competitor response bytes that were presented in the reviewer packet. Prevent a valid-looking rubric/preference from being replayed against substituted A/B outputs, a different packet, or a different frozen candidate run.

## Current behavior and gap

The candidate first-run ledger already hashes canonical candidate draft JSON and the reviewer packet contains A/B response objects. However, `prepare_blind` currently emits no response hashes or private output mapping receipt. Comparative reviewer and adjudicator rows carry rubrics and evidence-note digests but no packet or response hashes. The Day 10 comparison validator can replay preferences and A/B position mapping but cannot prove those votes reference the outputs in the original packet or the candidate first-run ledger.

## Goals

- Hash each exact canonical candidate and competitor output object with SHA-256.
- Emit an anonymized reviewer packet with per-position response hashes but no product labels, release IDs, source revisions, manifest digest, run IDs, key, or candidate/competitor mapping.
- Emit a separate D-only receipt binding the exact reviewer-packet file digest, exact candidate/competitor JSONL file digests, frozen manifest digest, per-case output hashes, and AB/BA response-hash order.
- Require every original comparative judgment and independent adjudication to echo the packet digest and both response hashes for its exact case/position.
- Verify reviewer echoes against the D-only receipt, preserve the provenance in the private Day 9 comparison report, and have Day 10 reconcile candidate hashes against original candidate case-run receipts.
- Preserve the existing rubric, blinding, reviewer independence, disagreement/adjudication, language totals, Wilson interval, source-support and NO-GO policies.

## Non-goals

- No cryptographic signature or proof of human identity is claimed. SHA-256 binds bytes and detects substitution when the D-only receipt and original files are independently authenticated; it does not authenticate the custodian or reviewers.
- No output content, reviewer notes, prompts, answer keys, or blinding key is placed in public reports.
- No change to quality thresholds, competitor methodology, statistical claims, provider/model, production flags, live staging, Supabase, PostHog, or pilot activation.

## Approaches considered

1. **Per-vote output hashes only.** Smallest code change, but without a packet digest and independently preserved sidecar, the same reviewer hashes could be copied onto a different packet.
2. **D-only packet receipt plus per-vote echoes (chosen).** Hashes the exact candidate/competitor outputs and packet bytes; preserves the A/B mapping outside the reviewer packet; every vote and adjudication repeats the packet and response hashes. Day 10 cross-checks candidate hashes against the immutable first-run ledger. This fits the existing SHA-256/write-once custody model without new dependencies.
3. **Signed attestations / PKI.** Stronger origin authentication, but requires key issuance, custody, signing infrastructure, verifier policy, and independent human identity integration that the current project does not have. Do not imply signatures exist.

## Architecture and data contract

- `prepare_blind` validates the candidate through the existing candidate ledger and validates all 40 competitor outputs against the frozen manifest/comparator identity. It returns the reviewer packet rows and a D-only receipt payload.
- Each reviewer packet row contains `case_id`, `position`, `response_a`, `response_b`, `response_a_sha256`, and `response_b_sha256`. The hashes are canonical SHA-256 digests of the exact JSON response objects. The packet remains anonymized.
- The CLI writes the packet with exclusive create, computes its exact file SHA-256, adds that digest to the D-only receipt, and writes the receipt separately with exclusive create.
- During evaluation, the CLI reads the exact packet and D-only receipt from paths outside the repository, verifies their file digests and frozen manifest/candidate/competitor output file hashes, and recomputes per-case output hashes from the actual JSONL files.
- Each comparative judgment and adjudication includes `packet_sha256`, `response_a_sha256`, and `response_b_sha256`. The evaluator rejects missing, malformed, stale, swapped, or substituted values.
- The private comparison report retains packet/receipt/file digests, candidate/competitor output digests, both AB/BA hash pairs, and the hashes echoed by each original judgment/adjudication.
- Day 10 validates the private comparison structure and requires each candidate output hash to equal the corresponding original Day 9 `case_run_receipts[*].output_sha256`. Competitor and packet file digests remain D-authenticated external evidence claims.

## Security and privacy constraints

- The reviewer packet must not expose candidate identity, competitor identity, candidate-position mapping, candidate source SHA, release ID, manifest SHA, run IDs, or the blinding key.
- The D-only receipt is private and must be stored outside the developer checkout with exclusive creation and restrictive file permissions.
- The exact packet, candidate JSONL, competitor JSONL, D-only receipt, original judgments, private evidence-note text and human access/audit records remain in D custody.
- A report digest is not a digital signature. D must authenticate the original file bytes and custody/access logs independently.
- A missing or inconsistent binding fails closed; it must never be backfilled into a historical first-run report.

## Verification

Test first: substituted candidate output, competitor output, packet bytes, A/B ordering, missing/invalid per-vote hashes, adjudication hash mismatch, wrong manifest/file digest, and Day 10 candidate-hash substitution must fail. Valid AB/BA packets and original votes must pass. Run the canonical Day 9 evaluator tests, Day 10 decision tests, release-contract tests and exact-head CI.

## Release boundary

This is source-level evidence integrity only. It does not assert that an independent holdout was executed, a real competitor was operated, D authenticated the receipt, live recovery scenarios passed, or a pilot is authorized. Maintain SOURCE_ONLY / NO-GO.
