"""Schema loading and validation.

A schema is a JSON object with a ``fields`` mapping::

    {"fields": {"id": {"type": "uuid"}, "age": {"type": "int", "min": 0}}}

For convenience a bare mapping of field name -> spec is also accepted
and treated as the ``fields`` mapping. Validation runs before any record
is generated, so a typo in the schema fails fast instead of halfway
through a million-row run.
"""

from __future__ import annotations

import re
from datetime import date, datetime

from .providers import DESCRIPTIONS, PROVIDERS

_TEMPLATE_REF = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")

_KNOWN_TYPES = set(PROVIDERS) | {"object", "list"}


class SchemaError(ValueError):
    """Raised when a schema is malformed."""


def load_schema(data):
    """Normalize a parsed JSON value into a ``{"fields": {...}}`` schema.

    Raises SchemaError on anything that is not a usable schema.
    """
    if not isinstance(data, dict):
        raise SchemaError("schema must be a JSON object")
    if "fields" in data:
        fields = data["fields"]
    else:
        fields = data
    if not isinstance(fields, dict) or not fields:
        raise SchemaError("schema must define at least one field")
    schema = {"fields": fields}
    validate_schema(schema)
    return schema


def validate_schema(schema):
    """Check a normalized schema; raises SchemaError naming the bad path."""
    if not isinstance(schema, dict) or "fields" not in schema:
        raise SchemaError("schema must be an object with a 'fields' mapping")
    _validate_fields(schema["fields"], path="$")


def _validate_fields(fields, path):
    if not isinstance(fields, dict) or not fields:
        raise SchemaError(f"{path}: 'fields' must be a non-empty object")
    for name, spec in fields.items():
        _validate_field(name, spec, f"{path}.{name}", sibling_names=set(fields))


def _validate_field(name, spec, path, sibling_names):
    if not isinstance(spec, dict):
        raise SchemaError(f"{path}: field spec must be an object")
    ftype = spec.get("type")
    if not isinstance(ftype, str) or ftype not in _KNOWN_TYPES:
        known = ", ".join(sorted(_KNOWN_TYPES))
        raise SchemaError(f"{path}: unknown type {ftype!r} (known types: {known})")

    if ftype == "object":
        if "fields" not in spec:
            raise SchemaError(f"{path}: 'object' needs a 'fields' mapping")
        _validate_fields(spec["fields"], path)
    elif ftype == "list":
        if "item" not in spec:
            raise SchemaError(f"{path}: 'list' needs an 'item' spec")
        _validate_field(f"{name}[]", spec["item"], f"{path}[]", sibling_names)
        _validate_range(spec, path, "min", "max", 0, 3)
    elif ftype == "pick":
        values = spec.get("values")
        if not isinstance(values, list) or not values:
            raise SchemaError(f"{path}: 'pick' needs a non-empty 'values' list")
    elif ftype == "const":
        if "value" not in spec:
            raise SchemaError(f"{path}: 'const' needs a 'value'")
    elif ftype == "ref":
        field = spec.get("field")
        if not isinstance(field, str) or field not in sibling_names:
            raise SchemaError(
                f"{path}: 'ref' must name a sibling field, got {field!r}"
            )
    elif ftype == "template":
        template = spec.get("template")
        if not isinstance(template, str):
            raise SchemaError(f"{path}: 'template' needs a string 'template'")
        for ref in _TEMPLATE_REF.findall(template):
            if ref not in sibling_names:
                raise SchemaError(
                    f"{path}: template refers to unknown field {ref!r}"
                )
    elif ftype == "int":
        _validate_range(spec, path, "min", "max", 0, 100)
    elif ftype == "float":
        _validate_range(spec, path, "min", "max", 0.0, 1.0)
    elif ftype == "bool":
        p = spec.get("p", 0.5)
        if not isinstance(p, (int, float)) or not 0 <= p <= 1:
            raise SchemaError(f"{path}: 'p' must be a number between 0 and 1")
    elif ftype == "hex":
        if int(spec.get("length", 8)) < 1:
            raise SchemaError(f"{path}: 'length' must be at least 1")
    elif ftype in ("date", "datetime", "timestamp"):
        for key in ("start", "end"):
            if key in spec:
                _parse_bound(ftype, spec[key], path, key)
        start, end = spec.get("start"), spec.get("end")
        if start is not None and end is not None:
            if _parse_bound(ftype, start, path, "start") > _parse_bound(
                ftype, end, path, "end"
            ):
                raise SchemaError(f"{path}: 'start' must not be after 'end'")


def _validate_range(spec, path, lo_key, hi_key, lo_default, hi_default):
    lo = spec.get(lo_key, lo_default)
    hi = spec.get(hi_key, hi_default)
    if not isinstance(lo, (int, float)) or not isinstance(hi, (int, float)):
        raise SchemaError(f"{path}: '{lo_key}'/'{hi_key}' must be numbers")
    if lo > hi:
        raise SchemaError(f"{path}: '{lo_key}' ({lo}) must not exceed '{hi_key}' ({hi})")


def _parse_bound(ftype, value, path, key):
    try:
        if ftype == "date":
            return date.fromisoformat(str(value))
        return datetime.fromisoformat(str(value))
    except ValueError:
        raise SchemaError(f"{path}: '{key}' is not a valid ISO date/datetime: {value!r}")


def describe_types():
    """Return the sorted list of (type, description) pairs for the CLI."""
    return [(name, DESCRIPTIONS[name]) for name in sorted(DESCRIPTIONS)]
