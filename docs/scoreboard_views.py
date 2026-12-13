"""The names that value markers in the docs can use, over the runs of ``results.json``.

``ex``, ``dt`` and ``gd`` hold the Explain, Detect and Guard runs: ``ex.all`` is
``explain/all`` and ``gd.all_5_runs`` is ``guard/all-5-runs``. ``engine`` is ``engine/time``.
Rates are ``Count`` objects (``.of``, ``.words``, ``.rate``, ``.ci``, ``.kci``, ``.rci``,
``.ofci``). ``claim(condition)`` shows nothing, and fails if a sentence no longer holds.
"""

from collections.abc import Iterable, Mapping
from typing import Any

from tracehound.bench.render import Count


def listing(items: Iterable[object]) -> str:
    """'a', 'a and b', 'a, b and c'."""
    words = [str(item) for item in items]
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def claim(holds: bool) -> str:
    """Nothing, if a statement in the prose still holds for the results; else an error."""
    if not holds:
        raise AssertionError("the sentence around this marker no longer matches results.json")
    return ""


def ms(value: float) -> str:
    """A time in milliseconds, to the precision a reader can use."""
    return f"{value:.0f} ms" if value >= 10 else f"{value:.1f} ms"


def fraction(text: str) -> Count:
    """``"141/144"`` as a Count."""
    k, n = text.split("/")
    return Count(int(k), int(n))


class Ranker:
    """One ranker of an Explain run: the blame walk or a baseline."""

    def __init__(self, found: Mapping[str, Any]) -> None:
        n = found["incidents"]
        self.top1, self.top3 = Count(found["top1"], n), Count(found["top3"], n)
        self.mrr = f"{found['mrr']:.3f}"
        self.absent: int = found["absent"]


class Explain(Ranker):
    """An Explain run: the walk's ranking (``top1``...), its baselines, healthy runs, verdicts."""

    def __init__(self, found: Mapping[str, Any]) -> None:
        super().__init__(found["rankers"]["walk"])
        self.found = found
        self.onset, self.reversed = (Ranker(found["rankers"][k]) for k in ("onset", "reversed"))
        healthy = found["healthy"]
        self.healthy = Count(healthy["with_hypothesis"], healthy["runs"])
        self.alarms: list[dict[str, Any]] = healthy["alarms"]
        verdict = found["verdict"]
        self.false_incidents = Count(verdict["healthy"]["incident"], healthy["runs"])
        self.called = Count(verdict["incidents"]["incident"], self.top1.n)
        self.nothing_found: int = verdict["incidents"]["none"]
        self.ranked_not_called: int = verdict["cause_ranked_but_not_incident"]
        self.misses: list[dict[str, Any]] = found["walk_missed_runs"]
        self.ranked_lower = sum(m["rank"] is not None for m in self.misses)

    def by(self, key: str) -> Count:
        """Top-1 of one group or fault kind, or of incidents whose cause was (un)traced."""
        return fraction(self.found["walk_top1_by"][key])


class Faults:
    """One group of a Detect run: faults that last, or faults that end."""

    def __init__(self, found: Mapping[str, Any]) -> None:
        self.found = found
        self.cause = Count(found["cause_found"], found["incidents"])
        self.traces_only: int = found["found_by"]["traces_only"]
        self.misses: list[dict[str, Any]] = found["missed_runs"]
        self.step: dict[str, float] = found["onset_error_s"]["step"]
        self.ramp: dict[str, float] = found["onset_error_s"]["ramp"]

    def kind(self, name: str) -> Count:
        return fraction(self.found["by_kind"][name])


class Detect:
    """A Detect run: false alarms on healthy runs, and causes flagged by group and kind."""

    def __init__(self, found: Mapping[str, Any]) -> None:
        healthy = found["healthy"]
        self.healthy = Count(healthy["flagged"], healthy["runs"])
        self.alarms: list[dict[str, Any]] = healthy["alarms"]
        self.lasting, self.ending = Faults(found["faulted"]), Faults(found["ending"])

    def kind(self, name: str) -> Count:
        """Causes of one kind flagged, lasting and ending faults together."""
        a, b = self.lasting.kind(name), self.ending.kind(name)
        return Count(a.k + b.k, a.n + b.n)


class Guard:
    """A Guard run: false positives, regressions caught and the right service named first."""

    def __init__(self, found: Mapping[str, Any]) -> None:
        n = found["groups"]
        self.fp = Count(found["false_positives"], n)
        self.recall, self.named = Count(found["recall"], n), Count(found["named_first"], n)
        self.fp_checks: list[str] = found["false_positive_checks"]
        self.by_service = {s: fraction(c) for s, c in found["recall_by_service"].items()}
        self.missed_in = [s for s, c in self.by_service.items() if c.missed]


class Engine:
    """``engine/time``: stage times in one process, and the machine they were measured on."""

    def __init__(self, found: Mapping[str, Any]) -> None:
        self.found = found
        self.incidents: int = found["incidents"]
        self.repeats: int = found["repeats"]
        self.spans = f"{round(found['spans_median'], -3):,}"
        self.deterministic: bool = found["deterministic"]
        self.total, self.per_10k = ms(found["engine_ms"]), ms(found["engine_ms_per_10k_spans"])
        machine = found["machine"]
        self.machine = f"{machine['system']} {machine['machine']}, {machine['processor']}"
        self.python = machine["python"]

    def __getattr__(self, stage: str) -> str:
        """``engine.tree`` is ``tree_ms`` as text: "29 ms"."""
        try:
            return ms(self.found[f"{stage}_ms"])
        except KeyError:
            raise AttributeError(f"no time {stage!r}") from None


class Runs:
    """The runs of one benchmark, by attribute: ``all_15s`` is ``<bench>/all-15s``."""

    def __init__(self, bench: str, runs: Mapping[str, Any], view: type) -> None:
        prefix = f"{bench}/"
        mine = {k.removeprefix(prefix): v for k, v in runs.items() if k.startswith(prefix)}
        self._runs = {name: view(found) for name, found in mine.items()}

    def __getattr__(self, name: str) -> Any:
        try:
            return self._runs[name.replace("_", "-")]
        except KeyError:
            raise AttributeError(f"no run {name!r}") from None


JUDGED = ("clean", "skew", "parallel", "untraced", "queueing", "unrelated", "all", "clean-15s",
          "all-15s")  # fmt: skip


def namespace(results: Mapping[str, Any]) -> dict[str, object]:
    """``judged`` holds the Explain runs whose verdicts the docs report, in table order."""
    runs = results["runs"]
    ex = Runs("explain", runs, Explain)
    return {
        "ex": ex,
        "judged": [getattr(ex, name.replace("-", "_")) for name in JUDGED],
        "dt": Runs("detect", runs, Detect),
        "gd": Runs("guard", runs, Guard),
        "engine": Engine(runs["engine/time"]),
        "board": {row["metric"]: row for row in results["scoreboard"]},
        "claim": claim,
        "listing": listing,
        "ms": ms,
        "Count": Count,
    }
