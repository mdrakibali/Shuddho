import json
import sys
from contextlib import nullcontext
from types import SimpleNamespace

import pytest

from scripts import day8_fk_plan_evidence as evidence
from scripts.day8_fk_plan_evidence import FINDINGS, collect, connection_parameters, summarize_plan


@pytest.mark.parametrize("url", [
    "postgresql+psycopg://u:p@db.supabase.co/staging_test",
    "postgresql+psycopg://u:p@localhost/postgres",
    "postgresql+psycopg://u:p@localhost/production",
    "postgresql+psycopg://u:p@localhost/staging_test?host=db.supabase.co",
    "postgresql+psycopg://u:p@localhost/staging_test?hostaddr=10.0.0.1",
    "postgresql+psycopg://u:p@localhost/staging_test?service=remote",
    "postgresql+psycopg://u:p@localhost/staging_test?options=-c%20transaction_read_only=off",
    "postgresql+psycopg://u:p@127.0.0.2/staging_test",
    "sqlite:///staging_test",
    "postgresql+psycopg://u:p@localhost:0/staging_test",
    "postgresql+psycopg://u:p@localhost:/staging_test",
    "postgresql+psycopg://u:p@[::1]:/staging_test",
    "postgresql+psycopg://u:p@local\thost:5432/staging_test",
    "postgresql+psycopg://u:p@localhost:5432/staging_\ntest",
    "postgresql+psycopg://u:p@localhost:54\r32/staging_test",
    " postgresql+psycopg://u:p@localhost/staging_test",
    "postgresql+psycopg://u%00:p@localhost/staging_test",
    "postgresql+psycopg://u:p%00@localhost/staging_test",
])
def test_reject_unsafe_connections(url):
    with pytest.raises(ValueError, match="disposable loopback"):
        connection_parameters(url)


def test_loopback_address_and_database_are_explicit():
    params = connection_parameters("postgresql+psycopg://u:p@localhost:5432/shuddho_coworker_test")
    assert params["hostaddr"] == "127.0.0.1"
    assert params["host"] == "127.0.0.1"
    assert params["dbname"] == "shuddho_coworker_test"
    assert params["port"] == 5432
    assert params["connect_timeout"] == 5
    assert "statement_timeout" in params["options"]


@pytest.mark.parametrize("host,port,expected_host,expected_port", [
    ("localhost", "", "127.0.0.1", 5432),
    ("127.0.0.1", ":15432", "127.0.0.1", 15432),
    ("[::1]", "", "::1", 5432),
    ("[::1]", ":15432", "::1", 15432),
])
def test_valid_disposable_target_preserves_port_and_encoded_credentials(host, port, expected_host, expected_port):
    params = connection_parameters(f"postgresql+psycopg://u:p%40%20x@{host}{port}/staging_test")
    assert params["host"] == params["hostaddr"] == expected_host
    assert params["port"] == expected_port
    assert params["password"] == "p@ x"


def test_advisor_inventory_is_exactly_32_unique_named_constraints():
    assert len(FINDINGS) == len(set(FINDINGS)) == 32
    assert ("cw_tasks", "cw_tasks_workspace_id_fkey") in FINDINGS
    assert ("cw_conversation_messages", "cw_conversation_messages_conversation_id_owner_id_fkey") in FINDINGS


def test_measured_plan_is_reduced_to_non_sensitive_metrics():
    raw = [{"Planning Time": 0.2, "Execution Time": 0.3, "Plan": {
        "Node Type": "Bitmap Heap Scan", "Actual Rows": 5, "Actual Loops": 1,
        "Shared Hit Blocks": 2, "Shared Read Blocks": 0,
        "Filter": "owner_id = 'synthetic-private-marker'",
        "Plans": [{"Node Type": "Bitmap Index Scan", "Index Cond": "synthetic-private-marker"}],
    }}]
    result = summarize_plan(raw)
    assert result == {
        "execution_ms": 0.3, "planning_ms": 0.2, "actual_rows": 5,
        "shared_hit_blocks": 2, "shared_read_blocks": 0,
        "node_types": ["Bitmap Heap Scan", "Bitmap Index Scan"],
    }
    assert "synthetic-private-marker" not in str(result)


@pytest.mark.parametrize("bad", [None, [], [{}], [{"Plan": {}}], [{"Plan": {"Node Type": "Seq Scan"}, "Execution Time": float("nan")} ]])
def test_missing_or_invalid_measurement_is_not_zero(bad):
    with pytest.raises(ValueError, match="EXPLAIN"):
        summarize_plan(bad)


@pytest.fixture
def fake_fk_database(monkeypatch):
    """Stub only the driver boundary; no database or external calls."""
    def configure(version, revisions):
        probes = []

        class Database:
            def execute(self, statement, params=None):
                if statement.startswith("SET TRANSACTION"):
                    return None
                if statement == "SHOW server_version_num":
                    return SimpleNamespace(fetchone=lambda: (version,))
                if statement.startswith("SELECT version_num FROM "):
                    return SimpleNamespace(fetchall=lambda: [(r,) for r in revisions])
                probes.append(params)
                return SimpleNamespace(fetchone=lambda: None)

            def transaction(self):
                return nullcontext()

        monkeypatch.setitem(sys.modules, "psycopg", SimpleNamespace(
            connect=lambda **params: nullcontext(Database()),
            sql=SimpleNamespace(), Error=type("DriverError", (Exception,), {}),
        ))
        return probes

    return configure


@pytest.mark.parametrize("version,revisions", [
    ("170011", ["0070"]),
    ("180001", ["0072_merge_0071_heads"]),
    ("170011", []),
    ("170011", ["0071", "0073_worker_runtime_identity"]),
    ("160011", ["0073_worker_runtime_identity"]),
    ("190001", ["0073_worker_runtime_identity"]),
    ("unknown", ["0073_worker_runtime_identity"]),
])
def test_collect_rejects_wrong_database_identity_before_fk_probes(fake_fk_database, version, revisions):
    probes = fake_fk_database(version, revisions)
    with pytest.raises(ValueError, match="PostgreSQL 17 or 18|0073_worker_runtime_identity"):
        collect("postgresql+psycopg://u:p@localhost/staging_test")
    assert probes == []


@pytest.mark.parametrize("version", ["170011", "180001"])
def test_collect_accepts_supported_database_identity(fake_fk_database, version):
    probes = fake_fk_database(version, ["0073_worker_runtime_identity"])
    report = collect("postgresql+psycopg://u:p@localhost/staging_test")
    assert report["postgres_version_num"] == version
    assert report["schema_revisions"] == ["0073_worker_runtime_identity"]
    assert len(probes) == report["finding_count"] == 32
    assert report["measured_count"] == 0
    assert report["index_changes_authorized"] is False


class TaskContextDatabase:
    def __init__(self, sample=("private-owner", "private-workspace", "private-run"), rows=(1, 1, 1)):
        self.sample = sample
        self.rows = iter(rows)
        self.calls = []

    def execute(self, statement, params=None):
        self.calls.append((statement, params))
        if len(self.calls) == 1:
            return SimpleNamespace(fetchone=lambda: self.sample)
        count = next(self.rows)
        return SimpleNamespace(fetchone=lambda: ([{
            "Planning Time": 0.1, "Execution Time": 0.3,
            "Plan": {"Node Type": "Limit", "Actual Rows": count, "Actual Loops": 1,
                     "Shared Hit Blocks": 2, "Shared Read Blocks": 0,
                     "Filter": "private-owner private-workspace private-run"},
        }],))


def test_task_context_repeats_real_query_and_redacts_bindings():
    db = TaskContextDatabase()
    report = evidence.measure_task_context(db)
    assert report["status"] == "measured"
    assert report["query_id"] == "task_context_prior_tasks_v1"
    assert report["repeat_count"] == len(report["measurements"]) == 3
    assert all(row["actual_rows"] == 1 for row in report["measurements"])
    assert len(db.calls) == 4
    for statement, params in db.calls[1:]:
        assert "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)" in statement
        assert "owner_id = %s AND workspace_id = %s" in statement
        assert "agent_run_id IS NULL OR agent_run_id <> %s" in statement
        assert "state IN ('completed', 'needs_input')" in statement
        assert "ORDER BY updated_at DESC LIMIT 12" in statement
        assert params == db.sample
    assert not any(value in json.dumps(report) for value in db.sample)


def test_task_context_no_sample_is_unavailable_not_zero():
    db = TaskContextDatabase(sample=None)
    report = evidence.measure_task_context(db)
    assert report["status"] == "unavailable_no_run_context"
    assert report["repeat_count"] == 0
    assert "measurements" not in report
    assert len(db.calls) == 1


def test_task_context_measured_zero_is_valid():
    report = evidence.measure_task_context(TaskContextDatabase(rows=(0, 0, 0)))
    assert report["status"] == "measured"
    assert [row["actual_rows"] for row in report["measurements"]] == [0, 0, 0]


@pytest.mark.parametrize("rows", [(1, 2, 1), (13, 13, 13), (0.5, 0.5, 0.5)])
def test_task_context_rejects_inconsistent_or_impossible_row_counts(rows):
    with pytest.raises(ValueError, match="task context row counts"):
        evidence.measure_task_context(TaskContextDatabase(rows=rows))


@pytest.mark.parametrize("status,expected", [("measured", 0), ("unavailable_no_run_context", 2),
                                             ("unavailable_query_error", 2)])
def test_cli_requires_requested_application_probe(monkeypatch, capsys, status, expected):
    def collect_stub(url, *, application_workload=False):
        assert url == "synthetic-test-url"
        assert application_workload is True
        return {"finding_count": 32, "measured_count": 32,
                "task_context_workload": {"status": status}}

    monkeypatch.setenv("SHUDDHO_TEST_POSTGRES_URL", "synthetic-test-url")
    monkeypatch.setattr(evidence, "collect", collect_stub)
    monkeypatch.setattr(sys, "argv", ["day8_fk_plan_evidence", "--disposable-confirmed",
                                      "--application-workload"])
    assert evidence.main() == expected
    assert json.loads(capsys.readouterr().out)["task_context_workload"]["status"] == status
