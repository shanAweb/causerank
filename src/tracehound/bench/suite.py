"""The benchmark runs behind every published number, written to one ``results.json``.

``python -m tracehound.bench.suite --workers 4`` runs them all (hours on a laptop) and writes
``results.json``; ``--only`` runs some, ``--merge`` joins the files of separate runs, and
``--check results.json`` exits with status 1 if the code changed since the file was written.

Every run uses the held-out test seeds. The same code gives the same results on every run and
machine, except ``engine/time``, which measures the machine too. ``engine_fingerprint`` says
which code produced them (``tracehound.bench.fingerprint``), and ``scoreboard`` compares the
headline numbers with the specification's targets: a target counts as passed only when the
whole 95% interval clears it (the mean reciprocal rank has no interval: its value must).
"""

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path
from typing import Any, Literal

from tracehound.bench import detection, guard, localization, timing
from tracehound.bench.fingerprint import fingerprint
from tracehound.bench.realism import SETTINGS, Setting
from tracehound.bench.scoreboard import scoreboard

FORMAT_VERSION = 1
Bench = Literal["detect", "explain", "guard", "engine"]


@dataclass(frozen=True)
class Run:
    bench: Bench
    realism: Setting = "clean"
    interval_s: float = 1.0
    metrics_only: bool = False
    baseline_runs: int = 3

    @property
    def name(self) -> str:
        if self.bench == "engine":
            return "engine/time"
        name = f"{self.bench}/{self.realism}" + ("-metrics-only" if self.metrics_only else "")
        name += f"-{self.baseline_runs}-runs" if self.baseline_runs != 3 else ""
        return name + (f"-{self.interval_s:g}s" if self.interval_s != 1.0 else "")


RUNS: tuple[Run, ...] = (
    *(Run("detect", "clean", s, m) for m in (False, True) for s in (1.0, 15.0)),
    *(Run("explain", setting) for setting in SETTINGS),
    Run("explain", "clean", 15.0),
    Run("explain", "all", 15.0),
    *(Run("explain", "clean", s, True) for s in (1.0, 15.0)),
    Run("explain", "all", metrics_only=True),
    *(Run("guard", setting) for setting in SETTINGS),
    Run("guard", "all", 15.0),
    Run("guard", "all", baseline_runs=5),
    Run("engine"),
)
BY_NAME = {run.name: run for run in RUNS}


def execute(run: Run, workers: int = 1) -> dict[str, Any]:
    """One run's results, without the timings measured under parallel load (``*_ms_*``)."""
    found: Mapping[str, object]
    if run.bench == "engine":
        return timing.timing()
    if run.bench == "guard":
        found = guard.benchmark("test", run.realism, baseline_runs=run.baseline_runs,
                                interval_s=run.interval_s, workers=workers)  # fmt: skip
    else:
        bench = detection if run.bench == "detect" else localization
        found = bench.benchmark("test", run.realism, interval_s=run.interval_s,
                                metrics_only=run.metrics_only, workers=workers)  # fmt: skip
    return {key: value for key, value in found.items() if "_ms_" not in key}


def environment() -> dict[str, str]:
    """The versions that could change a result: Python and the numeric libraries."""
    found = {"python": ".".join(map(str, sys.version_info[:3]))}
    return found | {name: version(name) for name in ("numpy", "scipy", "networkx")}


def assemble(runs: Mapping[str, Any], code: str | None = None) -> dict[str, Any]:
    """The contents of ``results.json`` for these runs."""
    ordered = {name: runs[name] for name in BY_NAME if name in runs}
    return {
        "format_version": FORMAT_VERSION,
        "engine_fingerprint": code or fingerprint(),
        "environment": environment(),
        "runs": ordered,
        "scoreboard": scoreboard(ordered),
    }


def merge(parts: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Join the results of separate runs of the same code in the same environment."""
    first = parts[0]
    runs: dict[str, Any] = {}
    for part in parts:
        for key in ("format_version", "engine_fingerprint", "environment"):
            if part[key] != first[key]:
                raise ValueError(f"cannot merge results with a different {key}")
        for name, result in part["runs"].items():
            if runs.get(name, result) != result:
                raise ValueError(f"two different results for {name}")
            runs[name] = result
    merged = assemble(runs, first["engine_fingerprint"])
    return merged | {"environment": first["environment"]}


def dumps(results: Mapping[str, Any]) -> str:
    return json.dumps(results, indent=2, sort_keys=True) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tracehound.bench.suite")
    parser.add_argument("--out", type=Path, default=Path("results.json"))
    parser.add_argument("--only", nargs="+", choices=list(BY_NAME), metavar="RUN")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--merge", nargs="+", type=Path, metavar="FILE")
    parser.add_argument("--check", type=Path, metavar="FILE", help="exit 1 if FILE is stale")
    parser.add_argument("--list", action="store_true", help="print the run names")
    args = parser.parse_args(argv)
    if args.list:
        print("\n".join(BY_NAME))
        return 0
    if args.check:
        recorded = json.loads(args.check.read_text())["engine_fingerprint"]
        if recorded == fingerprint():
            return 0
        print(f"{args.check} was written by other code: run the benchmark suite again")
        return 1
    if args.merge:
        results = merge([json.loads(path.read_text()) for path in args.merge])
    else:
        names = args.only or list(BY_NAME)
        results = assemble({name: execute(BY_NAME[name], args.workers) for name in names})
    args.out.write_text(dumps(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
