"""Tests for the JSON / JSONL / CSV writers."""

import csv
import io
import json

import pytest

from fakerlite.formats import csv_fieldnames, write_records
from fakerlite.schema import load_schema

RECORDS = [
    {"id": 1, "name": "Aisha Khan", "tags": ["a", "b"]},
    {"id": 2, "name": "Liam Smith", "tags": ["c"]},
]

SCHEMA = load_schema(
    {
        "fields": {
            "id": {"type": "int"},
            "name": {"type": "name"},
            "tags": {"type": "list", "item": {"type": "word"}},
        }
    }
)


def test_json_is_valid_array():
    out = io.StringIO()
    write_records(iter(RECORDS), out, "json")
    parsed = json.loads(out.getvalue())
    assert parsed == RECORDS


def test_json_empty_is_empty_array():
    out = io.StringIO()
    write_records(iter([]), out, "json")
    assert json.loads(out.getvalue()) == []


def test_jsonl_one_object_per_line():
    out = io.StringIO()
    write_records(iter(RECORDS), out, "jsonl")
    lines = out.getvalue().splitlines()
    assert len(lines) == 2
    assert [json.loads(line) for line in lines] == RECORDS


def test_csv_header_and_rows_with_schema_fieldnames():
    out = io.StringIO()
    write_records(iter(RECORDS), out, "csv", csv_fieldnames(SCHEMA))
    rows = list(csv.reader(io.StringIO(out.getvalue())))
    assert rows[0] == ["id", "name", "tags"]
    assert rows[1] == ["1", "Aisha Khan", "a;b"]
    assert rows[2] == ["2", "Liam Smith", "c"]


def test_csv_without_fieldnames_discovers_columns():
    out = io.StringIO()
    write_records(iter(RECORDS), out, "csv")
    rows = list(csv.reader(io.StringIO(out.getvalue())))
    assert rows[0] == ["id", "name", "tags"]


def test_csv_flattens_nested_objects():
    records = [{"a": {"b": {"c": 1}, "d": 2}, "e": 3}]
    out = io.StringIO()
    write_records(iter(records), out, "csv")
    rows = list(csv.DictReader(io.StringIO(out.getvalue())))
    assert rows[0] == {"a.b.c": "1", "a.d": "2", "e": "3"}


def test_csv_fieldnames_dot_flatten_nested_schema():
    schema = load_schema(
        {
            "fields": {
                "id": {"type": "int"},
                "addr": {
                    "type": "object",
                    "fields": {"city": {"type": "city"}, "zip": {"type": "int"}},
                },
            }
        }
    )
    assert csv_fieldnames(schema) == ["id", "addr.city", "addr.zip"]


def test_unknown_format_rejected():
    with pytest.raises(ValueError, match="unknown format"):
        write_records(iter([]), io.StringIO(), "yaml")
