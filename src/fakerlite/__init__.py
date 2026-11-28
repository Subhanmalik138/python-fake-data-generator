"""FakerLite — a seeded fake-data generator.

Give it a small JSON schema describing the shape of a record and it
produces as many synthetic records as you ask for, deterministically:
the same seed always yields byte-identical output, so generated
fixtures are safe to commit and replay in CI.

Example schema::

    {
      "fields": {
        "id":         {"type": "uuid"},
        "first_name": {"type": "first_name"},
        "last_name":  {"type": "last_name"},
        "email":      {"type": "template",
                       "template": "{first_name}.{last_name}@example.com"},
        "age":        {"type": "int", "min": 18, "max": 65},
        "tags":       {"type": "list",
                       "item": {"type": "pick",
                                "values": ["admin", "user", "guest"]},
                       "min": 1, "max": 3}
      }
    }

Run ``fakerlite types`` for the full list of field types.
"""

from .generator import generate, generate_record
from .schema import SchemaError, validate_schema

__all__ = ["generate", "generate_record", "validate_schema", "SchemaError"]

__version__ = "1.0.0"
