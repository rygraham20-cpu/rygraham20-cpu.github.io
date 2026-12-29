"""Read only identity, duration and outcome from JUnit XML."""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from xml.parsers import expat

from .io import Invalid

MAX_CASES = 100_000
MAX_BYTES = 32 * 1024 * 1024
Key = tuple[str, str]


@dataclass(frozen=True)
class Case:
    """One occurrence. Duration is rounded to microseconds (floor, minimum 1)."""

    key: Key
    micros: int
    outcome: str


def _time(raw: str) -> int:
    if not re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]{1,12})?", raw):
        raise Invalid("invalid duration in testcase")
    whole, _, fraction = raw.partition(".")
    return max(1, int(whole) * 1_000_000 + int((fraction + "000000")[:6]))


def _reject(*_: object) -> None:
    raise Invalid("DOCTYPE and entity declarations are not accepted")


def read_report(path: Path) -> Iterator[Case]:
    """Stream a bounded JUnit document. Consume fully to validate the document."""
    parser = expat.ParserCreate(namespace_separator="}")
    stack: list[str] = []
    queue: list[Case] = []
    current: Case | None = None
    count = 0

    def start(tag: str, attrs: dict[str, str]) -> None:
        nonlocal current, count
        tag = tag.split("}")[-1]
        parent = stack[-1] if stack else ""
        if len(stack) >= 64 or (not stack and tag not in ("testsuite", "testsuites")):
            raise Invalid("unsupported JUnit root or excessive nesting")
        if tag == "testcase":
            if current or parent not in ("testsuite", "testsuites"):
                raise Invalid("misplaced testcase")
            # Attribute-only dialects can otherwise turn disabled cases into passes.
            if attrs.get("status", "run").lower() not in (
                "run",
                "pass",
                "passed",
                "success",
            ) or attrs.get("result", "completed").lower() not in (
                "completed",
                "pass",
                "passed",
                "success",
            ):
                raise Invalid("unsupported testcase status or result attribute")
            key = (attrs.get("classname", ""), attrs.get("name", ""))
            if not key[1].strip() or any(len(x) > 2048 for x in key):
                raise Invalid(
                    "testcase needs a name and identity fields up to 2048 characters"
                )
            count += 1
            if count > MAX_CASES:
                raise Invalid("too many cases")
            current = Case(key, _time(attrs.get("time", "1")), "pass")
        elif parent == "testcase" and tag not in (
            "system-out",
            "system-err",
            "properties",
            "property",
        ):
            if (
                tag not in ("failure", "error", "skipped")
                or current is None
                or current.outcome != "pass"
            ):
                raise Invalid("unsupported or ambiguous testcase outcome")
            current = Case(current.key, current.micros, tag)
        elif tag in ("failure", "error", "skipped"):
            raise Invalid("result outside testcase")
        stack.append(tag)

    def end(_: str) -> None:
        nonlocal current
        if stack.pop() == "testcase":
            assert current is not None
            queue.append(current)
            current = None

    parser.StartDoctypeDeclHandler = _reject
    parser.EntityDeclHandler = _reject
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    size = 0
    with path.open("rb") as stream:
        try:
            while True:
                chunk = stream.read(65536)
                size += len(chunk)
                if size > MAX_BYTES:
                    raise Invalid("report exceeds 32 MiB")
                parser.Parse(chunk, not chunk)
                yield from queue
                queue.clear()
                if not chunk:
                    break
        except (expat.ExpatError, LookupError, UnicodeError, ValueError) as exc:
            if isinstance(exc, Invalid):
                raise
            raise Invalid(f"invalid XML near line {parser.CurrentLineNumber}") from exc
    if not count:
        raise Invalid("report has no testcases")
