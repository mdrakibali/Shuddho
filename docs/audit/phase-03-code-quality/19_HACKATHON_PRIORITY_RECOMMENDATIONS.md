# 19 — ২৬ ডিসেম্বরের demo priorities

**Scope ও method।** Source-confirmed findings mapped to likely demo paths and rollback risk। Essential journey and hosting selection user configuration dependent। P0 includes conditional trigger; no runtime verification or code fix done।

## P0 — Selected flow blockers

| Issue and files | Expected outcome, prerequisites and regression risk | Validation ordering |
|---|---|---|
| BUILD-001, root .dockerignore, apps/api/Dockerfile, infra/docker-compose.yml | Legacy image only if demo relies on gateway/Next or extension target. Inputs available without expanding secret/data context. Risk small–medium for image/lock parity. | First verify isolated legacy Compose/build target in Phase 04, then contained config change with rerun. If Vite/Python demo only, legacy image change can wait. |
| A01, services/api/shuddho_api/app.py | Quick check reliably local according to explicit option/approved env policy. Define disable and required model semantics; no accidental provider invocation. Risk moderate; keep explicit providers and diagnostics. | Phase 04 fake transport option/flag matrix before targeted fix. |
| A02, services/coworker/automation_repository.py + agent_repository.py | When recurring demo selected, terminal run is recognized and next occurrence handled by intended policy. Requires active/terminal fixture cases and known profile. Risk medium around buffer/replay. | Test repeated synthetic schedule with needs_input/blocked before change; verify same-key admission and active overlap unchanged. |
| A07, extension analyzer.ts/content.ts/editable.ts | When extension shown, stale text and offsets protect optional edit apply. Preserve valid suggestion span behavior. Risk medium due DOM modes. | Fake response ordering, emoji prefix and explicitly observed edit fixture before fix; regress textarea/contenteditable. |

## P1 — Small high-impact improvements

| Issue / affected paths | Outcome and prerequisites | Regression risk / validation |
|---|---|---|
| REACT-002, lib/api.ts and Writing App.tsx | Denied storage path has usable configured base and memory-only profile. | Low–medium; fixture before correction plus existing production override and writer privacy checks. |
| BUILD-003, manifest writer and Vite UI gates | Artifact flag and UI acknowledge same effective value. Confirm supported flag contract. | Medium; Phase 04 default/lower/upper cases, no backend authority widening. |
| A05/A06, Coworker client and Editor App | Selected chat: first incremental SSE event before stream ends; selected library: token refresh keeps/refetches same owner snapshots. | Medium; mock timestamps/session callbacks, preserve abort/final recovery and reauth clearing. |
| BUILD-002 + TS-001, extension tests and action/suggestion parsers | Selected demo features get known collection and bounded malformed output handling. | Low–medium; confirm suite ran, malicious/invalid payload safely rejected without impacting normal path. |
| DX-001/BRAND-001, setup docs and visible copy | Choose one documented demo profile, correct visible legacy labels where shown. | Low; validate paths with fresh reader and selected surfaces. Preserve internal IDs. |

## P2 / P3

P2 after event: DEP-001/003 resolved profiles, PY-001/002 cache/job lifecycle, PY-004 terminal parity, REACT-001 gated polls where not showcased, focused package boundary and test discovery cleanup. P3: dependency-verified DEAD-001 removals, larger app ownership shifts and legacy retirement after compatibility evidence. Continued high-risk migration/retention and provider changes remain separate scope.

**Stop rule।** User-facing validation and readiness evidence precede change. Runtime verification will distinguish actual demo blockers from configured/potential defects. [Issue register](16_TECHNICAL_DEBT_REGISTER.md) · [Next audit](20_NEXT_AUDIT_PLAN.md)
