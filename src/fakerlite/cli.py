"""Command-line interface.

Subcommands:

- ``generate`` — read a schema, write N records.
- ``validate`` — check a schema file and report problems.
- ``types``    — list every field type with a one-line description.
- ``init``     — write an example schema to start from.
"""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .formats import csv_fieldnames, write_records
from .generator import generate
from .schema import SchemaError, describe_types, load_schema

FORMATS = ("json", "jsonl", "csv")

EXAMPLE_SCHEMA = {
    "fields": {
        "id": {"type": "uuid"},
        "first_name": {"type": "first_name"},
        "last_name": {"type": "last_name"},
        "email": {
            "type": "template",
            "template": "{first_name}.{last_name}@example.com",
        },
        "age": {"type": "int", "min": 18, "max": 65},
        "is_active": {"type": "bool", "p": 0.8},
        "city": {"type": "city"},
        "tags": {
            "type": "list",
            "item": {"type": "pick", "values": ["admin", "user", "guest"]},
            "min": 1,
            "max": 3,
        },
    }
}


def build_parser():
    parser = argparse.ArgumentParser(
        prog="fakerlite",
        description="Seeded fake-data generator: schema in, synthetic dataset out.",
    )
    parser.add_argument("--version", action="version", version=f"fakerlite {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate", help="generate records from a schema")
    gen.add_argument("--schema", required=True, help="path to a JSON schema file")
    gen.add_argument("--count", type=int, default=10, help="records to generate (default 10)")
    gen.add_argument("--seed", type=int, default=None, help="seed for reproducible output")
    gen.add_argument("--format", choices=FORMATS, default="jsonl",
                     help="output format (default jsonl)")
    gen.add_argument("--out", default="-", help="output file, '-' for stdout (default)")

    val = sub.add_parser("validate", help="validate a schema file")
    val.add_argument("--schema", required=True, help="path to a JSON schema file")

    sub.add_parser("types", help="list available field types")

    init = sub.add_parser("init", help="write an example schema file")
    init.add_argument("--out", default="schema.json", help="where to write it (default schema.json)")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.command == "generate":
        return _cmd_generate(args)
    if args.command == "validate":
        return _cmd_validate(args)
    if args.command == "types":
        return _cmd_types()
    if args.command == "init":
        return _cmd_init(args)
    return 2


def _load_schema_file(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as exc:
        print(f"error: cannot read schema file: {exc}", file=sys.stderr)
        return None
    except json.JSONDecodeError as exc:
        print(f"error: schema is not valid JSON: {exc}", file=sys.stderr)
        return None
    try:
        return load_schema(data)
    except SchemaError as exc:
        print(f"error: invalid schema: {exc}", file=sys.stderr)
        return None


def _cmd_generate(args):
    if args.count < 0:
        print("error: --count must not be negative", file=sys.stderr)
        return 2
    schema = _load_schema_file(args.schema)
    if schema is None:
        return 1
    records = generate(schema, args.count, seed=args.seed)
    fieldnames = csv_fieldnames(schema) if args.format == "csv" else None
    if args.out == "-":
        write_records(records, sys.stdout, args.format, fieldnames)
    else:
        try:
            with open(args.out, "w", encoding="utf-8", newline="") as fh:
                write_records(records, fh, args.format, fieldnames)
        except OSError as exc:
            print(f"error: cannot write output file: {exc}", file=sys.stderr)
            return 1
    return 0


def _cmd_validate(args):
    schema = _load_schema_file(args.schema)
    if schema is None:
        return 1
    print(f"valid schema: {len(schema['fields'])} field(s)")
    return 0


def _cmd_types():
    for name, description in describe_types():
        print(f"{name:<12} {description}")
    return 0


def _cmd_init(args):
    try:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(EXAMPLE_SCHEMA, fh, indent=2)
            fh.write("\n")
    except OSError as exc:
        print(f"error: cannot write file: {exc}", file=sys.stderr)
        return 1
    print(f"wrote example schema to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
