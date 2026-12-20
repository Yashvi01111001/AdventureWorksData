"""CLI: ``python -m boardroom --data Data`` prints the meeting transcript."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .boardroom import run_meeting
from .manifest import validate_manifest
from .simulator import Scenario


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="boardroom",
        description="AI Boardroom: agents debate a decision over AdventureWorks data.",
    )
    parser.add_argument("--data", default="Data", help="folder containing the CSVs")
    parser.add_argument(
        "--subcategory", default="Road Bikes", help="subcategory to debate"
    )
    parser.add_argument(
        "--price-change",
        type=float,
        default=0.05,
        help="proposed price change as a fraction (0.05 = +5%%)",
    )
    parser.add_argument(
        "--format", choices=("markdown", "json"), default="markdown"
    )
    parser.add_argument(
        "--check-manifest",
        action="store_true",
        help="validate Data/git.json instead of running a meeting",
    )
    args = parser.parse_args(argv)

    if args.check_manifest:
        problems = validate_manifest(Path(args.data))
        if problems:
            print("Manifest problems found:")
            for problem in problems:
                print(f"  - {problem}")
            return 1
        print("Manifest OK: every CSV is listed with a valid .csv destination.")
        return 0

    meeting = run_meeting(
        args.data,
        Scenario(subcategory=args.subcategory, price_change=args.price_change),
    )
    print(meeting.to_json() if args.format == "json" else meeting.to_markdown())
    return 0


if __name__ == "__main__":
    sys.exit(main())
