"""Write benchmark numbers into Markdown, so that no number in the docs is typed by hand.

Two kinds of marker, both HTML comments, so they are invisible on GitHub, PyPI and the docs
site and the numbers stay readable in the files themselves:

- a **block**, ``<!-- results: NAME -->`` on a line of its own, then a line
  ``<!-- /results -->``: everything between is replaced by ``blocks[NAME]()`` (a table);
- a **value**, ``<!--= EXPR -->text<!--/=-->`` within a line, after some other text (an HTML
  comment that starts a line ends the paragraph): the text is replaced by
  ``str(eval(EXPR, namespace))``.

``fill`` returns the new text. A file is up to date when filling it changes nothing.
"""

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from tracehound.bench.stats import wilson

BLOCK = re.compile(r"^<!-- results: ([\w-]+) -->\n(.*?)^<!-- /results -->$", re.M | re.S)
VALUE = re.compile(r"<!--= (.+?) -->(.*?)<!--/=-->")


class RenderError(ValueError):
    """A marker that cannot be filled: an unknown block, or an expression that fails."""


def fill(text: str, blocks: Mapping[str, Callable[[], str]], namespace: Mapping[str, object],
         where: str = "<text>") -> str:  # fmt: skip
    """``text`` with every block and value marker filled in.

    >>> fill("Top-1 <!--= 2 * 3 -->5<!--/=-->.", {}, {})
    'Top-1 <!--= 2 * 3 -->6<!--/=-->.'
    """

    def line(match: re.Match[str]) -> str:
        return f"{where}:{text.count(chr(10), 0, match.start()) + 1}"

    def block(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in blocks:
            raise RenderError(f"{line(match)}: no block named {name!r}")
        return f"<!-- results: {name} -->\n\n{blocks[name]().rstrip()}\n\n<!-- /results -->"

    def value(match: re.Match[str]) -> str:
        if not text[text.rfind("\n", 0, match.start()) + 1 : match.start()].strip():
            raise RenderError(f"{line(match)}: a value must not start a line (Markdown would end "
                              "the paragraph there)")  # fmt: skip
        try:
            found = str(eval(match.group(1), dict(namespace)))
        except Exception as error:
            raise RenderError(f"{line(match)}: {match.group(1)!r} failed: {error!r}") from error
        if "\n" in found:
            raise RenderError(f"{line(match)}: {match.group(1)!r} gave more than one line")
        return f"<!--= {match.group(1)} -->{found}<!--/=-->"

    # Values first: they never add a line, so both kinds of error name the line in ``text``.
    return BLOCK.sub(block, VALUE.sub(value, text))


def table(header: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    """A Markdown table.

    >>> print(table(["a", "b"], [[1, "x"]]))
    | a | b |
    |---|---|
    | 1 | x |
    """
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return "\n".join(lines + ["| " + " | ".join(map(str, row)) + " |" for row in rows])


def number(value: float) -> str:
    """A bound of an interval: 0 and 1 exactly, anything else to 3 decimals."""
    return f"{value:g}" if value in (0, 1) else f"{value:.3f}"


@dataclass(frozen=True)
class Count:
    """``k`` of ``n``, in the ways the docs print it.

    >>> c = Count(156, 160)
    >>> str(c), c.of, c.words, c.rate, c.ci
    ('156', '156 / 160', '156 of 160', '0.975', '[0.937, 0.990]')
    >>> c.kci, c.rci
    ('156 [0.937, 0.990]', '0.975 [0.937, 0.990]')
    >>> Count(0, 200).ofci
    '0 / 200 [0, 0.019]'
    """

    k: int
    n: int

    def __str__(self) -> str:
        return f"{self.k:,}"

    @property
    def of(self) -> str:
        return f"{self.k:,} / {self.n:,}"

    @property
    def words(self) -> str:
        return f"{self.k:,} of {self.n:,}"

    @property
    def rate(self) -> str:
        return f"{self.k / self.n:.3f}"

    @property
    def low(self) -> float:
        return wilson(self.k, self.n)[0]

    @property
    def high(self) -> float:
        return wilson(self.k, self.n)[1]

    @property
    def ci(self) -> str:
        return f"[{number(round(self.low, 3))}, {number(round(self.high, 3))}]"

    @property
    def kci(self) -> str:
        return f"{self} {self.ci}"

    @property
    def rci(self) -> str:
        return f"{self.rate} {self.ci}"

    @property
    def ofci(self) -> str:
        return f"{self.of} {self.ci}"

    @property
    def missed(self) -> int:
        return self.n - self.k
