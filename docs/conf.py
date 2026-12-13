"""Sphinx configuration for the CauseRank documentation. Pages are Markdown, read through MyST;
the API reference is generated from the NumPy-style docstrings."""

import causerank

project = "CauseRank"
author = "Shan Asif"
copyright = "2026, Shan Asif"
release = version = causerank.__version__

extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx_copybutton",
    "sphinx_design",
    "sphinx_reredirects",
]
source_suffix = {".md": "markdown"}
exclude_patterns = ["_build"]

myst_heading_anchors = 4  # GitHub-style anchors, so "page.md#section" links work
myst_enable_extensions = ["colon_fence"]

autodoc_member_order = "bysource"
autodoc_typehints = "signature"
napoleon_google_docstring = False
napoleon_numpy_docstring = True
napoleon_use_ivar = True  # a class's attributes as one compact list
default_role = "py:obj"  # `name` in a docstring links to that object

html_theme = "pydata_sphinx_theme"
html_title = "CauseRank"
html_baseurl = "https://shanaweb.github.io/causerank/"
html_show_sourcelink = False
html_context = {"default_mode": "light"}
html_theme_options = {
    "logo": {"text": "CauseRank"},
    "github_url": "https://github.com/shanAweb/causerank",
    "icon_links": [
        {
            "name": "PyPI",
            "url": "https://pypi.org/project/causerank/",
            "icon": "fa-brands fa-python",
        }
    ],
    "navbar_align": "left",
    "header_links_before_dropdown": 6,
    "show_toc_level": 2,
    "navigation_with_keys": False,
    "secondary_sidebar_items": ["page-toc"],
}

# Pages moved in 0.1.0a3; links from the 0.1.0a2 PyPI page and elsewhere keep working.
redirects = {
    "getting-started": "getting-started/index.html",
    "guide/explain": "../user-guide/explain.html",
    "guide/guard": "../user-guide/guard.html",
    "guide/simulator": "../user-guide/simulator.html",
    "guide/pipeline-in-python": "../user-guide/pipeline-in-python.html",
    "guide/cli": "../reference/cli.html",
    "guide/incident-format": "../reference/incident-format.html",
    "concepts/detection": "../explanation/detection.html",
    "concepts/traces": "../explanation/traces.html",
    "concepts/ranking": "../explanation/ranking.html",
    "accuracy/index": "../explanation/accuracy.html",
    "accuracy/realism": "../explanation/realism.html",
    "api": "reference/api/index.html",
    "changelog": "release-notes/index.html",
    "roadmap": "release-notes/roadmap.html",
}
