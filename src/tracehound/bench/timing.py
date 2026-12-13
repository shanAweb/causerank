"""How long the engine takes, stage by stage, in one process. Run it on an idle machine:
``python -m tracehound.bench.timing``.

Each incident is a 10 min ``shop`` run at 50 rps with one fault, loaded once. Each stage is
timed ``repeats`` times and the fastest kept, then the median over the incidents is reported:

- **engine**: span tree + detect + localize, as in the localization benchmark; also per
  10,000 spans, the unit the specification uses;
- **tree**, **detect** (given the tree), **localize**: its parts;
- **detect alone** and **detect, metrics only**: ``detect(incident)`` as a user calls it,
  building its own span tree, and with ``trace_signals=False``;
- **deterministic**: whether every repeat of ``tracehound.explain`` gave byte-identical JSON;
- **simulation**: one 10 min run (seed 7): requests, kept traces and spans, time to simulate
  (fastest of ``repeats``) and to save, and the folder's size.
"""

import json
import platform
import statistics
import sys
import tempfile
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from tracehound.bench.scenarios import Split, make_scenarios, simulate
from tracehound.detect import DetectConfig, detect
from tracehound.graph import span_tree
from tracehound.ingest import Incident
from tracehound.localize import localize
from tracehound.report import explain
from tracehound.sim import System

METRICS_ONLY = DetectConfig(trace_signals=False)


def _fastest(repeats: int, work: Callable[[], object]) -> float:
    """Milliseconds of the fastest of ``repeats`` calls."""
    best = float("inf")
    for _ in range(repeats):
        started = time.perf_counter()
        work()
        best = min(best, time.perf_counter() - started)
    return 1000 * best


def _incident_times(incident: Incident, repeats: int) -> dict[str, float]:
    tree = span_tree(incident.spans)
    detection = detect(incident, tree=tree)
    times = {
        "tree_ms": _fastest(repeats, lambda: span_tree(incident.spans)),
        "detect_ms": _fastest(repeats, lambda: detect(incident, tree=tree)),
        "localize_ms": _fastest(repeats, lambda: localize(incident, detection, tree=tree)),
        "detect_alone_ms": _fastest(repeats, lambda: detect(incident)),
        "detect_metrics_only_ms": _fastest(repeats, lambda: detect(incident, METRICS_ONLY)),
    }
    times["engine_ms"] = times["tree_ms"] + times["detect_ms"] + times["localize_ms"]
    times["engine_ms_per_10k_spans"] = times["engine_ms"] * 10_000 / max(len(incident.spans), 1)
    return times


def simulation(repeats: int = 3) -> dict[str, object]:
    """The simulator on one 10 min ``shop`` run at 50 rps, seed 7."""
    shop = System.example("shop")
    seconds = _fastest(repeats, lambda: shop.run(duration="10m", rps=50, seed=7)) / 1000
    run = shop.run(duration="10m", rps=50, seed=7)
    with tempfile.TemporaryDirectory(prefix="tracehound-timing-") as folder:
        started = time.perf_counter()
        run.save(folder)
        saved = time.perf_counter() - started
        sizes = {p.name: p.stat().st_size for p in Path(folder).iterdir()}
    return {
        "requests": run.n_requests,
        "traces": len({s.trace_id for s in run.spans}),
        "spans": len(run.spans),
        "simulate_s": round(seconds, 2),
        "save_s": round(saved, 2),
        "bytes": dict(sorted(sizes.items())),
    }


def timing(split: Split = "test", incidents: int = 30, repeats: int = 3) -> dict[str, object]:
    """Median stage times over ``incidents`` incidents, and the machine they ran on."""
    rows: list[dict[str, float]] = []
    spans: list[int] = []
    identical = True
    for scenario in make_scenarios(split, "faulted", incidents):
        incident = simulate(scenario, rps=50.0, metric_interval_s=1.0)
        spans.append(len(incident.spans))
        rows.append(_incident_times(incident, repeats))
        identical &= len({explain(incident).to_json() for _ in range(repeats)}) == 1
    medians = {key: round(statistics.median(r[key] for r in rows), 1) for key in rows[0]}
    return {
        "incidents": incidents,
        "repeats": repeats,
        "spans_median": round(statistics.median(spans)),
        **medians,
        "deterministic": identical,
        "machine": {"system": platform.system(), "machine": platform.machine(),
                    "processor": _processor(), "python": platform.python_version()},
        "simulation": simulation(repeats),
    }  # fmt: skip


def _processor() -> str:
    """The CPU: its model where the system says it, else its maker and clock speed (a
    sandbox may hide the model), else whatever ``platform.processor()`` says."""
    try:
        lines = Path("/proc/cpuinfo").read_text().splitlines()
    except OSError:
        return platform.processor() or "unknown"
    info = dict(line.split(":", 1) for line in lines[:30] if ":" in line)
    info = {key.strip(): value.strip() for key, value in info.items()}
    if info.get("model name", "unknown") != "unknown":
        return info["model name"]
    maker = {"AuthenticAMD": "AMD", "GenuineIntel": "Intel"}.get(info.get("vendor_id", ""), "a")
    speed = f" at {float(info['cpu MHz']) / 1000:.1f} GHz" if "cpu MHz" in info else ""
    return f"{maker} CPU{speed}"


def main(argv: Sequence[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="python -m tracehound.bench.timing")
    parser.add_argument("--incidents", type=int, default=30)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args(argv)
    report = timing(incidents=args.incidents, repeats=args.repeats)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
