"""Validate mcu-errata-mcp data directories against the schema and cross-file rules.

Usage::

    mcu-errata-mcp-validate                    # the repository's data/ directory
    mcu-errata-mcp-validate data tests/fixtures/data
    mcu-errata-mcp-validate --format github    # GitHub Actions error annotations

Exit status: 0 when every directory is valid, 1 when any problem is found,
2 for usage errors (e.g. a directory that does not exist).
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from .errors import DataValidationError, ValidationProblem
from .loader import default_data_dir, load_dataset
from .schema import check_schemas


def validate_dirs(dirs: Sequence[Path]) -> tuple[list[ValidationProblem], list[str]]:
    """Validate each directory. Returns (problems, one summary line per valid directory)."""
    problems: list[ValidationProblem] = []
    summaries: list[str] = []
    for d in dirs:
        try:
            ds = load_dataset(d)
        except DataValidationError as exc:
            problems.extend(exc.problems)
            continue
        summaries.append(
            f"{d}: {len(ds.records)} errata record(s), "
            f"{len(ds.revision_maps)} revision map(s) OK"
        )
    return problems, summaries


def _github_line(p: ValidationProblem) -> str:
    message = f"{p.location or '/'}: {p.message}".replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    file = str(p.file).replace(",", "%2C").replace(":", "%3A")
    return f"::error file={file},title=mcu-errata-mcp data::{message}"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mcu-errata-mcp-validate",
        description="Validate mcu-errata-mcp YAML data against schema v0.1.",
    )
    parser.add_argument(
        "dirs",
        nargs="*",
        type=Path,
        help="data directories laid out as <vendor>/<family>/*.yaml (default: bundled data/)",
    )
    parser.add_argument(
        "--format",
        choices=("text", "github"),
        default="text",
        help="output format; 'github' also prints GitHub Actions annotations",
    )
    args = parser.parse_args(argv)

    dirs: list[Path] = args.dirs or [default_data_dir()]
    missing = [d for d in dirs if not d.is_dir()]
    if missing:
        parser.error(f"not a directory: {', '.join(map(str, missing))}")

    schema_problems = check_schemas()
    if schema_problems:
        for msg in schema_problems:
            print(f"schema error: {msg}", file=sys.stderr)
        return 1

    problems, summaries = validate_dirs(dirs)
    for line in summaries:
        print(line)
    for p in problems:
        print(str(p), file=sys.stderr)
        if args.format == "github":
            print(_github_line(p))
    if problems:
        print(f"{len(problems)} problem(s) found.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
