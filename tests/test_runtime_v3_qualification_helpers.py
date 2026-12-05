import asyncio
import json
from pathlib import Path

import httpx
import pytest

from scripts.runtime_v3_qualification import (
    MAX_CAPTURE_BYTES,
    RecordingTransport,
    percentile,
    require_live_configuration,
    summarize_model_calls,
    write_evidence,
)


def test_percentile_uses_nearest_rank_and_handles_empty_values():
    assert percentile([], 0.95) is None
    assert percentile([100, 20, 40, 80], 0.50) == 40
    assert percentile([100, 20, 40, 80], 0.95) == 100


def test_model_call_summary_requires_usage_and_calculates_estimated_cost():
    summary = summarize_model_calls(
        [
            {
                "kind": "planner",
                "model": "deepseek-test",
                "status_code": 200,
                "input_tokens": 80,
                "output_tokens": 20,
                "total_tokens": 100,
                "latency_ms": 40,
            },
            {
                "kind": "draft",
                "model": "deepseek-test",
                "status_code": 200,
                "input_tokens": 200,
                "output_tokens": 100,
                "total_tokens": 300,
                "latency_ms": 120,
            },
        ],
        cost_rate_microusd_per_1k_tokens=2000,
    )
    assert summary["model_call_count"] == 2
    assert summary["successful_model_call_count"] == 2
    assert summary["total_tokens"] == 400
    assert summary["p50_latency_ms"] == 40
    assert summary["p95_latency_ms"] == 120
    assert summary["estimated_cost_microusd"] == 800
    assert summary["token_usage_complete"] is True
    assert "not provider invoice" in summary["cost_rate_basis"]


def test_model_call_summary_does_not_turn_missing_usage_into_zero_cost():
    summary = summarize_model_calls(
        [{"kind": "planner", "status_code": 200, "total_tokens": None, "latency_ms": 10}],
        cost_rate_microusd_per_1k_tokens=2000,
    )
    assert summary["token_usage_complete"] is False
    assert summary["total_tokens"] is None
    assert summary["estimated_cost_microusd"] is None


@pytest.mark.parametrize("failed_status", [None, 429, 500])
def test_model_call_summary_requires_usage_from_every_attempt(failed_status):
    summary = summarize_model_calls(
        [
            {"status_code": failed_status, "total_tokens": None, "latency_ms": 40},
            {"status_code": 200, "total_tokens": 100, "latency_ms": 10},
        ],
        cost_rate_microusd_per_1k_tokens=2000,
    )
    assert summary["model_call_count"] == 2
    assert summary["successful_model_call_count"] == 1
    assert summary["failed_model_call_count"] == 1
    assert summary["p50_latency_ms"] == 10
    assert summary["p95_latency_ms"] == 40
    assert summary["token_usage_complete"] is False
    assert summary["total_tokens"] is None
    assert summary["estimated_cost_microusd"] is None


def test_model_call_summary_includes_known_usage_from_failed_http_attempts():
    summary = summarize_model_calls(
        [
            {"status_code": 500, "response_complete": True, "total_tokens": 20},
            {"status_code": 200, "response_complete": True, "total_tokens": 100},
        ],
        cost_rate_microusd_per_1k_tokens=2000,
    )
    assert summary["failed_model_call_count"] == 1
    assert summary["token_usage_complete"] is True
    assert summary["total_tokens"] == 120
    assert summary["estimated_cost_microusd"] == 240


def test_model_call_summary_rejects_partial_200_response_as_complete_success():
    summary = summarize_model_calls(
        [
            {"status_code": 200, "response_complete": False, "total_tokens": 20},
            {"status_code": 200, "response_complete": True, "total_tokens": 100},
        ],
        cost_rate_microusd_per_1k_tokens=2000,
    )
    assert summary["successful_model_call_count"] == 1
    assert summary["failed_model_call_count"] == 1
    assert summary["token_usage_complete"] is False
    assert summary["total_tokens"] is None
    assert summary["estimated_cost_microusd"] is None
    assert summary["provider_calls"][0]["response_complete"] is False


def test_recording_transport_retains_timeout_when_a_retry_succeeds():
    async def scenario():
        attempts = 0
        timeout = httpx.ReadTimeout("PRIVATE_EXCEPTION_DETAIL")

        async def respond(request):
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise timeout
            return httpx.Response(
                200,
                json={
                    "choices": [{"message": {"content": "PRIVATE_RESPONSE_TEXT"}}],
                    "usage": {"prompt_tokens": 80, "completion_tokens": 20, "total_tokens": 100},
                },
                request=request,
            )

        transport = RecordingTransport(
            model="deepseek-test", inner_transport=httpx.MockTransport(respond),
        )
        try:
            async with httpx.AsyncClient(transport=transport) as client:
                with transport.measure_as("planner"):
                    with pytest.raises(httpx.ReadTimeout) as caught:
                        await client.post(
                            "https://private.invalid/PRIVATE_DESTINATION",
                            headers={"Authorization": "Bearer PRIVATE_CREDENTIAL"},
                            json={"prompt": "PRIVATE_PROMPT_TEXT"},
                        )
                    assert caught.value is timeout
                    response = await client.post("https://private.invalid/PRIVATE_DESTINATION")
                    assert response.status_code == 200
            assert attempts == 2
            assert len(transport.records) == 2
            first, second = transport.records
            assert first["kind"] == second["kind"] == "planner"
            assert first["status_code"] is None
            assert first["response_complete"] is False
            assert first["total_tokens"] is None
            assert type(first["latency_ms"]) is int and first["latency_ms"] >= 0
            assert second["response_complete"] is True
            summary = summarize_model_calls(transport.records, 2000)
            assert summary["model_call_count"] == 2
            assert summary["successful_model_call_count"] == 1
            assert summary["failed_model_call_count"] == 1
            assert summary["token_usage_complete"] is False
            assert summary["total_tokens"] is None
            assert summary["estimated_cost_microusd"] is None
            assert "PRIVATE_" not in json.dumps(transport.records)
            assert "private.invalid" not in json.dumps(summary)
        finally:
            await transport.close()

    asyncio.run(scenario())


def test_recording_transport_preserves_reported_usage_on_http_error():
    async def scenario():
        body = {
            "error": {"message": "PRIVATE_ERROR_BODY"},
            "usage": {"prompt_tokens": 12, "completion_tokens": 7, "total_tokens": 19},
        }

        async def respond(request):
            return httpx.Response(500, json=body, headers={"retry-after": "2"}, request=request)

        transport = RecordingTransport(
            model="deepseek-test", inner_transport=httpx.MockTransport(respond),
        )
        try:
            async with httpx.AsyncClient(transport=transport) as client:
                response = await client.post("https://private.invalid/PRIVATE_DESTINATION")
            assert response.status_code == 500
            assert response.json() == body
            assert response.headers["retry-after"] == "2"
            assert len(transport.records) == 1
            record = transport.records[0]
            assert record["response_complete"] is True
            assert record["input_tokens"] == 12
            assert record["output_tokens"] == 7
            assert record["total_tokens"] == 19
            summary = summarize_model_calls(transport.records, 2000)
            assert summary["successful_model_call_count"] == 0
            assert summary["failed_model_call_count"] == 1
            assert summary["token_usage_complete"] is True
            assert summary["total_tokens"] == 19
            assert summary["estimated_cost_microusd"] == 38
            assert "PRIVATE_" not in json.dumps(transport.records)
            assert "private.invalid" not in json.dumps(summary)
        finally:
            await transport.close()

    asyncio.run(scenario())


@pytest.mark.parametrize("body", [
    pytest.param(b"[" * 10_000 + b"0" + b"]" * 10_000, id="deeply-nested"),
    pytest.param(b'{"usage":{"total_tokens":' + b"1" * 10_000 + b"}}", id="oversized-integer"),
])
def test_recording_transport_returns_unparseable_error_body_with_unknown_usage(body):
    async def scenario():
        async def respond(request):
            return httpx.Response(500, content=body, request=request)

        transport = RecordingTransport(
            model="deepseek-test", inner_transport=httpx.MockTransport(respond),
        )
        try:
            async with httpx.AsyncClient(transport=transport) as client:
                response = await client.post("https://private.invalid/completion")
            assert response.status_code == 500
            assert response.content == body
            assert len(transport.records) == 1
            summary = summarize_model_calls(transport.records, 2000)
            assert summary["failed_model_call_count"] == 1
            assert summary["token_usage_complete"] is False
            assert summary["estimated_cost_microusd"] is None
        finally:
            await transport.close()

    asyncio.run(scenario())


@pytest.mark.parametrize("status", [200, 503])
@pytest.mark.parametrize("failure", ["read_error", "oversized", "cancelled"])
def test_recording_transport_retains_incomplete_bodies_and_closes_responses(status, failure):
    async def scenario():
        error = (
            asyncio.CancelledError("PRIVATE_CANCELLATION_DETAIL")
            if failure == "cancelled" else httpx.ReadError("PRIVATE_READ_ERROR_DETAIL")
        )

        class InterruptedBody(httpx.AsyncByteStream):
            closed = False

            async def __aiter__(self):
                yield b'{"private":"PRIVATE_BODY_TEXT","usage":'
                if failure == "oversized":
                    yield b"x" * MAX_CAPTURE_BYTES
                else:
                    raise error

            async def aclose(self):
                self.closed = True

        stream = InterruptedBody()

        async def respond(request):
            return httpx.Response(status, stream=stream, request=request)

        transport = RecordingTransport(
            model="deepseek-test", inner_transport=httpx.MockTransport(respond),
        )
        expected = RuntimeError if failure == "oversized" else type(error)
        try:
            async with httpx.AsyncClient(transport=transport) as client:
                with pytest.raises(expected) as caught:
                    await client.post("https://private.invalid/PRIVATE_DESTINATION")
            if failure != "oversized":
                assert caught.value is error
            assert stream.closed is True
            assert len(transport.records) == 1
            record = transport.records[0]
            assert record["status_code"] == status
            assert record["response_complete"] is False
            assert record["input_tokens"] is None
            assert record["output_tokens"] is None
            assert record["total_tokens"] is None
            assert type(record["latency_ms"]) is int and record["latency_ms"] >= 0
            summary = summarize_model_calls(transport.records, 2000)
            assert summary["model_call_count"] == 1
            assert summary["successful_model_call_count"] == 0
            assert summary["failed_model_call_count"] == 1
            assert summary["token_usage_complete"] is False
            assert summary["estimated_cost_microusd"] is None
            assert "PRIVATE_" not in json.dumps(transport.records)
            assert "private.invalid" not in json.dumps(summary)
        finally:
            await transport.close()

    asyncio.run(scenario())


def test_recording_transport_retains_cancellation_before_response():
    async def scenario():
        cancellation = asyncio.CancelledError("PRIVATE_CANCELLATION_DETAIL")

        async def respond(request):
            raise cancellation

        transport = RecordingTransport(
            model="deepseek-test", inner_transport=httpx.MockTransport(respond),
        )
        try:
            async with httpx.AsyncClient(transport=transport) as client:
                with pytest.raises(asyncio.CancelledError) as caught:
                    await client.post("https://private.invalid/PRIVATE_DESTINATION")
            assert caught.value is cancellation
            assert len(transport.records) == 1
            assert transport.records[0]["status_code"] is None
            assert transport.records[0]["response_complete"] is False
            summary = summarize_model_calls(transport.records, 2000)
            assert summary["failed_model_call_count"] == 1
            assert summary["estimated_cost_microusd"] is None
            assert "PRIVATE_" not in json.dumps(transport.records)
        finally:
            await transport.close()

    asyncio.run(scenario())


def test_recording_transport_keeps_captured_usage_during_cancelled_response_hold():
    async def scenario():
        async def respond(request):
            return httpx.Response(
                200,
                json={"usage": {"prompt_tokens": 12, "completion_tokens": 7, "total_tokens": 19}},
                request=request,
            )

        transport = RecordingTransport(
            model="deepseek-test", inner_transport=httpx.MockTransport(respond),
            hold_first_successful_response=True,
        )
        try:
            async with httpx.AsyncClient(transport=transport) as client:
                pending = asyncio.create_task(client.post("https://private.invalid/completion"))
                try:
                    await asyncio.wait_for(transport.response_ready.wait(), timeout=2)
                    pending.cancel()
                    with pytest.raises(asyncio.CancelledError):
                        await pending
                finally:
                    transport.release_response.set()
                    if not pending.done():
                        pending.cancel()
                        with pytest.raises(asyncio.CancelledError):
                            await pending
            assert len(transport.records) == 1
            assert transport.records[0]["response_complete"] is True
            summary = summarize_model_calls(transport.records, 2000)
            assert summary["model_call_count"] == 1
            assert summary["successful_model_call_count"] == 1
            assert summary["failed_model_call_count"] == 0
            assert summary["token_usage_complete"] is True
            assert summary["total_tokens"] == 19
            assert summary["estimated_cost_microusd"] == 38
        finally:
            await transport.close()

    asyncio.run(scenario())


def test_live_configuration_fails_closed_without_secret_sha_or_reviewed_rate():
    base = {
        "DEEPSEEK_API_KEY": "test-only-secret",
        "DEEPSEEK_MODEL": "deepseek-test",
        "GITHUB_SHA": "a" * 40,
        "SHUDDHO_AGENT_V3_PLANNER_COST_MICROUSD_PER_1K_TOKENS": "2000",
    }
    config = require_live_configuration(base)
    assert config["model"] == "deepseek-test"
    assert config["source_revision"] == "a" * 40
    assert config["cost_rate_microusd_per_1k_tokens"] == 2000
    assert config["api_key"] == "test-only-secret"

    for changes in (
        {"DEEPSEEK_API_KEY": ""},
        {"GITHUB_SHA": "short"},
        {"SHUDDHO_AGENT_V3_PLANNER_COST_MICROUSD_PER_1K_TOKENS": "0"},
        {"SHUDDHO_AGENT_V3_PLANNER_COST_MICROUSD_PER_1K_TOKENS": "unknown"},
    ):
        with pytest.raises(ValueError):
            require_live_configuration(base | changes)


def test_recording_transport_keeps_only_usage_metadata_not_model_text():
    async def scenario():
        private_output = "PRIVATE_SYNTHETIC_MODEL_OUTPUT"

        async def respond(request):
            return httpx.Response(
                200,
                json={
                    "choices": [{"message": {"content": private_output}}],
                    "usage": {
                        "prompt_tokens": 12,
                        "completion_tokens": 7,
                        "total_tokens": 19,
                        "prompt_cache_hit_tokens": 2,
                    },
                },
                request=request,
            )

        transport = RecordingTransport(
            model="deepseek-test",
            inner_transport=httpx.MockTransport(respond),
        )
        try:
            async with httpx.AsyncClient(transport=transport) as client:
                with transport.measure_as("planner"):
                    response = await client.post(
                        "https://api.deepseek.com/chat/completions",
                        json={"model": "deepseek-test"},
                    )
                assert response.status_code == 200
                assert private_output in response.text
            encoded = json.dumps(transport.records)
            assert private_output not in encoded
            assert len(transport.records) == 1
            record = transport.records[0]
            assert record["kind"] == "planner"
            assert record["model"] == "deepseek-test"
            assert record["input_tokens"] == 12
            assert record["output_tokens"] == 7
            assert record["total_tokens"] == 19
            assert record["cached_input_tokens"] == 2
        finally:
            await transport.close()

    asyncio.run(scenario())


def test_write_evidence_appends_versioned_rows_without_credentials(tmp_path):
    path = tmp_path / "evidence" / "runtime-v3.json"
    write_evidence(path, {"case_id": "en-multistep", "source_revision": "a" * 40})
    write_evidence(path, {"case_id": "bn-multistep", "source_revision": "b" * 40})
    rows = json.loads(path.read_text(encoding="utf-8"))
    assert len(rows) == 2
    assert all(row["schema_version"] == 1 for row in rows)
    assert [row["case_id"] for row in rows] == ["en-multistep", "bn-multistep"]
    assert "api_key" not in json.dumps(rows).lower()


def test_live_temporal_module_is_syntactically_valid():
    path = Path(__file__).with_name("test_runtime_v3_live_qualification.py")
    compile(path.read_text(encoding="utf-8"), str(path), "exec")
