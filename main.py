"""CLI entry point for Autonomous Product Management Studio."""

from __future__ import annotations

import argparse
import json
import sys

from pm_copilot.config import get_default_top_n, validate_env
from pm_copilot.crew.orchestrator import run_product_cycle


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the Autonomous Product Management Studio workflow.")
    parser.add_argument(
        "--feedback-file",
        type=str,
        default=None,
        help="Optional path to a .txt or .csv feedback file. If omitted, all sample data files are used.",
    )
    parser.add_argument(
        "--metrics-file",
        type=str,
        default=None,
        help="Optional path to a metrics JSON file. Defaults to pm_copilot/data/metrics.json.",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=get_default_top_n(),
        help="How many top opportunities should be converted into PRDs.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        validate_env()
        result = run_product_cycle(
            feedback_file=args.feedback_file,
            metrics_file=args.metrics_file,
            top_n=args.top_n,
        )
    except Exception as exc:  # pragma: no cover - runtime safety for CLI users
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print("\nAutonomous Product Management Studio run completed successfully.\n")
    print(json.dumps(result, indent=2))
    print("\nArtifacts saved under pm_copilot/outputs/.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
