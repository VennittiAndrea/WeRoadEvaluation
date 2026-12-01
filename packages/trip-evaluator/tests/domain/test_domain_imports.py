import ast
import sys
from collections.abc import Iterator
from pathlib import Path

import trip_evaluator.domain

DOMAIN_ROOT = Path(trip_evaluator.domain.__file__).parent


def imported_modules(source: Path) -> Iterator[tuple[int, str]]:
    for node in ast.walk(ast.parse(source.read_text(encoding="utf-8"), str(source))):
        if isinstance(node, ast.Import):
            yield from ((node.lineno, alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            yield node.lineno, node.module


# mutmut runs the tests against a rewritten copy of the source that imports this.
MUTMUT_INSTRUMENTATION = "mutmut.mutation.trampoline"


def is_allowed(module: str) -> bool:
    return (
        module.partition(".")[0] in sys.stdlib_module_names
        or module == "trip_evaluator.domain"
        or module.startswith("trip_evaluator.domain.")
        or module == MUTMUT_INSTRUMENTATION
    )


def test_nfr_1_1_the_domain_imports_only_the_standard_library_and_itself() -> None:
    sources = sorted(DOMAIN_ROOT.rglob("*.py"))
    violations = [
        f"{source.relative_to(DOMAIN_ROOT)}:{line} imports {module}"
        for source in sources
        for line, module in imported_modules(source)
        if not is_allowed(module)
    ]

    assert sources
    assert violations == []


def test_the_check_recognises_a_forbidden_import(tmp_path: Path) -> None:
    module = tmp_path / "bad.py"
    module.write_text(
        "import os\nimport requests\nfrom trip_evaluator.application import x\n"
        "from trip_evaluator.domain.money import Money\n"
        "from mutmut.mutation.trampoline import MutantDict\nimport mutmut\n",
        encoding="utf-8",
    )

    assert [found for found in imported_modules(module) if not is_allowed(found[1])] == [
        (2, "requests"),
        (3, "trip_evaluator.application"),
        (6, "mutmut"),
    ]
