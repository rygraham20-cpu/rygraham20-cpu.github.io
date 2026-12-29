"""Commands write JSON to stdout for easy pipeline use."""

import argparse
import json
import sys
from pathlib import Path

from . import Invalid, audit, plan, selectors
from .io import load


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Plan test shards and check JUnit results against the plan."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("plan", help="write a JSON plan from a complete baseline")
    build.add_argument("reports", nargs="+", type=Path)
    build.add_argument("--shards", required=True, type=int)
    build.add_argument("--group", choices=["class", "case"], default="class")
    pick = sub.add_parser("selectors", help="write JSON identity pairs for one job")
    pick.add_argument("plan", type=Path)
    pick.add_argument("job", type=int)
    check = sub.add_parser("audit", help="reconcile one XML per job")
    check.add_argument("plan", type=Path)
    check.add_argument("reports", nargs="*", metavar="JOB=XML")
    check.add_argument("--limit", type=int, default=50, help="0 hides identities")
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            result = plan(args.reports, args.shards, args.group)
        elif args.command == "selectors":
            print(json.dumps(selectors(load(args.plan), args.job)))
            return 0
        else:
            reports = {}
            for spec in args.reports:
                job, _, path = spec.partition("=")
                if (
                    not path
                    or not job.isascii()
                    or not job.isdigit()
                    or len(job) > 3
                    or int(job) in reports
                ):
                    raise Invalid("expected distinct JOB=XML arguments")
                reports[int(job)] = Path(path)
            result = audit(load(args.plan), reports, limit=args.limit)
        print(json.dumps(result, sort_keys=True, ensure_ascii=True))
        return 0 if result.get("ok", True) else 1
    except (Invalid, OSError) as exc:
        print(
            str(exc) if isinstance(exc, Invalid) else "cannot read input file",
            file=sys.stderr,
        )
        return 2
