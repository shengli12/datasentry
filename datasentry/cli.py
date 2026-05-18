"""Command-line interface for DataSentry."""

import argparse
import sys
from pathlib import Path

from .profiler import DataProfiler
from .reporter import HTMLReporter


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="datasentry",
        description="Automated data quality profiling — generates an HTML report from any tabular file.",
    )
    parser.add_argument("file", help="Path to CSV, JSON, Parquet, or Excel file")
    parser.add_argument("-o", "--output", default="report.html", help="Output HTML path (default: report.html)")
    parser.add_argument("--sample", type=int, default=None, metavar="N",
                        help="Profile a random sample of N rows (faster for large files)")
    args = parser.parse_args()

    path = Path(args.file)
    if not path.exists():
        print(f"Error: file not found — {path}", file=sys.stderr)
        sys.exit(1)

    print(f"Profiling {path.name} ...")
    profiler = DataProfiler(sample_size=args.sample)
    profile = profiler.from_file(path)

    rows, cols = profile.shape
    print(f"  {rows:,} rows × {cols} columns | {profile.duplicate_rows} duplicates | {profile.memory_mb} MB")

    total_warnings = sum(len(c.warnings) for c in profile.columns)
    if total_warnings:
        print(f"  ⚠  {total_warnings} quality warnings found")

    out = HTMLReporter().render(profile, args.output)
    print(f"\nReport saved → {out.resolve()}")


if __name__ == "__main__":
    main()
