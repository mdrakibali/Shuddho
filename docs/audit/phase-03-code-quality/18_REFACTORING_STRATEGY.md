# 18 — Refactoring ও improvement strategy

**Scope ও method।** Source-confirmed behavior, earlier acceptance criteria, code concentration and release/ownership risks weighed। No implementation। All timing qualitative, demo scope should govern.

| Classification | Candidate / rationale | Preserve and gate |
|---|---|---|
| KEEP | Bangla local fallback, exact spans, provider-specific structured parsing, shared Supabase session, typed receipts/approval, outbox/Temporal histories, object readback and role-scoped APIs। | Existing owner and preview binding, environment compatibility ও durable evidence. [Prior architecture](../phase-02-architecture/15_ARCHITECTURE_IMPROVEMENT_OPTIONS.md) |
| FIX | P0 scoped BUILD-001 and prior A01/A02/A07 if demo uses path; bounded REACT-002, BUILD-003 where verified. | Fake transport/read-only profile only in verification phase, avoid unrelated behavior changes. [Priority](19_HACKATHON_PRIORITY_RECOMMENDATIONS.md) |
| SIMPLIFY | Cache/job lifecycle bounds and endpoint-level decoder handling; profile onboarding and scope-aligned test discovery. | PY-001/002, TS-001, BUILD-002 preserve current sync/compat routes. |
| EXTRACT | Owner-scoped client implementation behind existing @rukh/coworker-client; small pure helpers after parity. | MONO-001/DUP-002. No new workspace required; test three Vite entries and owner/handoff/WS differences. |
| CONSOLIDATE | Auth config test target and reply terminal settlement routine. | DUP-001/PY-004 keep SDK session, SSE, non-stream, durable claim semantics distinct; preserve provider redaction. |
| DEPRECATE | Legacy API/Next/async writing public surfaces after consumer/CI and migration plan. | Phase 02 A08/A09. Maintain legacy package names, IDs and endpoint behavior during transition. |
| REMOVE CANDIDATE | Unreferenced editor ProseMirror helpers or provider Protocol after reachability confirmation. | DEAD-001. Keep active textSurface and Tiptap regression evidence until validation. |
| DEFER | Module splits across AgentRepository, workflow APIs, ReleaseLedger and version/history data redesign. | Release/approval replay, source provenance and migration compatibility require stronger test baselines. |

## Before/after ownership illustration

```mermaid
flowchart LR
    subgraph Current["Current source ownership"]
        A["Editor and Coworker wrappers"] --> B["web-editor internals"]
        B --> A
        C["coworker-client facade"] --> B
    end
    subgraph Proposed["Proposed after parity checks"]
        W["Shell and wrappers"] --> P["Stable existing public package exports"]
        P --> T["Typed owner-bound client / shared primitives"]
    end
```

The right-hand graph is proposed; do not read it as present implementation. [Current graph](01_MONOREPO_STRUCTURE_AUDIT.md)

| Option | Benefit, drawbacks and affected scope | Effort, tests and coordination | Hackathon suitability |
|---|---|---|---|
| A — Minimal targeted fixes | Small blast radius and preserves delivery. Deferred package/caching structure debt remains. | Small/low–medium risk; one bounded fix after a deterministic repro, clean profile and focused rollback check. Single owner+reviewer. | Recommended for Dec 26. |
| B — Incremental engineering | Better ownership, package declarations, decoder fixtures and test cost. Risk of cross-app parity and build changes. | Medium; sequential slices, stable public exports, build grid, file/approval/stream fixtures. Coordinate across frontend/Python/CI owners. | A few small verified slices only; broader changes after demo. |
| C — Major structural refactoring | Could reduce broad coupling if measured. Migration/replay/schema/hosted parity workload high. | High; require consumer inventory, performance/incident evidence, compatibility rollout and full negative suites. Multiple teams. | Defer. No rewrite or tech migration evidenced. |

**Limitations ও success।** Measure affected workspaces/test burden before broad extraction, retain stable outputs and rollback. More LOC or duplicate count alone does not justify structural change. [Metrics](03_CODEBASE_METRICS_COMPLEXITY.md) · [Register](16_TECHNICAL_DEBT_REGISTER.md)
