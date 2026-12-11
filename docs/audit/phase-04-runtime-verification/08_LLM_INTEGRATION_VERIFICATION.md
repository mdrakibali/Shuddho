# 08 — LLM integration verification

| Check | Evidence | Status |
|---|---|---|
| Disabled provider | GET /api/llm/debug 200, status unavailable, provider deepseek, configured false; W14 /api/check explicit true returned skipped, requested true, attempted/used false and local suggestions. | PASS local disabled behavior. |
| DeepSeek selection/transport | tests/test_deepseek_provider.py runs HTTPX MockTransport, adapter JSON, structured result/status and error path tests. | MOCK VERIFIED as part of 112-case offline suite. [MockTransport L33](../../../tests/test_deepseek_provider.py#L33) |
| Gemma | tests/test_llm_pipeline.py patched SDK and tested function-call preference/validation, truncation and structured output. tests/test_gemma_only_runtime.py config behavior. | MOCK VERIFIED; explicit Gemma adapter retained. [Stub L50](../../../tests/test_llm_pipeline.py#L50) · [Tests L91](../../../tests/test_llm_pipeline.py#L91) |
| Warnings, timeouts and local preservation | Python API module 101 tests passed, existing fake provider/malformed/result and timeout policy cases; corpus offline group 112 passed independently. | MOCK VERIFIED for selected fixture contracts, not real provider latency. [API tests](../../../tests/test_api_app.py) · [Results](13_AUTOMATED_TEST_RESULTS.md) |
| A01 explicit option under global always | Direct check_canonical in isolated Python process, includeLLM=false, SHUDDHO_LLM_ON_CHECK=always, SHUDDHO_ENABLE_LLM=false. Result requested true, disabled, attempted false, used false, 2 local. | Phase 02 A01-এর policy mismatch পুনরুৎপাদিত। Disabled mode-এর কারণে provider call হয়নি। [Decision L542–547](../../../services/api/shuddho_api/app.py#L542) |
| Configured paid/request path | No backend provider credentials loaded, request env isolated. | BLOCKED / outside authorized scope for both adapters; no live provider success claimed. |

Profile B-এর live run-এ approved backend credential, model access ও explicit provider config দরকার। বর্তমান fixtures দিয়ে offline verification করা যায়। Paid requests, নতুন credentials, provider changes ও model quality benchmark এই audit-এর পরিধির বাইরে। [Env matrix](02_ENVIRONMENT_VARIABLE_MATRIX.md) · [Profile B](16_COMPLETE_LOCAL_SETUP_GUIDE.md)
