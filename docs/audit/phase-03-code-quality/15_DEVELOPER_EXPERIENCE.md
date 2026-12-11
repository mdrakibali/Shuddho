# 15 — Developer experience ও team workflow

**Scope ও method।** Root README, AGENTS/skill, roadmap history, env templates by key references, scripts, CI, docs ownership, Git hooks sample files and current audit baseline reviewed. Actual setup, CI runs, local service startup or external profile verification postponed.

| Workflow | Strength | Friction ও measured improvement |
|---|---|---|
| First checkout | README local Python + Vite guide, Node >=22 per root, Python supported range and lock. Scoped npm dev aliases. [README L19–36](../../../README.md#L19) · [Root L5–33](../../../package.json#L5) | dev:all alias spans writing profile, full agent stack needs separate Compose + environment. Add explicit profile/port/what-runs matrix and identify optional local auth/worker dependencies. DX-001. |
| Find right code | Phases 01/02 map app ownership and lifecycle. Shared TypeScript contracts & auth help navigation. [Application architecture](../phase-02-architecture/02_APPLICATION_ARCHITECTURE.md) | Cross-app import cycles make feature ownership ambiguous. Use file group owners/review domains in docs and default route map. |
| Edit and validate | TS strict, targeted npm suites, pytest markers and JUnit mandatory gates, browser fixture CI. [TS L12–19](../../../tsconfig.base.json#L12) · [CI L193–221](../../../.github/workflows/ci.yml#L193) · [Mandatory gate](../../../scripts/mandatory_test_gate.py) | Extension test orphan + web-editor list maintenance, package builds repeated. Introduce source-backed command checklist and collection parity before tool expansion. |
| Configuration/debug | .env.example and .env.coworker.example, health/deep and restricted runtime manifest, rollout contract. [Writing env](../../../.env.example) · [Coworker env](../../../.env.coworker.example) · [Health L401](../../../services/api/shuddho_api/app.py#L401) | Separate base/dev aliases, credentials and effective flag casing. API local dotenv parser vs python-dotenv worker syntax; document supported env source once validated. |
| Reviews and safety | Root AGENTS + shuddho-engineering sets Bangla fallback, owner/approval/receipt invariants, exact-head requirements. Repository workflows define governance checks. [AGENTS L16](../../../AGENTS.md#L16) · [Skill L28–55](../../../.agents/skills/shuddho-engineering/SKILL.md#L28) · [CI L1191](../../../.github/workflows/ci.yml#L1191) | Local hooks only samples, additional nested rules/tracked CODEOWNERS not found. Review scopes should be explicit in docs. Live branch protection and exact CI not inferred. |

## Proposed onboarding structure

1. Select writing, full Coworker, standalone wrapper, extension or legacy compatibility surface using [ownership matrix](01_MONOREPO_STRUCTURE_AUDIT.md)।
2. Record required runtime/lock/flag profile and expected target outputs. Developer docs should state when used commands boot API only, when Temporal/DB/worker required, and which scripts may initiate external operations. [Tooling](12_BUILD_TOOLING_AUDIT.md)
3. Run only authorized scoped verification in later phase, then record exact source, invoked suites and skipped tests in audit progress। Team setup success criterion: one user journey trace and matching command/CI owner identifiable from docs for each current surface.

Historical handoff and deployment docs are distinct evidence snapshots. Repo has useful conventions and tests; ownership friction is medium-confidence team impact, not a measured onboarding benchmark. [Register](16_TECHNICAL_DEBT_REGISTER.md) · [Phase 04 plan](20_NEXT_AUDIT_PLAN.md)
