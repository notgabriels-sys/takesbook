"""Command-line entry point for declared take-review worksheets."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from takesbook.calculate import calculate_plan, format_seconds
from takesbook.config import ConfigError, load_plan
from takesbook.report import STATE_LABEL, write_bundle


def build_parser() -> argparse.ArgumentParser:
    """Create the small explicit Takesbook command-line interface."""

    parser = argparse.ArgumentParser(
        prog="takesbook",
        description="Calculate declared take-review worksheets without asserting capture approval.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser("check", help="calculate declarations without writing a packet")
    check.add_argument("plan", type=Path, help="declared TOML take-review plan")

    build = commands.add_parser("build", help="calculate declarations and write a new packet")
    build.add_argument("plan", type=Path, help="declared TOML take-review plan")
    build.add_argument(
        "--output",
        type=Path,
        default=Path("takesbook-packet"),
        help="new packet directory to create (default: takesbook-packet)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run a no-write check or write a new review packet with a shell-friendly status."""

    arguments = build_parser().parse_args(argv)
    try:
        worksheet = calculate_plan(load_plan(arguments.plan))
        if arguments.command == "build":
            bundle = write_bundle(worksheet, arguments.output)
    except (ConfigError, KeyError, OSError, TypeError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    _print_summary(worksheet)
    if arguments.command == "build":
        print(f"Wrote declared take-review packet: {bundle.output_dir}")
    else:
        print("No packet was written.")
    return 0


def _print_summary(worksheet) -> None:
    """Print declaration counts and warnings without implying any take was inspected."""

    print(STATE_LABEL)
    print(f"Declared take rows: {len(worksheet.plan.takes)}")
    print(f"Total declared duration: {format_seconds(worksheet.total_duration_seconds)} seconds")
    print(f"Worksheet-status warnings: {len(worksheet.warnings)}")


if __name__ == "__main__":  # pragma: no cover - console entry point invokes this branch.
    raise SystemExit(main())
