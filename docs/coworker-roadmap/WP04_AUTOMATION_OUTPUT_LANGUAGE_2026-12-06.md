# WP04 — Automation output-language choice

- **Objective and user-visible behavior:** Let a user choose English or Bangla when creating an automation. A recurring briefing's exact review must show and bind the chosen output language. English remains the default.
- **Dependencies and current evidence:** Package 04A; existing automation API and runtime already accept and propagate output language. The creation form previously submitted `output_language: "en"` for every profile and offered no choice. The backend schema, scheduler, runtime and receipt contracts are unchanged by this task.
- **Base branch/SHA:** `main`, `6eed8b6206e48e69e6acb2df120baa18dea9e9c2`.
- **Work branch:** `fix/package04-automation-language`. Parent integration owns commit, PR and exact-head CI readback.
- **Existing interfaces reused:** `CoworkerClient.createAutomation`, its existing request key, and `acceptedBriefingSchedule` / `briefingScheduleSnapshot` in `AutomationWorkspace`.
- **Changed files:** `apps/web-editor/src/coworker/AutomationWorkspace.tsx`, new `apps/web-editor/src/coworker/automationLanguage.test.tsx`, the existing frontend test-runner list, this contract and `PROGRESS.md`.
- **Interface/schema compatibility:** No API or database changes. The existing `output_language` string receives `en` or `bn` from an accessible labelled select. Existing API clients retain their broader supported language-tag contract.

## Acceptance and implementation

1. A new automation still requests English by default.
2. Choosing **Bangla (বাংলা)** submits `output_language: "bn"` with the current goal identity and revision.
3. Daily and weekly briefing review text includes the language. The exact review snapshot includes it, and changing the choice clears consent; switching back does not silently restore the earlier approval. The form refuses a stale approval before making a request.
4. Changing language resets the creation request key, as other form edits already do. Retrying an unchanged request after a lost response retains the key so the accepted automation can be recovered without duplicate admission.
5. The new selector is disabled while an operation is in progress.

## Reproduction and verification

The six new component tests mount the real automation form. A controlled client boundary records its actual payload and request identity; the retry fixture models an accepted request whose response was lost.

- **RED:** `npm run test --workspace @shuddho/web-editor` exited 1 with **264 passed, five intended failures, zero skips** (269 total). The existing English behavior passed. The five missing-language scenarios failed because the form had no language control.
- **GREEN:** The same complete frontend command exited 0 with **269 passed, zero failures or skips**.
- **Build:** `npm run build --workspace @shuddho/web-editor` exited 0, including TypeScript checking, Vite production bundling and rollout-manifest generation.
- **Whitespace:** `git diff --check` passed.

## Boundaries and rollout

No new source, provider, tool, spending, send, purchase or booking authority is introduced. Goal ownership, source review, expiry, quiet hours, budgets and server-side admission remain under their existing checks. No schema migration is needed. Rollback is a normal source revert; persisted automation languages remain valid under the existing API.

This task does not prove Bangla content quality, operate a schedule or establish two natural firings. It does not modify existing saved automations or introduce a language-edit endpoint. Hosted bilingual output checks and Package 04A's frozen-candidate/operator evidence remain separate requirements.

## Completion evidence

| Level | Status | Evidence |
| --- | --- | --- |
| Implemented | Local source complete | Bounded frontend patch and six component regressions |
| Repository-verified | Local checks passed; final CI pending | 269 frontend tests; TypeScript/Vite build; diff check |
| Staging-verified | Not run | Requires approved frozen deployment and synthetic scenario |
| Production-qualified | No | No operated language/usefulness/cost evidence collected |
| Activated | No | No deployment or capability flags changed |

- **Residual risks:** Human language quality and actual scheduled output need operated evidence. This is a creation-form fix; existing automations keep their stored language.
- **Next exact action:** Independent diff review, publish this bounded change, read back required CI for the final revision, then collect authorized bilingual schedule evidence with the remaining Package 04A prerequisites.

## PR review and current-main conflict resolution — 6 December 2026

Current-main conflict review on 6 December: merge `ae31abda84f08293773bb78d9dea4cfad8122def` into this PR without rewriting its existing history. The only conflict was the prepended progress log; both the PR record and all incoming WP03 records are retained. Application and regression-test blobs match the pre-merge PR. Fresh merged-tree verification: 269 frontend tests passed with zero skips; TypeScript/Vite production build passed. Hosted checks must run on the new published head; independent maintainer approval remains required.
