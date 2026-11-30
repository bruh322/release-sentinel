from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .checks import inspect_release, results_as_json


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="release-sentinel",
        description="Check that a release tag, package version, and changelog entry agree.",
    )
    parser.add_argument(
        "--tag",
        default=os.environ.get("RELEASE_SENTINEL_TAG") or os.environ.get("GITHUB_REF_NAME"),
        help="Release tag to validate (defaults to RELEASE_SENTINEL_TAG or GITHUB_REF_NAME).",
    )
    parser.add_argument(
        "--path",
        default=os.environ.get("RELEASE_SENTINEL_PATH", "."),
        help="Project directory to inspect (default: current directory).",
    )
    parser.add_argument(
        "--changelog",
        default=os.environ.get("RELEASE_SENTINEL_CHANGELOG", "CHANGELOG.md"),
        help="Changelog path relative to the project directory (default: CHANGELOG.md).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print machine-readable JSON instead of a human-readable summary.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.tag:
        parser.error("--tag is required outside GitHub Actions.")

    try:
        results = inspect_release(Path(args.path), args.tag, args.changelog)
    except (OSError, ValueError) as error:
        print(f"release-sentinel: {error}", file=sys.stderr)
        return 2

    if args.json:
        print(results_as_json(results))
    else:
        for result in results:
            label = "PASS" if result.passed else "FAIL"
            print(f"{label} {result.name}: {result.message}")

    return 0 if all(result.passed for result in results) else 1
