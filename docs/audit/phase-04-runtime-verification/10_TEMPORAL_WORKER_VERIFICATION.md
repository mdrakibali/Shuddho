# 10 — Temporal ও worker verification

## যাচাইয়ের পরিধি

Coworker extra থেকে locked temporalio 1.32.0 install হয়েছে। Workflow/test modules import ও collection সফল। **BLOCKED** real client initialization, worker startup, queue poll, activity execution/history/retry/cancel/approval waiting ও replay। temporal/temporalite বা Docker executable এবং অনুমোদিত isolated server পাওয়া যায়নি। [Worker entry L521–553](../../../services/coworker/worker.py#L521) · [Compose L18–21](../../../infra/compose.coworker.yml#L18)

| Evidence | Meaning |
|---|---|
| tests/test_coworker_temporal.py plus tests/test_temporal_history_replay.py collected 42 skips | Explicit SHUDDHO_TEMPORAL_TESTS gate unset. Existing WorkflowEnvironment may obtain server binary; not enabled because no pre-existing approved server. [Opt-in](../../../tests/test_coworker_temporal.py#L10) · [Replay harness L99](../../../tests/test_temporal_history_replay.py#L99) |
| Fake dispatcher / task state fixtures | Outbox error recovery and workflow ID dedup proved in fixture; signed app admission/cancel, occurrence dedupe and buffer tested without server. Separate **MOCK VERIFIED** evidence; persistence through real worker restart untested. [Outbox L588](../../../tests/test_coworker.py#L588) · [Automation L1259](../../../tests/test_automations.py#L1259) |
| Configured role requirements | Temporal address 127.0.0.1:7233, namespace default, task queue shuddho-documents-v1। TLS false isolated local dev-এর জন্য। API ও worker-এর DB revision, object store এবং source identity এক হতে হবে। Local Temporal dev profile-এ credential লাগে না। |

Worker source-এ v1/v2/v3 agent, document/action/schedule workflow registration আছে। Live queue poll যাচাই বাকি। পরবর্তী qualification-এ অনুমোদিত isolated server, exact worker identity ও synthetic task history দরকার, যেখানে start, activity, retry, cancellation ও cleanup থাকবে। Audit কোনো persistent schedule তৈরি করেনি। [Worker L540–553](../../../services/coworker/worker.py#L540) [Setup C](16_COMPLETE_LOCAL_SETUP_GUIDE.md)
