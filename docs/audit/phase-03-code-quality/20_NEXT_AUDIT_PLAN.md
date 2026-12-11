# 20 — Next audit plan

## Phase 04 — Runtime, build ও reliability verification

User approval-এর পরে শুরু। Phase 02 originally queued feature verification at Phase 03; user scoped this Phase 03 to engineering/source audit and deferred runtime/build execution to Phase 04. Use current pinned Git baseline and pre-existing lockfile digest, capture any differences before running plans। [Progress](../AUDIT_PROGRESS.md)

| Order | Authorized later verification scope | Evidence to record |
|---|---|---|
| 1 · Reproducibility | Selected Vite shell and wrappers on clean controlled profile, Node/TS lock provenance, legacy Docker context only if needed, correct npm/uv installation method approved. | Exact commit/lock hash/context, tool versions, targeted build/test outcomes and missing platform native packages. BUILD-001, DEP-001/003, prior A15. |
| 2 · Config and setup | Build flag parity, API/worker readiness, optional ML import/fallback, local writing vs Coworker dev, shell credentials absent. | Manifest and rendered capability agreement, degraded fallback under synthetic failure, explicit state per test. BUILD-003, PY-003, DX-001. |
| 3 · Demo user journeys | Bangla check exact spans, fake-review admission, chat stream, same-owner library refresh, private artifact hash/readback, extension stale guards if showcased. | Source-equivalent fixtures and real browser timing where allowed, endpoint-by-endpoint expected and observed state. TS-001, REACT-001/002, A01/A05/A06/A07. |
| 4 · Race/recovery | Synthetic concurrent async jobs, cache TTL, DB delay/event loop, reply lease error, Temporal terminal overlap/cancel, occurrence notifications and approval/receipt idempotency. | Deterministic regression test and state projection proof. PY-001/002/004/005, A02/A10. |
| 5 · Test/contract/advisory inventory | Extension runner discovery, typed/negative DTO fixtures, deprecated consumers, supported wheel contents, trustworthy advisory evaluation if separately authorized. | No module removal without build/consumer proof. Separate vulnerability and runtime evidence status from static metrics. |

**Exit criteria।** Exact tested snapshot, selected demo priorities, runtime verified/failed/skipped results and dependency tooling prerequisites documented. Preserve all user changes and permission boundaries. Any needed isolated installation or access scoped to authorization for that work. Build/run/reliability verification pending, production and paid services not prerequisites for synthetic checks. Phase 05 deployment readiness, Phase 06 visual/product research and Phase 09 model quality remain separate. [Priority plan](19_HACKATHON_PRIORITY_RECOMMENDATIONS.md)
