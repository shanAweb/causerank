"""The generated tables of the README and the docs, by block name (``<!-- results: NAME -->``).

The tables of the pages on single stages are in ``scoreboard_stages.py``.
"""

from collections.abc import Callable, Mapping
from typing import Any
from urllib.parse import quote

from scoreboard_stages import detection, false_incidents, ranking, simulation, verdict
from scoreboard_views import Engine, Explain, Guard, Runs, namespace

from tracehound.bench.render import Count, table

KNOBS = {
    "clean": "nothing",
    "skew": "each service's clock off by a fixed amount, normal with sd 10 ms",
    "parallel": "every service calls its dependencies at once",
    "untraced": "one service (not the entry) emits no spans, only metrics",
    "queueing": "worker pools; a request that would wait over 1 s is rejected",
    "unrelated": "a 2-10 s error burst or slowdown in another service",
    "all": "all of the above",
}
# A record, not a result: Top-1 of each setting before the engine was hardened against these
# effects (that code is gone, so it cannot be run again).
BEFORE_HARDENING = {"clean": 159, "skew": 153, "parallel": 159, "untraced": 144, "queueing": 151,
                    "unrelated": 132, "all": 121}  # fmt: skip
GUARD_ROWS = {
    "clean": "clean", "parallel": "parallel calls", "queueing": "queueing",
    "unrelated": "unrelated glitches", "untraced": "one untraced service",
    "skew": "clock skew, sd 10 ms", "all": "**every effect**",
    "all_15s": "every effect, 15 s metrics", "all_5_runs": "every effect, 5 baseline runs",
}  # fmt: skip


def bold(text: object, on: bool) -> str:
    return f"**{text}**" if on else str(text)


def readme(ex: Runs, gd: Runs) -> str:
    a, ga, gc = ex.all, gd.all, gd.clean
    return table(["", "Target", "Result"], [
        ["Explain: true cause ranked first", ">= 0.75",
         f"**{a.top1.rate}** {a.top1.ci}, every realism effect on"],
        ["Explain: true cause in the top 3", ">= 0.90", f"**{a.top3.rate}** {a.top3.ci}"],
        ["Guard: regressions caught", ">= 0.90",
         f"**{ga.recall.rate}** {ga.recall.ci}, every realism effect on; {gc.recall.rate} clean"],
        ["Guard: clean runs failed", "<= 0.05",
         f"**{ga.fp.rate}** {ga.fp.ci}, every realism effect on; {gc.fp.rate} clean"],
    ])  # fmt: skip


def badges(board: Mapping[str, dict[str, Any]]) -> str:
    shown = {"Top-1 accuracy": "Explain top-1", "Regression recall": "Guard recall",
             "False-positive rate": "Guard false positives"}  # fmt: skip
    found = []
    for metric, label in shown.items():
        row = board[metric]
        colour = "brightgreen" if row["status"] == "passed" else "red"
        name = quote(label.replace("-", "--").replace(" ", "_"))
        url = f"https://img.shields.io/badge/{name}-{row['value']:.3f}-{colour}"
        link = "https://shanaweb.github.io/tracehound/explanation/accuracy.html"
        found.append(f"[![{label}: {row['value']:.3f}]({url})]({link})")
    return "\n".join(found)


def scoreboard(board: Mapping[str, dict[str, Any]], engine: Engine) -> str:
    rows = []
    for row in board.values():
        if row["mode"] == "Engine":
            result = f"{engine.per_10k} ({engine.total} per incident of about {engine.spans} spans)"
            rows.append([row["mode"], row["metric"], "report only", result, "-"])
            same = row["deterministic"]
            status = bold("passed" if same else "not passed", not same)
            rows.append(["Engine", "Same input, byte-identical report", "always",
                         "yes" if same else "no", status])  # fmt: skip
        else:
            ci = f" {Count(row['count'], row['of']).ci}" if "count" in row else ""
            passed = row["status"] == "passed"
            rows.append([row["mode"], row["metric"], row["target"], f"{row['value']:.3f}{ci}",
                         bold(row["status"], not passed)])  # fmt: skip
    return table(["Mode", "Metric", "Target (v0)", "Result", "Status"], rows)


def realism(ex: Runs) -> str:
    rows = []
    for setting, adds in KNOBS.items():
        r: Explain = getattr(ex, setting)
        on = setting == "all"
        rows.append([bold(setting, on), adds, BEFORE_HARDENING[setting], bold(r.top1.kci, True),
                     bold(r.top3, on), bold(r.mrr, on), r.absent, r.onset.top1,
                     r.reversed.top1, r.healthy.of])  # fmt: skip
    return table(["Setting", "What it adds", "Top-1, before hardening (record)", "**Top-1 now**",
                  "Top-3", "MRR", "Cause never flagged", "Earliest onset, Top-1",
                  "Reversed walk, Top-1", "Healthy runs with a hypothesis"], rows)  # fmt: skip


def guard(gd: Runs) -> str:
    rows = []
    for name, label in GUARD_ROWS.items():
        r: Guard = getattr(gd, name)
        on = name == "all"
        rows.append([label, bold(r.fp.ofci, on), bold(r.recall.ofci, on), r.named])
    return table(["Setting", "False positives", "Regressions caught", "Right service named first"],
                 rows)  # fmt: skip


def baseline_runs(gd: Runs) -> str:
    rows = [[k, r.fp.ofci, r.recall.ofci] for k, r in ((3, gd.all), (5, gd.all_5_runs))]
    return table(["Baseline runs", "False positives (of 200 clean candidates)",
                  "Regressions caught (of 200)"], rows)  # fmt: skip


def blocks(results: Mapping[str, Any]) -> dict[str, Callable[[], str]]:
    names = namespace(results)
    ex, dt, gd, engine, board = (names[k] for k in ("ex", "dt", "gd", "engine", "board"))
    assert isinstance(engine, Engine) and isinstance(board, dict)
    assert isinstance(ex, Runs) and isinstance(dt, Runs) and isinstance(gd, Runs)
    return {
        "readme": lambda: readme(ex, gd),
        "badges": lambda: badges(board),
        "scoreboard": lambda: scoreboard(board, engine),
        "realism": lambda: realism(ex),
        "guard": lambda: guard(gd),
        "ranking": lambda: ranking(ex),
        "detection": lambda: detection(dt),
        "verdict": lambda: verdict(ex),
        "false-incidents": lambda: false_incidents(ex),
        "baseline-runs": lambda: baseline_runs(gd),
        "simulation": lambda: simulation(engine),
    }
