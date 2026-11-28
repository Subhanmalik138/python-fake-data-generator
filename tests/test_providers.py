"""Tests for the leaf providers: shapes, bounds and determinism."""

import random
import re

import pytest

from fakerlite.providers import PROVIDERS

UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
IPV4_RE = re.compile(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def run(provider, spec=None, seed=1, ctx=None):
    return PROVIDERS[provider](random.Random(seed), spec or {}, ctx or {})


@pytest.mark.parametrize("provider", sorted(PROVIDERS))
def test_every_provider_returns_something(provider):
    spec = {}
    if provider == "pick":
        spec = {"values": ["a", "b"]}
    elif provider == "const":
        spec = {"value": 7}
    elif provider == "ref":
        spec = {"field": "x"}
        value = run(provider, spec, ctx={"x": "copied"})
        assert value == "copied"
        return
    elif provider == "template":
        spec = {"template": "hi {x}"}
        value = run(provider, spec, ctx={"x": "there"})
        assert value == "hi there"
        return
    value = run(provider, spec)
    assert value is not None


def test_int_respects_bounds():
    for seed in range(20):
        value = run("int", {"min": 5, "max": 10}, seed=seed)
        assert 5 <= value <= 10


def test_float_respects_bounds_and_rounding():
    for seed in range(20):
        value = run("float", {"min": 1.5, "max": 2.5, "round": 2}, seed=seed)
        assert 1.5 <= value <= 2.5
        assert value == round(value, 2)


def test_bool_probability_edges():
    assert run("bool", {"p": 0}) is False
    assert run("bool", {"p": 1}) is True


def test_uuid_shape():
    assert UUID_RE.match(run("uuid"))


def test_hex_length():
    value = run("hex", {"length": 12})
    assert len(value) == 12
    assert re.fullmatch(r"[0-9a-f]{12}", value)


def test_ipv4_shape_and_octets():
    value = run("ipv4")
    assert IPV4_RE.match(value)
    assert all(0 <= int(octet) <= 255 for octet in value.split("."))


def test_ipv6_parses():
    import ipaddress

    ipaddress.IPv6Address(run("ipv6"))


def test_email_shape_and_fixed_domain():
    assert EMAIL_RE.match(run("email"))
    assert run("email", {"domain": "corp.test"}).endswith("@corp.test")


def test_username_is_lowercase():
    value = run("username")
    assert value == value.lower()


def test_date_within_range():
    value = run("date", {"start": "2020-01-01", "end": "2020-01-31"})
    assert "2020-01-01" <= value <= "2020-01-31"


def test_datetime_within_range():
    value = run("datetime", {"start": "2024-06-01T00:00:00", "end": "2024-06-01T23:59:59"})
    assert value.startswith("2024-06-01T")


def test_timestamp_is_int_in_range():
    value = run("timestamp", {"start": "2024-01-01T00:00:00", "end": "2024-01-02T00:00:00"})
    assert isinstance(value, int)
    assert 1704067200 <= value <= 1704153600


def test_sentence_ends_with_period_and_word_count():
    value = run("sentence", {"min_words": 5, "max_words": 5})
    assert value.endswith(".")
    assert len(value[:-1].split()) == 5
    assert value[0].isupper()


def test_pick_only_returns_listed_values():
    for seed in range(10):
        assert run("pick", {"values": ["x", "y"]}, seed=seed) in ("x", "y")


def test_same_seed_same_value():
    assert run("name", seed=42) == run("name", seed=42)
    assert run("uuid", seed=42) == run("uuid", seed=42)


def test_different_seeds_usually_differ():
    values = {run("name", seed=s) for s in range(10)}
    assert len(values) > 1
