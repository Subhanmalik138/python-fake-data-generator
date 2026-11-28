"""Tests for schema loading and validation errors."""

import pytest

from fakerlite.schema import SchemaError, load_schema


def test_bare_mapping_is_accepted():
    schema = load_schema({"name": {"type": "name"}})
    assert schema == {"fields": {"name": {"type": "name"}}}


def test_fields_mapping_is_accepted():
    schema = load_schema({"fields": {"n": {"type": "int"}}})
    assert "n" in schema["fields"]


def test_non_object_rejected():
    with pytest.raises(SchemaError):
        load_schema(["not", "a", "schema"])


def test_empty_fields_rejected():
    with pytest.raises(SchemaError):
        load_schema({"fields": {}})


def test_unknown_type_rejected():
    with pytest.raises(SchemaError, match="unknown type"):
        load_schema({"x": {"type": "teleport"}})


def test_missing_type_rejected():
    with pytest.raises(SchemaError):
        load_schema({"x": {"min": 1}})


def test_non_dict_field_spec_rejected():
    with pytest.raises(SchemaError):
        load_schema({"x": "int"})


def test_object_without_fields_rejected():
    with pytest.raises(SchemaError):
        load_schema({"x": {"type": "object"}})


def test_list_without_item_rejected():
    with pytest.raises(SchemaError):
        load_schema({"x": {"type": "list"}})


def test_pick_with_empty_values_rejected():
    with pytest.raises(SchemaError):
        load_schema({"x": {"type": "pick", "values": []}})


def test_const_without_value_rejected():
    with pytest.raises(SchemaError):
        load_schema({"x": {"type": "const"}})


def test_ref_to_unknown_field_rejected():
    with pytest.raises(SchemaError, match="ref"):
        load_schema({"x": {"type": "ref", "field": "nope"}})


def test_ref_to_sibling_accepted():
    load_schema({"a": {"type": "name"}, "b": {"type": "ref", "field": "a"}})


def test_template_unknown_field_rejected():
    with pytest.raises(SchemaError, match="unknown field"):
        load_schema({"x": {"type": "template", "template": "{ghost}"}})


def test_template_sibling_accepted():
    load_schema({"a": {"type": "name"}, "b": {"type": "template", "template": "{a}!"}})


def test_int_min_above_max_rejected():
    with pytest.raises(SchemaError):
        load_schema({"x": {"type": "int", "min": 10, "max": 5}})


def test_bool_probability_out_of_range_rejected():
    with pytest.raises(SchemaError):
        load_schema({"x": {"type": "bool", "p": 1.5}})


def test_bad_date_bound_rejected():
    with pytest.raises(SchemaError):
        load_schema({"x": {"type": "date", "start": "not-a-date"}})


def test_date_start_after_end_rejected():
    with pytest.raises(SchemaError):
        load_schema(
            {"x": {"type": "date", "start": "2025-01-01", "end": "2020-01-01"}}
        )


def test_nested_object_validation_reports_path():
    with pytest.raises(SchemaError, match=r"\$\.outer\.inner"):
        load_schema(
            {
                "outer": {
                    "type": "object",
                    "fields": {"inner": {"type": "bogus"}},
                }
            }
        )
