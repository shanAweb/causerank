"""The benchmark suite: run names, results.json, merging, staleness and the scoreboard."""

import ast
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from tracehound.bench import localization, suite
from tracehound.bench.fingerprint import canonical, fingerprint, modules
from tracehound.bench.scoreboard import TARGETS, score, scoreboard
from tracehound.bench.suite import BY_NAME, RUNS, Run, assemble, merge

SNIPPET = '''
"""A module."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Box[T]:
    """A box."""
    value: T

    def show(self, width: int = 3) -> str:
        return f"{self.value!r:>{width}}" + str([x * 2 for x in range(width) if x])

async def wait(*args: int, **kwargs: str) -> None:
    match args:
        case (1, *rest):
            lambda: rest
'''


def test_the_fingerprint_ignores_comments_docstrings_layout_and_the_version(tmp_path: Path) -> None:
    package = tmp_path / "tracehound"
    package.mkdir()
    (package / "__init__.py").write_text('__version__ = "1"\n')
    (package / "a.py").write_text('"""Doc."""\n\ndef f(x):\n    return x + 1\n')
    before = fingerprint(package, "tracehound.a")
    (package / "__init__.py").write_text('"""The package."""\n__version__ = "2"\n')
    (package / "a.py").write_text(
        '"""Other doc."""\n\n\ndef f(x):  # note\n    """Adds one."""\n    return (x\n'
        "            + 1)\n"
    )
    assert fingerprint(package, "tracehound.a") == before
    (package / "a.py").write_text("def f(x):\n    return x + 2\n")
    assert fingerprint(package, "tracehound.a") != before


def test_the_fingerprint_covers_what_the_suite_imports_wherever_the_import_is(
    tmp_path: Path,
) -> None:
    package = tmp_path / "tracehound"
    (package / "sub").mkdir(parents=True)
    (package / "__init__.py").write_text("")
    (package / "sub" / "__init__.py").write_text("")
    (package / "sub" / "b.py").write_text("class B: ...\n")
    (package / "a.py").write_text("def f():\n    from tracehound.sub import b, B\n    import os\n")
    (package / "cli.py").write_text("import tracehound.a\n")
    found = sorted(p.relative_to(package).as_posix() for p in modules(package, "tracehound.a"))
    assert found == ["__init__.py", "a.py", "sub/__init__.py", "sub/b.py"]


def test_the_fingerprint_is_the_same_on_every_supported_python() -> None:
    # CI runs this on 3.12, 3.13 and 3.14: their ast.dump differ, the canonical form must not.
    text = canonical(ast.parse(SNIPPET))
    assert "A box" not in text and "type_params=[TypeVar(name='T')]" in text
    digest = hashlib.sha256(text.encode()).hexdigest()
    assert digest == "3846e66681d977899a7ca111a3d5bb56fc6a366a1d9714e206777d2eac7c22b6"


def test_run_names_are_unique_and_readable() -> None:
    assert len(BY_NAME) == len(RUNS) == 26
    assert Run("guard", "all", baseline_runs=5).name == "guard/all-5-runs"
    assert Run("explain", "clean", 15.0, True).name == "explain/clean-metrics-only-15s"
    assert Run("engine").name == "engine/time"


def test_execute_drops_timings_measured_under_parallel_load(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    found = {"rankers": {}, "engine_ms_median": 80.0, "engine_ms_per_10k_spans_median": 50.0}
    monkeypatch.setattr(localization, "benchmark", lambda *args, **kwargs: found)
    assert suite.execute(Run("explain", "all")) == {"rankers": {}}


def explain_all(top1: int) -> dict[str, Any]:
    return {"rankers": {"walk": {"top1": top1, "top3": 157, "mrr": 0.977, "incidents": 160}}}


def test_results_hold_the_runs_in_suite_order_with_their_scoreboard() -> None:
    results = assemble({"guard/all": {"recall": 198, "false_positives": 0, "groups": 200},
                        "explain/all": explain_all(156)}, code="abc")  # fmt: skip
    assert list(results["runs"]) == ["explain/all", "guard/all"]
    assert results["engine_fingerprint"] == "abc"
    assert [row["status"] for row in results["scoreboard"]] == ["passed"] * 5


def test_merging_joins_runs_of_the_same_code_and_refuses_anything_else() -> None:
    first = assemble({"explain/all": explain_all(156)}, code="abc")
    second = assemble({"guard/all": {"recall": 198, "false_positives": 0, "groups": 200}}, "abc")
    assert set(merge([first, second])["runs"]) == {"explain/all", "guard/all"}
    with pytest.raises(ValueError, match="engine_fingerprint"):
        merge([first, assemble({}, code="other")])
    with pytest.raises(ValueError, match="two different results for explain/all"):
        merge([first, assemble({"explain/all": explain_all(150)}, code="abc")])


def test_check_says_whether_results_came_from_this_code(tmp_path: Path) -> None:
    path = tmp_path / "results.json"
    path.write_text(json.dumps({"engine_fingerprint": fingerprint()}))
    assert suite.main(["--check", str(path)]) == 0
    path.write_text(json.dumps({"engine_fingerprint": "old"}))
    assert suite.main(["--check", str(path)]) == 1


def test_a_target_is_passed_only_when_its_whole_interval_clears_it() -> None:
    top1 = TARGETS[0]
    # The specification's own example: 0.78 of 120 is over 0.75, but its interval is not.
    assert score(top1, {"rankers": {"walk": {"top1": 94, "incidents": 120}}})["status"] == (
        "not passed"
    )
    false_positives = TARGETS[4]
    assert score(false_positives, {"false_positives": 2, "groups": 200})["status"] == "passed"
    assert score(false_positives, {"false_positives": 7, "groups": 200})["ci95"] == [0.017, 0.07]


def test_the_scoreboard_reports_engine_time_without_a_target() -> None:
    engine = {"engine_ms_per_10k_spans": 42.0, "deterministic": True}
    (row,) = scoreboard({"engine/time": engine})
    assert (row["value"], row["status"], row["deterministic"]) == (42.0, "report only", True)


def test_engine_timing_reports_every_stage_and_checks_determinism() -> None:
    from tracehound.bench.timing import timing

    found: dict[str, Any] = timing(incidents=1, repeats=1)
    stages = ("tree_ms", "detect_ms", "localize_ms", "detect_alone_ms", "detect_metrics_only_ms")
    assert all(found[stage] > 0 for stage in stages) and found["deterministic"] is True
    assert found["engine_ms"] >= found["tree_ms"] and found["spans_median"] > 10_000
    assert set(found["simulation"]) == {"requests", "traces", "spans", "simulate_s", "save_s",
                                        "bytes"}  # fmt: skip
