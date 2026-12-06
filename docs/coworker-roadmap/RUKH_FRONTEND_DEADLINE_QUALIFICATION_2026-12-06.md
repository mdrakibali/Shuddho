# Rukh frontend deadline qualification — 6 December 2026

- Objective: make the existing response-body deadline regression deterministic while preserving the real request deadline, upstream cancellation and readable Bangla response behavior.
- Source base: final combined candidate #1060, `418b123351d95c334f7d8b315016f16f0d860cfc`, tree `4bf7cc2e77238a1f57db7734867a18ae45d3f2a6`; main remains `ac9d7b0dcb0c16363e2ff5947bf68a04f1df5808`.
- Work branch/PR: continue `integrate/rukh-five-package-security-20261206` / #1060 with one bounded qualification correction.
- Exact paths: `apps/web-editor/src/lib/fetchWithTimeout.test.ts`, this task, and `docs/coworker-roadmap/PROGRESS.md`.
- Reused interfaces: real `Response`, `ReadableStream`, `AbortSignal`, Node test-context timer mocks and the existing `fetchWithTimeout`.
- Runtime, signatures, schema, dependencies, CI collection, capability flags and approvals: unchanged. Runtime helper blob remains `bf796023a92b3d52e6947f07c3d72b902bd1a695`.
- Boundary: no provider/model calls, hosted writes, external sends, credentials, deployment or activation. Controlled fetch uses inert test URLs; the two retained integration cases use a local HTTP server.
- Rollback: revert this isolated test/documentation correction; no runtime or database rollback is needed.

## Reproduced gap

Marking #1058/#1060 ready for independent review automatically started their existing full CI workflow without changing either source head. The #1058 [frontend job 146016272334](https://github.com/rumman52/Shuddho/actions/runs/47628780486/job/146016272334) reported **358 passed / one failed / zero skipped**. In the first deadline test, the expected `FetchTimeoutError` rejection passed, but `headersSent === true` failed after 126.866 ms. The fixture had not delivered headers within the request's 100 ms deadline, so it had never reached the body phase it intended to test. The same test passed on unchanged #1060's readiness frontend job; this does not erase the failed observation.

The original test blob is `7d42df58a4df8b1b4047ad4e250b2c32970080f0`. Exact original helper/test bytes were recovered from GitHub. On Node 24.22.3 the three original cases passed normally. Delaying only the first native fetch by 150 ms reproduced the same `false !== true` headers assertion: **one failed / two passed / zero skipped**. The production helper correctly maintains its timer across `response.clone().arrayBuffer()`; no runtime defect was established by this failure.

## Correction and acceptance

The body-phase case controls only fetch delivery and the request timer. It uses an actual Response and unfinished ReadableStream with zero high-water mark, awaits real reader demand, and verifies that each of two nonempty chunks leaves the producer queue. It spends 40 of the original 100 ms before delivering headers, sends body chunks at different virtual times, asserts that the request is still pending and un-aborted at 99 ms, and requires an aborted signal plus `FetchTimeoutError.timeoutMs === 100` at 100 ms. Headers and byte progress cannot restart the deadline.

A separate case keeps fetch pending before headers and verifies the same 99/100 ms boundary, one fetch invocation and the typed timeout. Rejections are observed immediately; cleanup settles pending streams/promises and the test context restores mocks. The per-test wall-clock timeout is only a hang detector, not the pass condition.

The existing real HTTP upstream-cancellation test and successful unread-response/URL/header/Bangla metadata test remain unchanged. The runtime helper and all production timeout constants remain unchanged.

## Local evidence and commands

Local development used exact TypeScript bytes and Node's built-in `stripTypeScriptTypes(..., { mode: "strip" })`, with only the local import specifier rewritten to `./fetchWithTimeout.mjs`. Temporary JavaScript, first-fetch-delay and intentionally broken helper variants are scratch probes, not repository changes. This is focused Node 24 evidence; the repository's actual esbuild runner and Node 22 CI remain required.

| Probe | Actual result |
| --- | --- |
| Original focused module, ordinary local HTTP | 3 passed / 0 failed / 0 skipped |
| Original module with first-fetch 150 ms delay | 2 passed / 1 failed / 0 skipped; same headers assertion as CI |
| Corrected focused module | 4 passed / 0 failed / 0 skipped |
| Corrected module with the same delayed-network harness | 4 passed / 0 failed / 0 skipped |
| Temporary mutant removes body wait | 2 passed / 2 failed; corrected deadline assertion and existing upstream-cancellation assertion detect the regression |
| Temporary mutant restarts timeout after headers | 3 passed / 1 failed; original 100 ms deadline assertion detects the regression |

Commands executed against the isolated transpiled fixtures:

```sh
node --test original/fetchWithTimeout.test.mjs
node --import ./delay-first-fetch.mjs --test original/fetchWithTimeout.test.mjs
node --test candidate/fetchWithTimeout.test.mjs
node --import ./delay-first-fetch.mjs --test candidate/fetchWithTimeout.test.mjs
node --test mutant-no-body-wait/fetchWithTimeout.test.mjs
node --test mutant-reset-at-headers/fetchWithTimeout.test.mjs
```

Original log SHA-256 values:

| Record | SHA-256 |
| --- | --- |
| Reproduced delayed original | `f8190d2d8d52f6fe5225a564b9da148975cdfe12137a19aecd03ab666354eb17` |
| Corrected focused pass | `ff72e9df8ce7626a7bc6c4e383bd7ef95038961e31e56841f884e80722b15a7b` |
| Corrected delayed-network pass | `fe35450d4b3d12391967835479614c2ef15c5a44599fd3e82b747fd0adbac571` |
| Missing-body-wait mutant | `65c88dbf5be67ea08cfe5eb56deb6b1155e7e646b382ee1502837cc438353b54` |
| Restarted-deadline mutant | `c61fda92229b57c6a281606683bf4714b6fdec749a124f5d47a79d2297846a58` |

Required repository checks remain `npm run test --workspace @shuddho/web-editor`, `npm run build --workspace @shuddho/web-editor`, relevant browser checks and the unchanged mandatory full PR workflow. The PR's existing dependency delta still selects full CI. Do not substitute local focused results or ancestor CI for the new head's required checks.

## Completion evidence

| Level | Status at source publication |
| --- | --- |
| Implemented | Test-only correction prepared; production helper unchanged |
| Repository-verified | Focused local probes and independent read-only source review complete with no blocker; exact published-head CI remains required |
| Staging-verified | No new operated evidence |
| Production-qualified | No — existing operator, governance, provider and human gates remain |
| Activated | No |

An independent read-only review confirmed exact helper preservation, unchanged real HTTP cases, deterministic body consumption/deadline assertions, cleanup, Node 22 API compatibility and all original local probe outcomes. Reviewed test SHA-256: `0ab31c8207e0b730827a4b86f24e5f5fe24f7b38efc2b53838008d404c180b9d`. This is technical review, not submitted maintainer approval.

Preserve the original failed readiness run and the completed older runs with their own identities. The final head/run, mandatory test counts, review findings and any failures/skips will be recorded in the existing PR and master handoff without advancing source solely to add results.

