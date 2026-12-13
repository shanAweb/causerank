"""Fill every benchmark number in the README and the docs from ``results.json``.

    python docs/scoreboard.py           rewrite the files that are out of date
    python docs/scoreboard.py --check   exit 1 if any file is out of date (CI does this)

Tables are blocks between ``<!-- results: NAME -->`` and ``<!-- /results -->`` lines (made in
``scoreboard_tables.py``); single numbers are values, ``<!--= EXPR -->text<!--/=-->``, with
the names of ``scoreboard_views.py``. Release notes are records of what changed when, so they
are never filled. If ``results.json`` was written by other code than this checkout's, both
modes say so; ``--check`` then fails only with ``--fresh`` (the release workflow).
"""

import argparse
import json
import os
import sys
from pathlib import Path

from scoreboard_tables import blocks
from scoreboard_views import namespace

from tracehound.bench.fingerprint import fingerprint
from tracehound.bench.render import BLOCK, RenderError, fill

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results.json"


def pages() -> list[Path]:
    found = sorted((ROOT / "docs").rglob("*.md"))
    skip = {"_build", "release-notes"}
    return [ROOT / "README.md", *(path for path in found if not skip & set(path.parts))]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python docs/scoreboard.py")
    parser.add_argument("--check", action="store_true", help="change nothing; exit 1 if stale")
    parser.add_argument("--fresh", action="store_true", help="also fail if results.json is old")
    args = parser.parse_args(argv)
    results = json.loads(RESULTS.read_text())
    tables, names = blocks(results), namespace(results)
    out_of_date, used = [], set()
    for path in pages():
        text = path.read_text(encoding="utf-8")
        where = path.relative_to(ROOT).as_posix()
        try:
            filled = fill(text, tables, names, where)
        except RenderError as error:
            print(f"error: {error}")
            return 2
        used |= {match.group(1) for match in BLOCK.finditer(text)}
        if filled != text:
            out_of_date.append(where)
            if not args.check:
                path.write_text(filled, encoding="utf-8")
    unused = sorted(set(tables) - used)
    if unused:
        print(f"error: no page shows the tables {', '.join(unused)}")
        return 2
    old = results["engine_fingerprint"] != fingerprint()
    if old:
        message = "results.json was written by other code: run the benchmark suite again"
        prefix = "::warning::" if os.environ.get("GITHUB_ACTIONS") else "warning: "
        print(prefix + message)
    verb = "out of date" if args.check else "updated"
    for where in out_of_date:
        print(f"{verb}: {where}")
    return 1 if args.check and (out_of_date or (old and args.fresh)) else 0


if __name__ == "__main__":
    sys.exit(main())
