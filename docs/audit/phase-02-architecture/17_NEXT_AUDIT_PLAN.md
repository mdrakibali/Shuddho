# 17 — Next audit plan

## Phase 03 — Feature and workflow verification

Phase 02 is static architecture. Phase 03 remains pending until user approval. Use commit 1b3ea3b39dcf7559c8fe9d69fa82eca01923015e as reference, then capture authorized local/CI/non-production evidence and status by feature. Review any environment-specific prerequisites before execution. [Baselines and coverage](../AUDIT_PROGRESS.md)

| Priority | Journey / fixture | Acceptance evidence |
|---|---|---|
| P0 | A + B writing local and mocked provider | Bangla spelling/rules, exact Unicode span, explicit provider admission matrix A01, empty vs failed AI distinction, capped reviewed extent A12 and safe edit/replace। |
| P0 | C + J auth, streaming and session | First chunk before end on approved stream path, bounded failure/retry control, chat durable reply recoverable after disconnect, session rotation A05/A06, logout scope। |
| P0 | D + E task and artifact | Idempotent task/run, correct worker version/replay, SSE reconnect, hash-verified four-file export and correct failure/warning। |
| P0 when demonstrated | H + I approval and recurrence | Isolated/mock provider exact approval, side-effect receipt and no retry of uncertainty; previous terminal status releases schedule per A02; A10 clock/crash ordering proof। |
| P1 | F + G document and context | Expiry list/read/manifest alignment A04, exact saved copy/handoff, consent/pin and deletion/revocation with synthetic sources। |
| P1 when extension scope | K stale/non-BMP and optional tone | No outdated edits A07; core suggestion useful with optional failure A14; correct target and profile semantics। |
| P1 | Compatibility and runtime prerequisites | Legacy vs canonical contracts, stable configured targets, reproducible build from reviewed lock baseline, per-role health/readiness meanings। |

Record command/fixture, environment, commit, scope and expected vs observed outcome. Tests that call providers or modify controlled infrastructure require the user's authorization and phase scope; synthetic fixture work should preserve confidentiality and original source evidence. Findings may then be promoted to Runtime Verified only for exact exercised boundaries. Phase 04 should deepen authorization/reliability, Phase 05 deployment evidence. Phase 09 covers AI quality/model evaluation as requested. Rival research and current vendor/service migration/cost questions remain out of this phase. [All request lifecycles](05_REQUEST_LIFECYCLES.md) · [Issue register](14_ARCHITECTURE_ISSUE_REGISTER.md)
