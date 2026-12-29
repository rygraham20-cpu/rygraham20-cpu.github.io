"""Deterministic longest-processing-time first scheduling."""

import heapq
import json
from collections import defaultdict
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

from .io import Invalid
from .report import MAX_CASES, Case, Key, read_report


def schedule(
    cases: Iterable[Case], shards: int, group: str = "class"
) -> dict[str, Any]:
    """Assign distinct cases in deterministic order. Class mode preserves fixtures."""
    if (
        type(shards) is not int
        or not 1 <= shards <= 512
        or group not in ("class", "case")
    ):
        raise Invalid("expected 1..512 shards and class or case grouping")
    units: dict[Key, list[Case]] = defaultdict(list)
    seen: set[Key] = set()
    identity_bytes = 0
    for case in cases:
        # Bound cumulative size across multiple baseline files and ensure
        # generated plans can be read back under the JSON input limit.
        identity_bytes += sum(len(json.dumps(v)) for v in case.key)
        if identity_bytes > 24000000:
            raise Invalid("identity data exceeds plan budget")

        if case.key in seen:
            raise Invalid("duplicate baseline identity, use a single complete run")
        if len(seen) >= MAX_CASES:
            raise Invalid("too many cases")
        if group == "class" and not case.key[0].strip():
            raise Invalid("class grouping requires classname, try --group case")
        seen.add(case.key)
        units[(case.key[0], "") if group == "class" else case.key].append(case)
    if len(units) < shards:
        raise Invalid("fewer schedulable groups than shards")
    heap = [(0, i) for i in range(1, shards + 1)]
    assignment: dict[Key, int] = {}
    for negative, key in sorted(
        (-sum(c.micros for c in items), k) for k, items in units.items()
    ):
        load, i = heapq.heappop(heap)
        heapq.heappush(heap, (load - negative, i))
        assignment[key] = i
    rows = sorted(
        [c.key[0], c.key[1], c.micros, c.outcome == "skipped", assignment[k]]
        for k, items in units.items()
        for c in items
    )
    return {
        "format": "shardwitness/1",
        "group": group,
        "loads_us": [v for v, _ in sorted(heap, key=lambda x: x[1])],
        "cases": rows,
    }


def plan(paths: Sequence[Path], shards: int, group: str = "class") -> dict[str, Any]:
    """Build a JSON-compatible schedule from one non-overlapping baseline run."""
    if not 1 <= len(paths) <= 512:
        raise Invalid("supply 1..512 baseline reports")
    return schedule((c for p in paths for c in read_report(p)), shards, group)


def validate(data: Any) -> None:
    """Reject malformed plans and assignments inconsistent with their own input."""
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("cases"), list)
        or not isinstance(data.get("loads_us"), list)
    ):
        raise Invalid("invalid plan structure")
    if not 1 <= len(data["loads_us"]) <= 512 or any(
        type(x) is not int for x in data["loads_us"]
    ):
        raise Invalid("invalid plan loads")
    cases = []
    for row in data["cases"]:
        if not isinstance(row, list) or len(row) != 5:
            raise Invalid("invalid plan row")
        cls, name, time, skip, job = row
        if (
            not all(isinstance(x, str) and len(x) <= 2048 for x in (cls, name))
            or not name.strip()
            or type(time) is not int
            or not 1 <= time < 10**13
            or type(skip) is not bool
            or type(job) is not int
        ):
            raise Invalid("invalid plan field")
        cases.append(Case((cls, name), time, "skipped" if skip else "pass"))
    if data != schedule(cases, len(data["loads_us"]), data.get("group", "")):
        raise Invalid("inconsistent plan, regenerate from the baseline")


def selectors(data: dict[str, Any], job: int) -> list[Key]:
    """Return exact classname/name pairs assigned to the one-based job."""
    validate(data)
    if type(job) is not int or not 1 <= job <= len(data["loads_us"]):
        raise Invalid("job number outside plan")
    return [(cls, name) for cls, name, _, _, i in data["cases"] if i == job]
