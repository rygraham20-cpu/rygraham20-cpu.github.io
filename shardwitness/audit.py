"""Reconcile every observed occurrence, including duplicates and failures."""

from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .io import Invalid
from .plan import validate
from .report import MAX_CASES, Key, read_report


def audit(
    data: dict[str, Any], reports: Mapping[int, Path], *, limit: int = 50
) -> dict[str, Any]:
    """Count all findings, retain at most limit samples. Zero samples hides identities."""
    validate(data)
    jobs = len(data["loads_us"])
    if type(limit) is not int or not 0 <= limit <= 1000:
        raise Invalid("sample limit must be 0..1000")
    if any(type(job) is not int or not 1 <= job <= jobs for job in reports):
        raise Invalid("job number outside plan")
    expected = {(cls, name): (job, skip) for cls, name, _, skip, job in data["cases"]}
    seen: dict[Key, int] = {}
    counts: Counter[str] = Counter()
    samples: list[dict[str, Any]] = []
    total = 0
    actual: list[int | None] = []

    def flag(
        kind: str, job: int, key: Key | None = None, other: int | None = None
    ) -> None:
        counts[kind] += 1
        if len(samples) < limit:
            samples.append(
                {
                    "kind": kind,
                    "job": job,
                    "test": list(key) if key else None,
                    "related_job": other,
                }
            )

    key_size = 0
    for job in range(1, jobs + 1):
        if job not in reports:
            flag("missing_job", job)
            actual.append(None)
            continue
        duration = 0
        for case in read_report(reports[job]):
            total += 1
            if total > MAX_CASES:
                raise Invalid("too many observed cases")
            duration += case.micros
            key = case.key
            key_size += sum(map(len, key))
            if key_size > 24000000:
                raise Invalid("observed identity data exceeds budget")
            if key in seen:
                flag("duplicate", job, key, seen[key])
            else:
                seen[key] = job
            if key not in expected:
                flag("unexpected", job, key)
            else:
                planned, skip = expected[key]
                if planned != job:
                    flag("misplaced", job, key, planned)
                if case.outcome == "skipped" and not skip:
                    flag("new_skip", job, key)
            if case.outcome in ("failure", "error"):
                flag(case.outcome, job, key)
        actual.append(duration)
    for key, (planned, _) in expected.items():
        if key not in seen:
            flag("missing", planned, key)
    return {
        "format": "shardwitness-audit/1",
        "ok": not counts,
        "expected": len(expected),
        "observed": total,
        "counts": dict(sorted(counts.items())),
        "samples": samples,
        "actual_us": actual,
    }
