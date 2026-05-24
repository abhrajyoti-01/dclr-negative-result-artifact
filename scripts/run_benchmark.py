#!/usr/bin/env python
"""Run DCLR recovery benchmarks."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from dclr_recovery.experiments import export_csv, run_trials


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark DCLR predecessor recovery.")
    parser.add_argument("--depth", nargs="+", type=int, default=[10, 100, 1000])
    parser.add_argument("--trials", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--out", default="results/benchmark.csv")
    args = parser.parse_args()

    rows = [run_trials(depth, args.trials, args.seed) for depth in args.depth]
    export_csv(rows, ROOT / args.out)

    headers = [
        "depth",
        "trials",
        "mean_time_s",
        "median_time_s",
        "success_rate",
        "states_recovered_percent",
        "false_branch_count",
        "aead_tag_collision_count",
    ]
    print(",".join(headers))
    for row in rows:
        print(",".join(str(row[name]) for name in headers))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
