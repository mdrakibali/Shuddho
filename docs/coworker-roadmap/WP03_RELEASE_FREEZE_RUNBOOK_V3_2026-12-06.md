# WP03 PA-10 freeze runbook parity — 6 December 2026

- **Objective:** Make the controlled-staging freeze instructions executable
  against the existing v3 verifier and explicit about its required runtime
  identity, without changing the verifier or operator authority.
- **Base:** `ae31abda84f08293773bb78d9dea4cfad8122def`; isolated branch
  `docs/pa10-freeze-v3-runbook-20261206`.
- **Dependency evidence:** Source already requires runtime-manifest/v3,
  runtime schema 3 and `0073_worker_runtime_identity`; its existing tests
  reject legacy v2 responses and API/worker identity drift. This is separate
  from PR #1031's task/source receipt checks.
- **Files:** `docs/PA10_STAGING_RELEASE_FREEZE.md`, this contract and
  `docs/coworker-roadmap/PROGRESS.md`; no source, schema or test changes.
- **Reproduction:** Parsing the documented prepare invocation with the real
  `build_parser()` exits 2 because it lacks `--expected-build-digest`,
  `--expected-model-provider`, `--expected-model-id` and
  `--expected-task-queue`. The runbook also describes runtime schema v2,
  while the production verifier requires v3. The reproduction performs no
  file read/write through the collector, authentication or network I/O.
- **Change:** Use the module CLI with locked dependencies, supply all existing
  required flags, identify the v3 endpoint, distinguish runtime build digest
  from the immutable build reference, and document current schema/model/queue,
  healthy worker inventory and capability-shape requirements.
- **Acceptance:** Both documented commands parse through the actual parser;
  guarded prepare/verify help succeeds; the existing freeze regression module
  and required-module JUnit gate pass with zero skips. Legacy-response and
  identity-drift rejections remain unchanged.
- **Authority and failure behavior:** Existing guards, scoped protected
  credentials, exact source/build, original-state archive prerequisites,
  approval/budget limits and default-off unrelated capabilities remain.
  A documentation change is not a freeze, provider receipt or permission to
  operate staging. No hosted call, DDL, credential edit, provisioning,
  deployment, paid/model action or production activation is part of this PR.
- **External prerequisites:** Dated Founder/C decisions and approved isolated
  restore destinations; protected runtime credentials; managed synthetic
  owners; authorized persistent worker/model budget; matching deployed
  API/worker/schema identity; original and post-task archive/restore evidence
  and independent review. These remain operator inputs.

## Completion evidence

| Level | Status |
| --- | --- |
| Implemented | Runbook correction only |
| Repository-verified | Pending exact-head CI and independent review; locally, both documented commands and help paths pass, with 138 existing verifier tests and the required-module JUnit gate passing with zero skips |
| Staging-verified | Not established; operator prerequisites remain |
| Production-qualified | No |
| Activated | No |

Final source/tree identity, exact test counts and CI links are recorded on
the draft PR. The next action is independent review of the bounded runbook
change, followed by the separately authorized staging sequence when its
existing prerequisites are available.
