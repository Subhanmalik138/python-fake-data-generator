"""End-to-end CLI tests (run the real entry point in a subprocess)."""

import json
import subprocess
import sys

import pytest

PROJECT_ROOT = __file__.rsplit("/tests/", 1)[0]
EXAMPLES = f"{PROJECT_ROOT}/examples"


def run_cli(*args, **kwargs):
    env = {"PYTHONPATH": f"{PROJECT_ROOT}/src"}
    return subprocess.run(
        [sys.executable, "-m", "fakerlite", *args],
        capture_output=True,
        text=True,
        env=env,
        **kwargs,
    )


def test_generate_jsonl_stdout_is_deterministic():
    args = [
        "generate",
        "--schema", f"{EXAMPLES}/users.schema.json",
        "--count", "3",
        "--seed", "42",
    ]
    first = run_cli(*args)
    second = run_cli(*args)
    assert first.returncode == 0
    assert first.stdout == second.stdout
    records = [json.loads(line) for line in first.stdout.splitlines()]
    assert len(records) == 3
    assert records[0]["email"].startswith(
        f"{records[0]['first_name']}.{records[0]['last_name']}@"
    )


def test_generate_json_format_parses():
    result = run_cli(
        "generate",
        "--schema", f"{EXAMPLES}/orders.schema.json",
        "--count", "2",
        "--seed", "5",
        "--format", "json",
    )
    assert result.returncode == 0
    records = json.loads(result.stdout)
    assert len(records) == 2
    assert records[0]["status"] in (
        "pending", "paid", "shipped", "delivered", "cancelled",
    )


def test_generate_csv_format(tmp_path):
    out = tmp_path / "out.csv"
    result = run_cli(
        "generate",
        "--schema", f"{EXAMPLES}/orders.schema.json",
        "--count", "2",
        "--seed", "5",
        "--format", "csv",
        "--out", str(out),
    )
    assert result.returncode == 0
    header = out.read_text().splitlines()[0]
    assert "customer.name" in header
    assert "items" in header


def test_generate_count_zero_writes_empty_jsonl():
    result = run_cli(
        "generate",
        "--schema", f"{EXAMPLES}/users.schema.json",
        "--count", "0",
        "--seed", "1",
    )
    assert result.returncode == 0
    assert result.stdout == ""


def test_validate_accepts_example_schemas():
    for name in ("users.schema.json", "orders.schema.json"):
        result = run_cli("validate", "--schema", f"{EXAMPLES}/{name}")
        assert result.returncode == 0, result.stderr
        assert "valid schema" in result.stdout


def test_validate_rejects_bad_schema(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"fields": {"x": {"type": "nope"}}}))
    result = run_cli("validate", "--schema", str(bad))
    assert result.returncode == 1
    assert "unknown type" in result.stderr


def test_validate_rejects_malformed_json(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    result = run_cli("validate", "--schema", str(bad))
    assert result.returncode == 1
    assert "not valid JSON" in result.stderr


def test_generate_missing_schema_file_fails():
    result = run_cli("generate", "--schema", "/nonexistent/schema.json")
    assert result.returncode == 1
    assert "cannot read schema file" in result.stderr


def test_types_lists_providers():
    result = run_cli("types")
    assert result.returncode == 0
    for name in ("uuid", "email", "template", "int", "object", "list"):
        assert name in result.stdout


def test_init_writes_example_schema(tmp_path):
    out = tmp_path / "schema.json"
    result = run_cli("init", "--out", str(out))
    assert result.returncode == 0
    data = json.loads(out.read_text())
    assert "email" in data["fields"]


def test_negative_count_rejected():
    result = run_cli(
        "generate",
        "--schema", f"{EXAMPLES}/users.schema.json",
        "--count", "-1",
    )
    assert result.returncode == 2
