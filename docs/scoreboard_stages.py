"""The generated tables of the pages on single stages: ranking, Detect, verdict, simulator."""

from collections.abc import Callable, Mapping
from typing import Any

from scoreboard_views import JUDGED, Detect, Engine, Explain, Runs

from tracehound.bench.render import table


def ranking(ex: Runs) -> str:
    one, fifteen = ex.clean, ex.clean_15s
    rows = [["**Blame walk** (shipped)", one, fifteen], ["Earliest onset first (baseline)",
            one.onset, fifteen.onset], ["Same walk, reversed graph (baseline)", one.reversed,
            fifteen.reversed], ["Blame walk, metrics only (`--metrics-only`)",
            ex.clean_metrics_only, ex.clean_metrics_only_15s]]  # fmt: skip
    return table(["Ranker", "Top-1, 1 s metrics", "Top-3", "MRR", "Top-1, 15 s metrics", "MRR"],
                 [[name, a.top1.ofci, a.top3.of, a.mrr, b.top1.ofci, b.mrr]
                  for name, a, b in rows])  # fmt: skip


def detection(dt: Runs) -> str:
    one, fifteen = dt.clean, dt.clean_15s
    only = {one: dt.clean_metrics_only, fifteen: dt.clean_metrics_only_15s}

    def row(label: str, cell: Callable[[Detect], object]) -> list[object]:
        return [label, cell(one), cell(fifteen)]

    return table(["", "1 s metrics", "15 s metrics"], [
        row("Healthy runs with any anomaly (48 metric + 8 trace signals each)",
            lambda d: d.healthy.ofci),
        row("Planted cause flagged, fault lasts to the end", lambda d: d.lasting.cause.ofci),
        row("... with metrics only (`--metrics-only`)", lambda d: only[d].lasting.cause.ofci),
        row("Planted cause flagged, fault ends", lambda d: d.ending.cause.ofci),
        row("... with metrics only", lambda d: only[d].ending.cause.ofci),
        row("... flagged only through traces (lasting + ending)",
            lambda d: f"{d.lasting.traces_only} + {d.ending.traces_only}"),
        row("... latency / error / saturation faults",
            lambda d: " · ".join(d.kind(k).of for k in ("latency", "error", "saturation"))),
        row("... regression faults (x1.3)", lambda d: f"{d.kind('regression').of} "
            f"(metrics only: {only[d].kind('regression').of})"),
        row("Onset error, step faults that last (median, 90th pct of abs)",
            lambda d: f"{d.lasting.step['median']:+.1f} s, {d.lasting.step['p90_abs']:.1f} s"),
        row("Onset lag, saturation ramps that last (median)",
            lambda d: f"{d.lasting.ramp['median']:+.0f} s"),
    ])  # fmt: skip


def verdict(ex: Runs) -> str:
    rows = []
    for name in JUDGED:
        r: Explain = getattr(ex, name.replace("-", "_"))
        note = f" ({r.nothing_found} with nothing found)" if r.nothing_found else ""
        rows.append([name.replace("-15s", ", 15 s"), r.healthy, r.false_incidents,
                     f"{r.called}{note}", r.ranked_not_called])  # fmt: skip
    return table(["Setting", "Healthy runs with a hypothesis", "... called an incident",
                  "Incidents called an incident",
                  "Incidents whose cause was ranked, not called one"], rows)  # fmt: skip


def change(alarm: Mapping[str, Any]) -> str:
    """How a signal moved: error rates in percent, latencies in ms with the relative rise."""
    was, now = alarm["baseline"], alarm["observed"]
    if alarm["signal"] == "error_rate":
        return f"{100 * was:.1f}% -> {100 * now:.1f}%"
    return f"{was:g} -> {now:g} ms ({now / was - 1:+.0%})"


def false_incidents(ex: Runs) -> str:
    """Every healthy test run that the verdict called an incident, with the settings it was in."""
    seen: dict[int, tuple[list[str], Mapping[str, Any]]] = {}
    for name in JUDGED:
        for alarm in getattr(ex, name.replace("-", "_")).alarms:
            if alarm["verdict"] == "incident":
                seen.setdefault(alarm["seed"], ([], alarm))[0].append(name)
    rows = [
        [
            seed,
            ", ".join(names),
            f"{a['service']} {a['signal']}",
            change(a),
            f"{a['seconds']:g} s",
            a["evidence"],
        ]
        for seed, (names, a) in sorted(seen.items())
    ]
    return table(["Healthy run (seed)", "Settings", "Signal", "Change", "Lasted", "Evidence"],
                 rows)  # fmt: skip


def simulation(engine: Engine) -> str:
    sim = engine.found["simulation"]
    size = {name: n / 1e6 for name, n in sim["bytes"].items()}
    measured = f"**Measured** ({engine.machine}, Python {engine.python}, "
    measured += '`duration="10m", rps=50, seed=7`):'
    return measured + "\n\n" + table(["Quantity", "Value"], [
        ["Requests simulated", f"{sim['requests']:,} (Poisson mean 30,000)"],
        ["Traces kept", f"{sim['traces']:,} ({100 * sim['traces'] / sim['requests']:.2f}%) with "
         f"{sim['spans']:,} spans, {sim['spans'] / sim['traces']:.2f} spans per trace"],
        ["Simulation time", f"{sim['simulate_s']:.2f} s (best of {engine.repeats}), plus "
         f"{sim['save_s']:.2f} s to write the files"],
        ["Folder size", f"{sum(size.values()):.1f} MB ({size['traces.jsonl']:.1f} MB traces, "
         f"{size['metrics.csv']:.1f} MB metrics)"],
    ])  # fmt: skip
