# Runtime v3 live qualification — 9 November 2026

## Purpose

This qualification closes the gap between synthetic adapter tests and a live Runtime v3 execution. It reuses the existing DeepSeekAgentPlanner, AgentRuntime, AgentWorkflowV3, AgentActivities, DocumentRunner, and server-owned tool contracts. It does not introduce a second production runtime or change production flags.

The live suite is opt-in because it calls the configured DeepSeek model and can incur provider charges.

## What the live suite proves

| Gate | Evidence |
| --- | --- |
| Real model inference | Actual DeepSeek API responses; model identity and provider usage metadata recorded |
| Temporal execution | A real Temporal test server and registered Worker, not a mocked workflow/activity runner |
| Grounded multi-step work | document.create followed by email.draft; the downstream draft must include the completed upstream artifact and its SHA-256 provenance |
| Worker restart | A worker is stopped after the first child draft checkpoint; a replacement worker resumes the same workflow history and must not repeat that draft model call |
| Cancellation | The provider response is received but held before delivery to the planner; the run is cancelled, then the late response is released and must not create a decision or tool invocation |
| Bangla and English | Separate live multi-step tasks; language metadata and Bangla Unicode output are asserted |
| Cost and latency | Provider-reported input/output/total tokens, full-response per-call latency, wall-clock workflow duration, p50/p95, and an estimated cost using the operator-reviewed blended rate |

The evidence file contains run identifiers, state/decision metadata, tool receipt metadata, hashes, model usage, provider-call latency, and wall-clock workflow duration. It does not store API keys, prompts, original source text, raw provider response bodies, or workflow history content. It does include up to 1,600 characters of the generated draft preview so a human reviewer can inspect language quality. The workflow uses Temporal test-server time skipping, so retry timers can be compressed; wall-clock workflow duration is not a production SLA measurement.

## Attempt and usage accounting — 6 December 2026

The recording transport retains one metadata row for every attempted provider request, including transport timeouts, interrupted or oversized response bodies, and cancellation. `status_code` is null when no HTTP response was observed. New rows contain `response_complete`: it is true only after the bounded response body has been fully captured and closed. HTTP 200 with an incomplete body is a failed call in the summary. The original transport/body exception or cancellation still propagates; the recorder does not retry it. Error messages, request URLs, headers and raw bodies are not copied into call metadata.

`token_usage_complete` covers **all attempts**, including failures and retries. Reported token usage from a complete HTTP error response contributes to the total. If any attempt has unknown usage or an incomplete body, `total_tokens` and `estimated_cost_microusd` remain null. A successful retry cannot supply the missing earlier usage. The configured-rate estimate remains distinct from a provider invoice. Failed-attempt latency records elapsed time until failure; successful-attempt latency covers the full provider response and excludes the deliberate response-delivery hold.

The cancellation qualification deliberately holds an already captured response before planner delivery. Cancelling during that hold preserves the observed usage and the completed provider-call measurement; the separate workflow assertions still require that the late response creates no committed decision or tool invocation. Existing records without `response_complete` retain their legacy full-response interpretation. Old artifacts cannot establish the presence or cost of attempts the previous recorder omitted; obtain a separately identified authorized run when new complete attempt evidence is required, and preserve the original artifacts.

The offline regression contract is [P05_RUNTIME_V3_ATTEMPT_ACCOUNTING_2026-12-06.md](P05_RUNTIME_V3_ATTEMPT_ACCOUNTING_2026-12-06.md). Its synthetic checks do not measure provider charges, human quality, operated staging reliability, or pilot readiness.

## Run it

Configure these GitHub repository secrets/variables before dispatching the Runtime v3 live qualification workflow:

- Secret DEEPSEEK_API_KEY: a dedicated, low-limit qualification key.
- Variable DEEPSEEK_MODEL: the exact provider model identifier to qualify; defaults to deepseek-flash only when unset.
- Variable SHUDDHO_AGENT_V3_PLANNER_COST_MICROUSD_PER_1K_TOKENS: a reviewed positive blended effective rate in micro-USD per 1,000 tokens. Zero is rejected because it would make cost evidence misleading.

Then select Actions → Runtime v3 live qualification → Run workflow. The workflow calls DeepSeek for model inference and uses an isolated SQLite database/local object store plus the Temporal test server. It does not connect to Render, production PostgreSQL, Temporal Cloud, S3, Gmail, Calendar, or other external action providers.

The report is uploaded as runtime-v3-live-qualification-<run-id>. Each test adds one row to the JSON evidence file. The JUnit file is uploaded alongside it.

## Multilingual content-quality relationship

The existing curated content-fidelity gate remains authoritative for deterministic multilingual regression: `scripts/coworker_quality_eval.py` runs synthetic English, Bangla, Spanish, and Arabic cases in CI, with exact fact-recall and unsupported-claim contracts. Its live mode requires a reviewed rollout manifest; this Runtime v3 workflow does not bypass that approval requirement. The Runtime v3 tests add real planner-plus-Temporal execution for English and Bangla, while the generated previews remain subject to human review.

## Acceptance criteria

A live run is not qualified unless all of the following are true:

1. Both English and Bangla multi-step cases complete with exactly three planner decisions and exactly two successful tool receipts.
2. The downstream email draft includes the exact upstream artifact handoff identity and a 64-character SHA-256 digest.
3. Bangla output includes Bengali Unicode and both cases report the requested output language.
4. The worker-restart case completes after one worker replacement and records exactly one document-draft model call for the interrupted step.
5. The cancellation case ends in cancelled, with no committed decision or tool invocation after the late provider response is released.
6. Every attempted provider call remains in the report; the live success gate requires zero failed or incomplete calls. Usage must be complete for every attempt, with non-zero token totals, non-zero estimated cost, per-call p50/p95 latency, and wall-clock workflow duration. Missing usage is unmeasured, not zero.
7. A human reviewer marks the English and Bangla output as accepted. Automated language metadata is not a substitute for human quality review.

## Important boundary: Temporal test server versus operated staging

This live suite proves the Runtime v3 workflow against a real Temporal test server and proves worker replacement while that server retains workflow history. It is not evidence that the deployed Render worker or Temporal Cloud namespace is operational.

The Render inspection on 9 November found:

- shuddho-api-staging exists, but its last recorded deployment is stale relative to current main and automatic deployment is disabled.
- shuddho-staging-db is suspended/expired after 31 October 2026.
- No persistent shuddho-worker-staging service is present.
- The production API is a separate service and must not be used for this qualification.

The external staging prerequisites remain tracked in [issue #291](https://github.com/rumman52/Shuddho/issues/291). That issue records the prior owner approval for the 0.5c-512mb background-worker plan at $7/month at the time of approval. It also records that Temporal Cloud credentials, Supabase S3 server credentials, the managed synthetic identity/token, and the worker/database Blueprint alignment must be completed securely in the dashboards.

Do not paste credentials or access tokens into GitHub, commit files, test reports, or chat. Do not enable production flags. Do not run the PA-10 release-freeze procedure as a substitute for this Runtime v3 qualification.

## Current status

- Code foundations: present on main before this qualification branch.
- Live qualification harness: added by this change; pending exact-head CI and an operator-triggered live run.
- Human Bangla/English review: pending.
- Deployed staging API/worker qualification: blocked by the expired staging database and missing persistent worker/Temporal credentials.
- Production activation: not authorized.
