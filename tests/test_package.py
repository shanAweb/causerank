"""Packaging contract: version, typing marker, stage layout and the lean-core rule."""

import importlib
import subprocess
import sys
from importlib import metadata, resources

import pytest

import causerank

STAGE_PACKAGES = [
    "ingest",
    "detect",
    "correlate",
    "graph",
    "localize",
    "report",
    "regression",
    "sim",
    "bench",
]

# Heavy libraries the package must never import: a plain install needs only numpy, scipy
# and networkx.
OPTIONAL_HEAVY_MODULES = ["sklearn", "pandas"]


def test_version_matches_installed_metadata() -> None:
    assert causerank.__version__ == metadata.version("causerank")


def test_py_typed_marker_is_shipped() -> None:
    assert resources.files("causerank").joinpath("py.typed").is_file()


@pytest.mark.parametrize("name", STAGE_PACKAGES)
def test_stage_package_is_importable_and_documented(name: str) -> None:
    module = importlib.import_module(f"causerank.{name}")
    assert module.__doc__, f"causerank.{name} needs a docstring explaining its stage"


def test_core_import_does_not_pull_optional_heavy_deps() -> None:
    # A fresh interpreter, so modules imported by pytest itself cannot leak in.
    imports = "; ".join(f"import causerank.{name}" for name in STAGE_PACKAGES)
    probe = f"import sys, causerank; {imports}; print(','.join(sorted(sys.modules)))"
    loaded = (
        subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, check=True)
        .stdout.strip()
        .split(",")
    )
    leaked = [m for m in OPTIONAL_HEAVY_MODULES if m in loaded]
    assert leaked == [], f"core import pulled optional deps: {leaked}"


def test_importing_causerank_loads_the_pipeline_only_when_explain_is_called() -> None:
    probe = "import sys, causerank; print('networkx' in sys.modules, 'scipy' in sys.modules)"
    done = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, check=True)
    assert done.stdout.split() == ["False", "False"]


def test_explain_at_the_top_level_uses_the_measured_defaults() -> None:
    import inspect

    from causerank.localize import ALPHA
    from causerank.report import explain

    top, inner = inspect.signature(causerank.explain), inspect.signature(explain)
    assert top.parameters["alpha"].default == inner.parameters["alpha"].default == ALPHA


def test_the_source_archive_lists_what_it_may_contain() -> None:
    # Hatchling only honours .gitignore: without an explicit list, files kept out of git by
    # .git/info/exclude (local notes) would be published in the source archive.
    import tomllib
    from pathlib import Path

    config = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text())
    listed = config["tool"]["hatch"]["build"]["targets"]["sdist"]["only-include"]
    assert sorted(listed) == ["LICENSE", "README.md", "pyproject.toml", "src/causerank", "tests"]
