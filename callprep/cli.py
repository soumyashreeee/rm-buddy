"""CLI: generate, list, brief, approve."""

from __future__ import annotations

import argparse
import json
import sys

from callprep.approve import DECISIONS, record_decision
from callprep.engine import analyse_book
from callprep.fixture_build import write_fixtures
from callprep.generate import generate
from callprep.grok_client import FixtureGrokClient, GrokError, LiveGrokClient
from callprep.load import load_sources
from callprep.pipeline import build_brief
from callprep.validate import ValidationError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m callprep", description="SPX Bank RM call prep")
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate", help="Write synthetic sources")
    gen.add_argument("--seed", type=int, default=7)

    sub.add_parser("list", help="Print the ranked daily call list")

    brief = sub.add_parser("brief", help="Build a validated call brief")
    brief.add_argument("customer_id")
    brief.add_argument("--fixture", action="store_true", help="Use recorded Bot JSON")

    approve = sub.add_parser("approve", help="Record an RM decision")
    approve.add_argument("customer_id")
    approve.add_argument("--decision", required=True, choices=DECISIONS)
    approve.add_argument("--by", required=True, help="RM full name")

    args = parser.parse_args(argv)
    if args.command == "generate":
        path = generate(seed=args.seed)
        write_fixtures()
        print(f"wrote synthetic sources to {path}")
        return 0
    if args.command == "list":
        sources = load_sources()
        rows = analyse_book(sources)
        print("rank  customer  call_type         score  why")
        for row in rows:
            print(
                f"{row['rank']:<5} {row['customer_id']:<8} {row['call_type']:<16} {row['score']:<6} {row['why']}"
            )
        return 0
    if args.command == "brief":
        sources = load_sources()
        try:
            client = FixtureGrokClient() if args.fixture else LiveGrokClient()
            result = build_brief(sources, args.customer_id, client)
        except (GrokError, ValidationError, RuntimeError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(json.dumps(result["brief"], indent=2, ensure_ascii=False))
        print(f"approval_status: {result['approval_status']}")
        return 0
    if args.command == "approve":
        try:
            record = record_decision(args.customer_id, args.decision, args.by)
        except (FileNotFoundError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(json.dumps(record, indent=2))
        return 0
    return 1
