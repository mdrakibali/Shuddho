# 03 — Codebase metrics ও complexity

## Scope, reproducible method ও limits

Git tracked path inventory থেকে working-tree code text পড়েছি। HEAD 1b3ea3b39dcf7559c8fe9d69fa82eca01923015e। Tracked code diff ছিল কেবল lockfile, যা source ranking-এর বাইরে। apps/packages/services/shared/ml/scripts/tests-এর .py, .ts, .tsx, .mts, .js, .mjs, .css ও .html অন্তর্ভুক্ত। Fixtures, generated Next type stub, dependencies, build/cache/vendor, minified code, binaries, datasets, logs, snapshots ও checkpoint bytes বাদ। Migrations Python bucket-এ report করা হয়েছে; Prisma schema/SQL ও config source LOC-এর বাইরে। File paths test/tests/__tests__, test_ বা .test./.spec. naming test bucket। এতে browser fixture ও runner-ও ধরা হয়েছে। scripts folder operator/support bucket; browser/sandbox workers এই group-এ থাকলেও runtime roles আছে।

Physical LOC-এ blanks/comments অন্তর্ভুক্ত। Python 3.13.5 ast থেকে class/function line spans এবং nested control-statement depth। অক্ষত local TypeScript 5.9.3 parser থেকে syntax/line span, TSX capitalized function candidates এবং literal imports। Node parser-এ Git path list stream করেছি; project execution/typecheck করা হয়নি। Python duplicate measurement AST body uses no location attributes। Function span complexity বা timing-এর পরিমাপ নয়। Cyclomatic complexity, coverage ও bundle size অমাপা।

| Bucket | Files | Physical lines | Nonblank lines |
|---|---:|---:|---:|
| Product source/config code | 362 | 99,186 | 91,402 |
| Scripts and worker entry helpers | 142 | 69,348 | 63,851 |
| Tests/fixtures by path or name | 354 | 126,885 | 111,538 |
| Python migrations | 77 | 4,670 | 4,176 |
| Total measured code corpus | 935 | 300,089 | 270,967 |

Git tracked inventory 1,750 files, 631 Markdown (docs/ 587)। Phase 01–03 audit files untracked বলে baseline count-এর বাইরে।

| Language / extension | Files | Physical lines | Notes |
|---|---:|---:|---|
| Python | 709 | 257,298 | 217 product, 134 scripts, 281 tests, 77 migrations |
| .ts | 86 | 11,843 | Generated Next stub excluded; test ও handwritten declaration included |
| .tsx | 75 | 18,595 | 50 product, 25 test |
| .mts | 3 | 43 | Handwritten interfaces for JS modules |
| .js + .mjs | 43 | 6,042 | One .js and 42 .mjs |
| CSS | 15 | 6,004 | Workspace styling, includes legacy and feature styles |
| HTML | 4 | 264 | Application entry/popup; docs prototypes excluded |

## Product file/LOC by ownership

| Surface | Files | LOC | Surface | Files | LOC |
|---|---:|---:|---|---:|---:|
| apps/web-editor | 79 | 20,325 | services/coworker | 132 | 55,272 |
| apps/editor | 8 | 2,884 | services/api | 11 | 3,308 |
| apps/coworker | 7 | 1,349 | services/analysis | 15 | 4,264 |
| apps/web | 8 | 385 | services/rules | 13 | 1,207 |
| apps/api | 12 | 498 | services/spell | 6 | 1,199 |
| apps/chrome-extension | 9 | 2,470 | services/feedback + normalizer + suggestion_manager + package root | 10 | 912 |
| packages/* | 21 | 596 | ml/* and root | 22 | 3,094 |
| shared/* | 9 | 1,423 | Coworker migrations (separate) | 77 | 4,670 |

## Top 20 investigation files

এই তালিকা large source signals ও user-flow relevance মিলিয়ে বেছে নেওয়া। নিচে product/backend ও operator দুটোই আছে। Raw physical top sizes মধ্যে editor styles.css (1,469) ও coworker styles.css (1,235)-ও আছে; CSS modularity visual Phase 06-এর বিষয়। প্রতিটি row-তে caller/dependency, probable benefit ও risk আছে।

| File ও LOC | Ownership, callers ও complexity signal | Decomposition benefit / risk |
|---|---|---|
| [cohort_release_ledger.py L6981](../../../scripts/cohort_release_ledger.py#L6981) · 7,740 | CLI, many append/verify shapes, test callers; main 756 lines, branch nesting peak 21 under AST rule। [Tests L8](../../../tests/test_cohort_release_ledger.py#L8) | Command dispatch tests shorten, signing/order high risk। |
| [agent_repository.py L94](../../../services/coworker/agent_repository.py#L94) · 3,064 | API/runtime → decisions, claims, budgets and receipts; class 2,971 lines। [Runtime L189](../../../services/coworker/agent_runtime.py#L189) | Transaction-aligned extraction after replay; high risk। |
| [api.py L2812](../../../services/coworker/api.py#L2812) · 2,872 | Mounted router, errors, identity, distinct domains, 48 Python import statements। [Container L50](../../../services/coworker/container.py#L50) | Route family test isolation; moderate middleware risk। |
| [automation_repository.py L23](../../../services/coworker/automation_repository.py#L23) · 2,516 | Worker/scheduler → revision, occurrences, notifications and overlap; 2,494-line class। [Worker L350](../../../services/coworker/worker.py#L350) | Shared state predicates first, migration/lease high risk। |
| [web-editor/App.tsx L141](../../../apps/web-editor/src/App.tsx#L141) · 2,381 | Editor wrapper → editing, check queue, preference, history/status and render; 1,742-line component। [Editor import L7](../../../apps/editor/src/App.tsx#L7) | Extract snapshot seam after tests; moderate rich-state risk। |
| [ruke_pilot_eval.py L1968](../../../scripts/ruke_pilot_eval.py#L1968) · 2,273 | CI/CLI evidence validation, registry, blinded scoring and packaging। [CI L436](../../../.github/workflows/ci.yml#L436) | Separate subcommands, golden artifact required; high evidence risk। |
| [repository.py L69](../../../services/coworker/repository.py#L69) · 2,256 | API/runner/worker metadata, upload, task, quotas and worker claims; class 2,188 lines। [Runner L30](../../../services/coworker/runner.py#L30) | Bounded role repositories reduce fan-out; high transaction risk। |
| [browser.py L309](../../../services/coworker/browser.py#L309) · 2,237 | API/runtime/worker claims, sessions, snapshots, takeover, 1,929-line class। [API L1777](../../../services/coworker/api.py#L1777) | Typed lifecycle seams; high authority/claim risk। |
| [cohort_recovery_verification.py L1629](../../../scripts/cohort_recovery_verification.py#L1629) · 2,124 | Evidence comparison, signing and CLI; build_recovery_evidence 416 lines। [Test L12](../../../tests/test_cohort_recovery_verification.py#L12) | Fixture/CLI split after result equivalence; high evidence risk। |
| [sandbox.py L198](../../../services/coworker/sandbox.py#L198) · 2,047 | API/Fly/runtime → leases, artifact and execution ownership; 1,850-line class। [API L1703](../../../services/coworker/api.py#L1703) | Boundary seams useful only after lifecycle replay; high risk। |
| [models.py L1817](../../../services/coworker/models.py#L1817) · 2,044 | SQLAlchemy declarations consumed across repositories/migrations। [Migration env](../../../services/coworker/migrations/env.py) | Readability split possible, limited immediate payoff and metadata/migration risk। |
| [shuddho_api/app.py L284](../../../services/api/shuddho_api/app.py#L284) · 1,823 | FastAPI composition, AI policy, local/LLM diagnostics and state; 49 Python import statements। [Cache L355](../../../services/api/shuddho_api/app.py#L355) | Isolate cache/admission per tests; moderate ingress compatibility। |
| [coworker/client.ts L583](../../../apps/web-editor/src/coworker/client.ts#L583) · 1,570 | UI callers + client facade; 988-line class with DTO/stream/upload/error paths। [Package façade L2](../../../packages/coworker-client/src/index.ts#L2) | Add boundary decoders, then endpoint groups; medium auth risk। |
| [transaction_repository.py L113](../../../services/coworker/transaction_repository.py#L113) · 1,549 | Transaction proposal/claim/read and receipts via API/adapter; class 1,437 lines। [Container L62](../../../services/coworker/container.py#L62) | Domain split after receipt tests; high risk. |
| [core_agent_observability.py L892](../../../scripts/core_agent_observability.py#L892) · 1,547 | CI telemetry economics and comparative evidence, compare function 598 lines। [CI L467](../../../.github/workflows/ci.yml#L467) | Separate pure compare from I/O, exact evidence needed। |
| [cohort_scale_activation.py L978](../../../scripts/cohort_scale_activation.py#L978) · 1,530 | Operator scale evidence and validation; release ledger dependency। [Test L11](../../../tests/test_cohort_scale_activation.py#L11) | Smaller evidence builders after stable fixtures; high rollout risk। |
| [action_repository.py L70](../../../services/coworker/action_repository.py#L70) · 1,498 | Approve/claim/reconcile, binding persistence exposed to action service; class 1,429 lines। [Actions L333](../../../services/coworker/actions.py#L333) | Test use-case boundaries; exact hash/idempotency high risk। |
| [connector_reads.py L70](../../../services/coworker/connector_reads.py#L70) · 1,405 | Read repository + service, connector scopes/snapshots and event effects। [Container L100](../../../services/coworker/container.py#L100) | Optional read-only service split behind source checks; medium-high risk। |
| [FlyWorkspace.tsx L197](../../../apps/web-editor/src/coworker/FlyWorkspace.tsx#L197) · 1,124 | CoworkerWorkspace → editor draft, Git, admitted code/test/repair receipts; 928-line component। [Caller L25](../../../apps/web-editor/src/coworker/CoworkerWorkspace.tsx#L25) | Exact draft-generation fixture first, medium-high risk। |
| [ConversationWorkspace.tsx L36](../../../apps/web-editor/src/coworker/ConversationWorkspace.tsx#L36) · 1,093 | CoworkerWorkspace → history/projections/reply/brief dispatch; 1,058-line component। [Caller](../../../apps/web-editor/src/coworker/CoworkerWorkspace.tsx) | Extract one state boundary at a time; medium-high risk। |

Editor wrapper App.tsx 1,053 lines, App component 1,013। Other sizeable components AutomationWorkspace 595 and ActionWorkspace 472 function lines। Python Settings.validate 479 and ContextService._resolved 410 lines mix multiple capability paths। TS import spread peak among measured non-test files CoworkerWorkspace (25), Writing App and ConversationWorkspace (14 each)। Python import counts include local imports, e.g. Container 46। No arbitrary line limit proposed। [Editor L41](../../../apps/editor/src/App.tsx#L41) · [Automation L30](../../../apps/web-editor/src/coworker/AutomationWorkspace.tsx#L30) · [Action L25](../../../apps/web-editor/src/coworker/ActionWorkspace.tsx#L25) · [Settings L458](../../../services/coworker/config.py#L458) · [Context L220](../../../services/coworker/context.py#L220)

**Next step।** Highest-benefit decomposition starts from reproducible state/caching failures, then call-pressure measurement; release/receipt critical modules require stronger regression baselines। [Register](16_TECHNICAL_DEBT_REGISTER.md) · [Strategy](18_REFACTORING_STRATEGY.md)
