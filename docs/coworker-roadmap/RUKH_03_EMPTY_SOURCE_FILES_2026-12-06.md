# Package 03 — preserve empty source files

## Task contract

- **Objective:** Preserve a legitimate zero-byte source file, including Python
  `__init__.py`, through private upload, editor save/sync, immutable patch review
  and separate application, and the existing unittest and trusted stdio repository runners.
- **Current reproduced base:** Existing stdio/lifecycle PR #1052 at
  `a1e13d3ef3becfc6313f1f68feb88c19c5e76e99`. The original reproduction used
  Fly head `d5c1cd290a7b2bb302c6e994414e7f4c736dc9ea`.
- **Branch:** `fix/rukh-fly-empty-files-stdio-20261206`; exact published SHA and
  Actions receipts belong in its draft PR. Reuses `python_stdio_v1`; it adds no
  competing functional-test profile.
- **Dependencies:** Existing owned `Document`/`DocumentVersion` objects, project
  links, read-only pinned GitHub imports, manifests, proposal/review/application
  records, private storage, shared budgets and sandbox workers.
- **Interface:** TXT upload size now includes zero. Other document formats still
  require a positive size. No route, database schema, migration, authority,
  runtime-selection field or default capability flag is added.
- **Acceptance:** Retain the SHA-256 of the actual empty bytes, exact ownership
  and version identity, immutable reviews and replay; preserve binary, size,
  file-count and source-integrity rejection; zero discovered tests cannot pass.
- **Reversion:** Reverting these source changes restores the old zero-file
  rejection. No stored version or history is rewritten.

## Reproduction and smallest coherent change

GitHub import and the existing Fly manifest schema already accept zero-byte
files. The subsequent upload schema/client, editor save/sync, patch generator,
sandbox serializer and worker decoder each rejected empty content. A normal
empty package file therefore could not complete the public workflow.

Seven selected backend/worker cases failed on the unchanged production base:
two upload/workspace cases and five actual Python subprocess variants. Two new
frontend cases failed while the existing 282 cases passed. These are the
original failing reports, not invented expectations:

- `/tmp/master-fly-empty-red.xml` and `/tmp/master-fly-empty-red.log` — 7 failed.
- `/tmp/master-fly-empty-frontend-red.log` — 2 failed, 282 passed, zero skips.

The selected current #1052 source was reproduced separately: the same empty
file checks plus the actual API/stdio child cases reported **8 failed, 1 passed,
zero skips** in 5.33 s with the six production files restored to exact
`a1e13d3`. Restoring only this empty-source fix produced **9 passed, zero skips**
in 6.19 s. The passing baseline control is the original nonempty stdio case.
Reports: `/tmp/master-fly-empty-stdio-{red,green}.{xml,log}`.

The change removes only the inconsistent lower-size checks for code/TXT
snapshots. Empty files are stored as empty bytes; no newline, comment or other
placeholder is inserted. Create/update proposals still require a non-null
string and record their operation, path, exact before/after hashes and sizes.
An unchanged empty update still follows the existing no-op rejection.

The server and browser retain their actual size/hash checks. The worker decoder
still rejects negative or boolean declared sizes, size/hash disagreement,
invalid UTF-8, NUL bytes, unsafe paths and excess bytes. Every empty file counts
toward the existing document/workspace file limits; it consumes zero storage
bytes. Owner checks, expiry/revocation, private object paths and separate exact
approval/application remain unchanged.

Narrative document extraction still rejects an empty TXT source with
`empty_document`. This change makes private code snapshots representable; it
does not manufacture readable evidence for a writing/research task. The
existing unittest profile remains an untrusted diagnostic report, including
when its process exits zero. An empty selected test file produces a failed
zero-case report. No test-result qualification or isolated-host claim is made.

## Actual verification on the selected stdio/lifecycle parent

| Check | Result |
| --- | --- |
| Focused API/workspace/actual Python subprocess regressions, including stdio | 9 passed, zero skips, 6.19 s |
| Expanded Fly, stdio, sandbox and upload/parser contracts | 301 passed, zero skips/failures/errors, 102.98 s; all eight required-module gates passed |
| Full web-editor suite | 293 passed, zero skips/failures, 6.18 s |
| Web-editor TypeScript/Vite build | Passed, 2.42 s |
| Earlier independent entry-path verification | 7 Python cases passed, 84 deselected, zero skips; both gates; 37 actual client/React module cases passed, zero skips |
| Earlier independent source review | No blocking finding; ten changed source/test file hashes unchanged during review |

The earlier pre-stdio expanded run passed 224 cases/eight gates and 284 frontend
cases plus a build. These runs overlap and are not a combined test count. The
public upload case checks an empty PUT/owned GET, cross-owner denial, rejection
of a nonempty body for a zero-byte upload, rejection of empty non-TXT formats
and negative sizes, and the unchanged narrative parser error. The workflow
case inspects actual private zero-byte objects after sync and reviewed
create/update application, then verifies replay adds no version or storage
charge.

The additional stdio variant drives the real service admission, worker
supervisor, Python child and completion API. Its program imports an actual
empty `package/__init__.py` and produces the original English and Bangla exact
outputs. The API returns one final verified receipt for the original immutable
cases and workspace; cleanup remains required. The tests substitute namespace
launch locally and are not namespace-isolation evidence.

Exact current expanded command:

```bash
uv run --locked --extra coworker python -m pytest \
  tests/test_coworker.py::test_provider_capacity_settings_fail_closed \
  tests/test_coworker.py::test_document_content_download_is_owner_scoped_and_integrity_checked \
  tests/test_coworker.py::test_owned_documents_tasks_events_and_preferences \
  tests/test_coworker.py::test_abandoned_upload_releases_reservation_once \
  tests/test_coworker.py::test_source_deletion_checks_ownership_and_active_usage \
  tests/test_coworker.py::test_file_parser_limits_and_real_docx_pdf \
  tests/test_sandbox_control_plane.py::test_sandbox_worker_command_is_networkless_minimal_and_fail_closed \
  tests/test_fly_repository_coding.py tests/test_fly_repository_execution.py \
  tests/test_fly_repository_worker.py tests/test_sandbox_admission_locking.py \
  tests/test_fly_stdio_profile.py tests/test_fly_stdio_repository.py \
  -q -rs --tb=short --junitxml=/tmp/master-fly-empty-stdio-contracts.xml
npm run test --workspace=@shuddho/web-editor
npm run build --workspace=@shuddho/web-editor
```

`scripts.mandatory_test_gate` passed against each of the eight collected
modules. The focused command selects the two new coding-module tests, the
parameterized `test_real_python_profile_reports_cases_and_never_passes_zero_tests`
worker case and the parameterized
`test_stdio_real_local_worker_posts_verified_bilingual_result_through_api`
case. Current reports/logs use `/tmp/master-fly-empty-stdio-` with suffixes
`green.{xml,log}`, `contracts.{xml,log}`, `frontend.log`, and `build.log`. Earlier
independent evidence uses `master-empty-file-independent-{python.xml,react.log,source.json}`.
Source changes require the existing mandatory Fly CI group and frontend/build
lanes; published-head outcomes must be read separately.

## Completion and remaining gates

| Level | Status |
| --- | --- |
| Implemented | Empty-source compatibility through the existing private workflow |
| Repository-verified | Named local contracts/build/review passed; published-head CI recorded in the PR |
| Staging-verified | Not claimed; matching approved candidate, owners and workers are absent |
| Production-qualified | No |
| Activated | No |

This compatibility change reuses #1052's existing trusted `python_stdio_v1`
profile and the inherited #1040 worker boundary. It does not change host policy,
seccomp, worker identity, limits, oracle selection or evaluator semantics.
Arbitrary unittest reports remain unverified. The earlier #1052 image pass is
historical parent evidence; it is not an image pass for this new head. Exact
runtime/image and host-policy qualification, matching frozen staging,
independent review and release approvals remain required. No hosted write,
provider invocation, GitHub publication from the product, deployment or
activation occurred.

## Review follow-up: download the exact empty TXT source

Independent review of published #1054 `05b18a14b03a569c7b6d872a15f695b1538e275d`
found one remaining client lower-size check. The Writing document-card Download
control calls `CoworkerClient.downloadSourceDocument`; it rejected a legitimate
zero-byte TXT before issuing the authenticated content request and incorrectly
reported that the file exceeded 8 MB. Upload, editor read and Fly execution
already accepted that same immutable source.

The bounded correction changes only that download guard and its existing client
tests. Zero is accepted for a `.txt` filename with an absent or `txt` kind.
Negative, nonfinite, fractional and over-8-MiB sizes, empty other formats and a
conflicting kind remain rejected before fetching. The owner-authenticated route,
redirect/cache controls, returned-byte size check, download filename and object
URL cleanup are unchanged. No placeholder byte or newline is inserted.

Five real client cases exercise canonical and older TXT metadata, an existing
nonempty PDF, invalid metadata and a nonempty response for an empty source.
Tests use controlled HTTP and DOM observations; they do not claim a browser or
hosted storage run. On unchanged production source the complete frontend suite
reported **3 failures / 295 passes / zero skips**. With the guard corrected it
reported **298 passes / zero failures, cancellations or skips** in 5.85 seconds.
Both `@shuddho/web-editor` and the consuming `@rukh/editor` TypeScript/Vite builds
passed, as did `git diff --check`. Independent read-only source/test review found
no blocking issue. Exact published-head CI and maintainer approval remain
separate; no backend, schema, sandbox, policy, capability or deployment changed.

Reproduce with the locked existing dependencies:

```bash
npm run test --workspace=@shuddho/web-editor
npm run build --workspace=@shuddho/web-editor
npm run build --workspace=@rukh/editor
git diff --check
```
