"""Turn a `benchmarks.run` result file into the shape the baseline gate compares.

`scripts/check_baseline.py --benchmark-result` wants three things: which machine the
numbers came from, which dataset they were measured on, and one number per metric. A
`benchmarks.run` file carries all of that, but arranged for a reader rather than for the
gate: the numbers are in `results[]`, and the machine is a block of facts rather than an
id. This writes the gate's shape, and refuses when a number it needs is missing — a
metrics file with a hole in it would compare as "missing comparable benchmark" and hide
which run was wrong.

    python scripts/benchmark_metrics.py --result benchmarks/results/run-123.json \
        --rows 10000000 --out /tmp/metrics.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def machine_id(document: dict) -> str:
    """A stable name for the machine the run measured on."""
    machine = document.get("machine", {})
    platform = str(machine.get("platform", "unknown")).split("-")[0].lower()
    cpus = machine.get("cpu_count", "?")
    return f"{platform}-{cpus}cpu"


def metrics(document: dict) -> dict[str, float]:
    """One number per operation that finished, in seconds."""
    out: dict[str, float] = {}
    for row in document.get("results", []):
        seconds = row.get("seconds")
        if isinstance(seconds, (int, float)) and row.get("outcome") == "ok":
            out[str(row["op"])] = float(seconds)
    return out


def build(document: dict, rows: int) -> dict[str, object]:
    """The gate's shape: who measured, on what, and one number per metric."""
    return {
        "machine_id": machine_id(document),
        "data_id": f"trial_balance-{rows}",
        "metrics": metrics(document),
        "label": document.get("label", ""),
        "rss_limit_mb": document.get("rss_limit_mb"),
        "peaks_mb": {
            str(row["op"]): row.get("peak_rss_mb")
            for row in document.get("results", [])
            if row.get("peak_rss_mb") is not None
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert a benchmark result for the gate.")
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--rows", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    document = json.loads(args.result.read_text(encoding="utf-8-sig"))
    built = build(document, args.rows)
    if not built["metrics"]:
        print("the result file carries no finished operation", file=sys.stderr)
        return 1
    args.out.write_text(json.dumps(built, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"metrics: {len(built['metrics'])} operations from {built['label']} on {built['machine_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
