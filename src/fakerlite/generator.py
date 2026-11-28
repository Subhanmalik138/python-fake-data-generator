"""Record generation.

The generator owns a single ``random.Random`` instance seeded once, and
every provider draws from that one stream. That is the whole
determinism story: same schema + same seed = same records, in the same
order, every time. Records are yielded one at a time so generating a
million rows never holds more than one record in memory.

``template`` and ``ref`` fields are resolved in a second pass, after the
other fields of the same record exist: a schema author never has to
worry about field order, and a template may even build on another
template. A reference cycle is reported instead of looping forever.
"""

from __future__ import annotations

import random

from .providers import PROVIDERS
from .schema import SchemaError

_DEFERRED_TYPES = ("template", "ref")


def generate(schema, count, seed=None):
    """Yield ``count`` records for ``schema``.

    ``seed`` may be any hashable value; ``None`` seeds from system entropy.
    """
    rng = random.Random(seed)
    fields = schema["fields"]
    for _ in range(count):
        yield _generate_record(fields, rng)


def generate_record(schema, seed=None):
    """Generate a single record (convenience wrapper for library use)."""
    return next(generate(schema, 1, seed=seed))


def _generate_record(fields, rng):
    # Keys are inserted in schema order up front so deferred fields keep
    # their place in the record even though they resolve later.
    record = {}
    deferred = []
    for name, spec in fields.items():
        if spec["type"] in _DEFERRED_TYPES:
            record[name] = None
            deferred.append((name, spec))
        else:
            try:
                record[name] = _generate_value(spec, rng, record)
            except KeyError:
                # A container (e.g. a list of templates) referencing a
                # field that does not exist yet: retry it in the second pass.
                record[name] = None
                deferred.append((name, spec))
    _resolve_deferred(record, deferred, rng)
    return record


def _resolve_deferred(record, deferred, rng):
    pending = list(deferred)
    while pending:
        remaining = []
        progressed = False
        for name, spec in pending:
            try:
                record[name] = _generate_value(spec, rng, record)
                progressed = True
            except KeyError:
                remaining.append((name, spec))
        if not progressed:
            names = ", ".join(name for name, _ in remaining)
            raise SchemaError(
                f"circular or unresolvable reference among fields: {names}"
            )
        pending = remaining


def _generate_value(spec, rng, ctx):
    ftype = spec["type"]
    if ftype == "object":
        return _generate_record(spec["fields"], rng)
    if ftype == "list":
        n = rng.randint(int(spec.get("min", 1)), int(spec.get("max", 3)))
        return [_generate_value(spec["item"], rng, ctx) for _ in range(n)]
    return PROVIDERS[ftype](rng, spec, ctx)
