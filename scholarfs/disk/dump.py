"""The stored JSON form of a value."""

import json


def dump(value: object) -> bytes:
    """Return ``value`` as indented JSON with sorted keys and a final newline."""
    return (
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    ).encode()
