"""Tests for record generation: determinism, nesting, templates, refs."""

from fakerlite.generator import generate, generate_record
from fakerlite.schema import load_schema

SIMPLE = load_schema(
    {
        "fields": {
            "id": {"type": "uuid"},
            "first_name": {"type": "first_name"},
            "last_name": {"type": "last_name"},
            "email": {
                "type": "template",
                "template": "{first_name}.{last_name}@example.com",
            },
            "age": {"type": "int", "min": 18, "max": 65},
        }
    }
)

NESTED = load_schema(
    {
        "fields": {
            "order_id": {"type": "uuid"},
            "customer": {
                "type": "object",
                "fields": {
                    "name": {"type": "name"},
                    "nickname": {"type": "ref", "field": "name"},
                },
            },
            "items": {
                "type": "list",
                "item": {"type": "word"},
                "min": 2,
                "max": 2,
            },
        }
    }
)


def test_record_has_all_fields_in_order():
    record = generate_record(SIMPLE, seed=1)
    assert list(record) == ["id", "first_name", "last_name", "email", "age"]
    assert 18 <= record["age"] <= 65


def test_template_uses_generated_fields():
    record = generate_record(SIMPLE, seed=7)
    expected = f"{record['first_name']}.{record['last_name']}@example.com"
    assert record["email"] == expected


def test_same_seed_same_records():
    a = list(generate(SIMPLE, 5, seed=42))
    b = list(generate(SIMPLE, 5, seed=42))
    assert a == b


def test_different_seed_different_records():
    a = list(generate(SIMPLE, 5, seed=1))
    b = list(generate(SIMPLE, 5, seed=2))
    assert a != b


def test_count_is_exact():
    assert len(list(generate(SIMPLE, 0, seed=1))) == 0
    assert len(list(generate(SIMPLE, 25, seed=1))) == 25


def test_records_are_independent_dicts():
    records = list(generate(SIMPLE, 3, seed=1))
    records[0]["age"] = -1
    assert records[1]["age"] != -1


def test_nested_object_and_ref():
    record = generate_record(NESTED, seed=3)
    assert record["customer"]["nickname"] == record["customer"]["name"]
    assert isinstance(record["customer"]["name"], str)


def test_list_length_within_bounds():
    for seed in range(10):
        record = generate_record(NESTED, seed=seed)
        assert len(record["items"]) == 2


def test_streaming_yields_lazily():
    gen = generate(SIMPLE, 3, seed=1)
    first = next(gen)
    assert isinstance(first, dict)
    assert len(list(gen)) == 2
