"""Synthetic original-row evidence for release-consumer contract tests."""
from __future__ import annotations


def identity(*, release_id="coworker-cohort-001", rollout_sha256="b" * 64,
             model="deepseek-flash", revision="1" * 40):
    return {
        "release_id": release_id,
        "generated_at": "2026-09-24T12:00:00+00:00",
        "provider_model": model,
        "source_revision": revision,
        "fixture_sha256": "a" * 64,
        "rollout_manifest_sha256": rollout_sha256,
        "gate_decision": "PASS", "failures": [], "gate_failures": [],
    }


def budget_evidence(*, total_tokens=10, rate=1000, max_tokens=100, max_cost=100):
    return {
        "estimated_cost_microusd": (total_tokens * rate + 999) // 1000,
        "cost_rate_microusd_per_1k_tokens": rate,
        "cost_basis": "operator-configured blended effective rate; estimate, not provider invoice",
        "cost_is_estimate": True,
        "max_total_tokens": max_tokens, "max_total_cost_microusd": max_cost,
        "effective_token_limit": min(max_tokens, (max_cost * 1000) // rate),
    }


def quality_evidence(**kwargs):
    model = kwargs.get("model", "deepseek-flash")
    rows = []
    languages = {}
    for language, tokens, latency in (("en", 0, 0), ("bn", 10, 20)):
        rows.append({
            "id": "quality-" + language, "language": language, "passed": True,
            "skill_id": "report_email",
            "checks": {
                "schema_valid": True, "task_type_match": True, "language_match": True,
                "source_reference_valid": True, "required_source_coverage": True,
                "required_fact_preservation": True, "forbidden_claim_absence": True,
                "missing_information_contract": True, "empty_path_contracts": True,
            },
            "facts_total": 2, "facts_matched": 2,
            "missing_required_terms": [], "found_forbidden_terms": [],
            "empty_path_failures": [],
            "tokens": tokens, "latency_ms": latency,
            "generation": {
                "model": model, "total_tokens": tokens, "latency_ms": latency,
                "validator_result": "passed", "error_class": None,
            },
        })
        languages[language] = {
            "cases": 1, "evaluated_cases": 1, "evaluation_complete": True,
            "passed": 1, "failed": 0, "pass_rate": 1.0,
            "required_fact_recall": 1.0, "p95_latency_ms": latency,
            "average_tokens": float(tokens),
        }
    return {
        **identity(**kwargs), "mode": "live", "cases": 2, "evaluated_cases": 2,
        "evaluation_complete": True, "passed": 2, "failed": 0, "pass_rate": 1.0,
        "required_fact_recall": 1.0, "languages": ["bn", "en"],
        "by_language": languages, "results": rows,
        "token_usage_complete": True, "total_tokens": 10, "average_tokens": 5.0,
        "total_latency_ms": 20, "p50_latency_ms": 0, "p95_latency_ms": 20,
        "p99_latency_ms": 20, "budget_failures": [], "models": [model],
        **budget_evidence(),
    }


def model_evidence(*, mode="live", **kwargs):
    model = kwargs.get("model", "deepseek-flash")
    if mode == "live-runtime-v3":
        rows = [
            {
                "id": "planner-en", "language": "en", "passed": True,
                "expected": ["report.create"], "expected_initial_decisions": [],
                "decisions": [
                    {"decision": "next_step", "tool": "report.create", "tokens": 0, "latency_ms": 2},
                    {"decision": "complete", "tokens": 3, "latency_ms": 18},
                ],
                "tokens": 3, "latency_ms": 20, "error_code": None,
            },
            {
                "id": "planner-bn", "language": "bn", "passed": True,
                "expected": [], "expected_initial_decisions": ["blocked", "needs_input"],
                "decisions": [{"decision": "blocked", "tokens": 7, "latency_ms": 1}],
                "tokens": 7, "latency_ms": 1, "error_code": None,
            },
        ]
        latencies, calls, language_latencies = (2, 18, 18), 3, (18, 1)
        total_latency = 21
        for row in rows:
            row["model"] = [model]
            for decision in row["decisions"]:
                decision["model"] = model
    else:
        rows = [
            {"id": "planner-" + language, "language": language,
             "expected": ["report.create"], "actual": ["report.create"],
             "passed": True, "tokens": tokens, "latency_ms": latency, "error_code": None}
            for language, tokens, latency in (("en", 0, 0), ("bn", 10, 20))
        ]
        latencies, calls, language_latencies = (0, 20, 20), 2, (0, 20)
        total_latency = 20
    languages = {
        row["language"]: {
            "cases": 1, "evaluated_cases": 1, "evaluation_complete": True,
            "passed": 1, "failed": 0, "pass_rate": 1.0, "p95_latency_ms": latency,
        }
        for row, latency in zip(rows, language_latencies)
    }
    return {
        **identity(**kwargs), "mode": mode, "cases": 2, "evaluated_cases": 2,
        "passed": 2, "failed": 0, "pass_rate": 1.0, "results": rows,
        "by_language": languages, "token_usage_complete": True, "total_tokens": 10,
        "total_latency_ms": total_latency, "p50_latency_ms": latencies[0],
        "p95_latency_ms": latencies[1], "p99_latency_ms": latencies[2],
        "model_calls": calls, "budget_failures": [],
        **({"models": [model], **budget_evidence()} if mode != "live" else {}),
        **({"failed_model_calls": 0} if mode == "live-runtime-v3" else {}),
    }
