"""A fingerprint of the code that produced a set of benchmark results.

It covers the modules the benchmark suite runs: ``tracehound.bench.suite`` and every module
of the package it imports, directly or through others, wherever the import statement is.
Code it never imports (the command line, the docs tooling) does not count. It hashes each
module's syntax tree, so comments, formatting, docstrings and the version number do not change
it, but any change to what the code does does. The tree is written out the same way on every
supported Python version, so the fingerprint is the same on all of them.
"""

import ast
import hashlib
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
_DOCUMENTED = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)


def fingerprint(root: Path = PACKAGE, start: str = "tracehound.bench.suite") -> str:
    """SHA-256 over the canonical syntax trees of ``start`` and the modules it imports."""
    digest = hashlib.sha256()
    for path, tree in sorted(modules(root, start).items()):
        digest.update(f"{path.relative_to(root).as_posix()}\0{canonical(tree)}\0".encode())
    return digest.hexdigest()


def modules(root: Path, start: str) -> dict[Path, ast.Module]:
    """The parsed modules under ``root`` (the package ``root.name``) that ``start`` needs:
    the ones it imports, their parent packages, and so on."""
    found: dict[Path, ast.Module] = {}
    todo = [start]
    while todo:
        name = todo.pop()
        path = _path(root, name)
        if path is None or path in found:
            continue
        tree = found[path] = ast.parse(path.read_text(encoding="utf-8"))
        parts = name.split(".")
        todo += [".".join(parts[:i]) for i in range(1, len(parts))]
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                todo += [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                todo += [node.module, *(f"{node.module}.{alias.name}" for alias in node.names)]
    return found


def _path(root: Path, name: str) -> Path | None:
    """The file of module ``name`` if it is in the package, else None."""
    package, *rest = name.split(".")
    if package != root.name:
        return None
    candidates = [root.joinpath(*rest, "__init__.py")]
    if rest:
        candidates.insert(0, root.joinpath(*rest[:-1], rest[-1] + ".py"))
    return next((path for path in candidates if _is_file(path)), None)


def _is_file(path: Path) -> bool:
    """Whether ``path`` is a file, with exactly this name: on a case-insensitive file system
    ``detect/Anomaly.py`` would otherwise be found for the class ``tracehound.detect.Anomaly``."""
    return path.is_file() and path.name in {entry.name for entry in path.parent.iterdir()}


def canonical(node: object) -> str:
    """The tree as text, without docstrings, empty fields or ``__version__``.

    >>> canonical(ast.parse("'Doc.'\\n__version__ = '1'\\nx = 1  # note"))
    "Module(body=[Assign(targets=[Name(id='x',ctx=Store())],value=Constant(value=1))])"
    """
    if isinstance(node, list):
        return "[" + ",".join(canonical(item) for item in node if not _ignored(item)) + "]"
    if not isinstance(node, ast.AST):
        return repr(node)
    fields = []
    for name in node._fields:
        value = getattr(node, name, None)
        if name == "body" and isinstance(node, _DOCUMENTED) and value and _is_docstring(value[0]):
            value = value[1:]
        if value is None or value == []:
            continue
        fields.append(f"{name}={canonical(value)}")
    return f"{type(node).__name__}({','.join(fields)})"


def _is_docstring(statement: ast.stmt) -> bool:
    if not isinstance(statement, ast.Expr) or not isinstance(statement.value, ast.Constant):
        return False
    return isinstance(statement.value.value, str)


def _ignored(item: object) -> bool:
    """``__version__ = ...``: releasing a version does not change what the code does."""
    if not isinstance(item, ast.Assign) or len(item.targets) != 1:
        return False
    target = item.targets[0]
    return isinstance(target, ast.Name) and target.id == "__version__"
