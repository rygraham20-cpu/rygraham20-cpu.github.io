"""Strict input handling for versioned JSON files."""

import json
from pathlib import Path
from typing import Any


class Invalid(ValueError):
    """Input was ambiguous, malformed or outside the supported limits."""


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for k, v in pairs:
        if k in result:
            raise Invalid("duplicate JSON key")
        result[k] = v
    return result


def load(path: Path) -> Any:
    with path.open("rb") as f:
        raw = f.read(33554433)
    if len(raw) > 33554432:
        raise Invalid("JSON input exceeds 32 MiB")
    try:
        return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique)
    except (RecursionError, ValueError) as exc:
        raise Invalid("expected UTF-8 JSON without duplicate keys") from exc
