"""The scoreboard: the headline numbers of ``results.json`` against the specification's targets.

The headline runs have every realism effect on (``explain/all``, ``guard/all``). A target
counts as passed only when the whole 95% Wilson interval clears it; the mean reciprocal rank
has no interval, so its value must.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from tracehound.bench.stats import wilson


@dataclass(frozen=True)
class Target:
    mode: str
    metric: str
    run: str
    path: tuple[str, ...]  # where the count sits in the run's results
    count: str
    of: str | None  # the key of n, if ``count`` is a count; None if it is already a rate
    sense: Literal[">=", "<="]
    target: float


WALK = ("rankers", "walk")
TARGETS = (
    Target("Explain", "Top-1 accuracy", "explain/all", WALK, "top1", "incidents", ">=", 0.75),
    Target("Explain", "Top-3 accuracy", "explain/all", WALK, "top3", "incidents", ">=", 0.90),
    Target("Explain", "Mean reciprocal rank", "explain/all", WALK, "mrr", None, ">=", 0.80),
    Target("Guard", "Regression recall", "guard/all", (), "recall", "groups", ">=", 0.90),
    Target("Guard", "False-positive rate", "guard/all", (), "false_positives", "groups", "<=",
           0.05),
)  # fmt: skip


def score(target: Target, results: Mapping[str, Any]) -> dict[str, Any]:
    """One row of the scoreboard.

    >>> row = score(TARGETS[0], {"rankers": {"walk": {"top1": 156, "incidents": 160}}})
    >>> row["value"], row["ci95"], row["status"]
    (0.975, [0.937, 0.99], 'passed')
    """
    found = results
    for key in target.path:
        found = found[key]
    row: dict[str, Any] = {"mode": target.mode, "metric": target.metric, "run": target.run,
                           "target": f"{target.sense} {target.target:.2f}"}  # fmt: skip
    if target.of is None:
        value = low = high = float(found[target.count])
    else:
        count, n = int(found[target.count]), int(found[target.of])
        low, high = wilson(count, n)
        value = count / n
        row |= {"count": count, "of": n, "ci95": [round(low, 3), round(high, 3)]}
    clears = low >= target.target if target.sense == ">=" else high <= target.target
    return row | {"value": round(value, 3), "status": "passed" if clears else "not passed"}


def scoreboard(runs: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Every target whose run is in ``runs``, then the engine's time (reported, no target)."""
    rows = [score(t, runs[t.run]) for t in TARGETS if t.run in runs]
    if "engine/time" in runs:
        engine = runs["engine/time"]
        rows.append({
            "mode": "Engine", "metric": "Time to localize, per 10,000 spans", "run": "engine/time",
            "target": "report only", "value": engine["engine_ms_per_10k_spans"], "unit": "ms",
            "deterministic": engine["deterministic"], "status": "report only",
        })  # fmt: skip
    return rows
