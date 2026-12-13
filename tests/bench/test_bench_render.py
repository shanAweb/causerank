"""Filling benchmark numbers into Markdown: blocks, values, errors and number formats."""

import pytest

from tracehound.bench.render import Count, RenderError, fill, number, table

PAGE = """# Accuracy

<!-- results: headline -->
| old | table |
<!-- /results -->

Top-1 is <!--= top1.rci -->0.5 [0, 1]<!--/=--> and MRR <!--= mrr -->0<!--/=-->.
"""


def blocks() -> dict[str, object]:
    return {"headline": lambda: table(["Metric", "Value"], [["Top-1", "0.975"]])}


def test_blocks_and_values_are_filled_in_and_the_markers_kept() -> None:
    filled = fill(PAGE, blocks(), {"top1": Count(156, 160), "mrr": 0.977})  # type: ignore[arg-type]
    assert filled == (
        "# Accuracy\n\n<!-- results: headline -->\n\n| Metric | Value |\n|---|---|\n"
        "| Top-1 | 0.975 |\n\n<!-- /results -->\n\n"
        "Top-1 is <!--= top1.rci -->0.975 [0.937, 0.990]<!--/=--> and MRR <!--= mrr -->0.977"
        "<!--/=-->.\n"
    )


def test_filling_twice_changes_nothing_so_the_check_is_a_comparison() -> None:
    namespace = {"top1": Count(156, 160), "mrr": 0.977}
    once = fill(PAGE, blocks(), namespace)  # type: ignore[arg-type]
    assert fill(once, blocks(), namespace) == once  # type: ignore[arg-type]


def test_an_unknown_block_names_the_file_and_line() -> None:
    with pytest.raises(RenderError, match=r"docs/a\.md:3: no block named 'headline'"):
        fill(PAGE, {}, {"top1": Count(1, 2), "mrr": 0}, where="docs/a.md")


def test_a_failing_expression_names_the_file_and_line() -> None:
    with pytest.raises(RenderError, match=r"docs/a\.md:7: 'top1\.rci' failed: NameError"):
        fill(PAGE, blocks(), {"mrr": 0}, where="docs/a.md")  # type: ignore[arg-type]


def test_a_block_end_must_start_its_own_line() -> None:
    text = "<!-- results: headline -->\nkept <!-- /results -->\n"
    assert fill(text, blocks(), {}) == text  # type: ignore[arg-type]


def test_counts_print_as_counts_rates_and_wilson_intervals() -> None:
    assert Count(200, 200).kci == "200 [0.981, 1]"
    assert Count(1, 200).ofci == "1 / 200 [0.001, 0.028]"
    assert Count(29_721, 30_000).of == "29,721 / 30,000"
    assert Count(198, 200).missed == 2
    assert [number(0), number(1.0), number(0.99)] == ["0", "1", "0.990"]


def test_a_value_must_not_start_a_line_because_markdown_would_end_the_paragraph() -> None:
    with pytest.raises(RenderError, match=r"a\.md:2: a value must not start a line"):
        fill("Top-1 is\n  <!--= 1 -->1<!--/=--> here.\n", {}, {}, where="a.md")
    assert fill("Top-1 is\nnow <!--= 1 -->0<!--/=-->.\n", {}, {}) == (
        "Top-1 is\nnow <!--= 1 -->1<!--/=-->.\n"
    )
