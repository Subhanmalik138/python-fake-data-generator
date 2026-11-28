"""Output formats.

Three formats, one shared rule: records are written as they arrive, so
the generator can stream indefinitely without buffering the dataset.

- ``json``  — one JSON array. The opening ``[`` is written first and each
  record appended with a comma separator, so output stays streaming.
- ``jsonl`` — one JSON object per line.
- ``csv``   — nested objects are flattened with dot-separated keys
  (``address.city``) and lists are joined with ``;``. Column names come
  from the schema, so the header is known before the first record and
  CSV output streams too. Without a schema the writer falls back to
  buffering rows to discover the columns.
"""

from __future__ import annotations

import csv
import json


def write_records(records, stream, fmt, fieldnames=None):
    """Write an iterable of records to ``stream`` in the given format."""
    if fmt == "json":
        _write_json(records, stream)
    elif fmt == "jsonl":
        _write_jsonl(records, stream)
    elif fmt == "csv":
        _write_csv(records, stream, fieldnames)
    else:
        raise ValueError(f"unknown format: {fmt!r} (expected json, jsonl or csv)")


def csv_fieldnames(schema):
    """Column names for a schema, in schema order, dot-flattened."""
    names = []

    def walk(fields, prefix=""):
        for name, spec in fields.items():
            full = f"{prefix}{name}" if not prefix else f"{prefix}.{name}"
            if spec["type"] == "object":
                walk(spec["fields"], full)
            else:
                names.append(full)

    walk(schema["fields"])
    return names


def _write_json(records, stream):
    stream.write("[")
    first = True
    for record in records:
        if not first:
            stream.write(",")
        first = False
        stream.write(json.dumps(record))
    stream.write("]\n")


def _write_jsonl(records, stream):
    for record in records:
        stream.write(json.dumps(record))
        stream.write("\n")


def _write_csv(records, stream, fieldnames):
    if fieldnames is None:
        # No schema available: buffer once to discover the columns.
        rows = []
        fieldnames = []
        for record in records:
            flat = _flatten(record)
            rows.append(flat)
            for key in flat:
                if key not in fieldnames:
                    fieldnames.append(key)
    else:
        rows = None
    writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    if rows is not None:
        writer.writerows(rows)
    else:
        for record in records:
            writer.writerow(_flatten(record))


def _flatten(record, prefix=""):
    """Flatten nested dicts to dot-separated keys; join lists with ';'."""
    flat = {}
    for key, value in record.items():
        full = f"{prefix}{key}" if not prefix else f"{prefix}.{key}"
        if isinstance(value, dict):
            flat.update(_flatten(value, full))
        elif isinstance(value, list):
            flat[full] = ";".join(_scalar(v) for v in value)
        else:
            flat[full] = value
    return flat


def _scalar(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        # A list of objects has no flat CSV form; keep it as compact JSON
        # so the cell stays parseable instead of a Python repr.
        return json.dumps(value)
    return str(value)
