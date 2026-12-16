"""Run Flow's own tests the same way in every project.

Hide the SDK bindings that the project generated, and reuse stable
installed-package metadata without changing native SDK parsing.
"""

from functools import cache
from importlib.abc import MetaPathFinder
from importlib.metadata import packages_distributions
from pathlib import Path
import sys

import pytest

from cli.flow import GENERATED_POLYAPI_NAMESPACES


class NoGeneratedBindings(MetaPathFinder):
    """Answer as a fresh clone does: the SDK has no generated bindings."""

    def __init__(self, names: frozenset[str]) -> None:
        self._names = names
        self._prefixes = tuple(f"{name}." for name in names)

    def hides(self, name: str) -> bool:
        return name in self._names or name.startswith(self._prefixes)

    def find_spec(self, fullname, path=None, target=None):
        if self.hides(fullname):
            raise ModuleNotFoundError(f"No module named {fullname!r}", name=fullname)
        return None


@cache
def generated_bindings(package: Path) -> frozenset[str]:
    """The generated packages in an SDK folder, for example polyapi.vari."""
    return frozenset(
        f"polyapi.{namespace}"
        for namespace in GENERATED_POLYAPI_NAMESPACES
        if (package / namespace).is_dir()
    )


def hide_bindings(monkeypatch, package: Path) -> None:
    import polyapi

    names = generated_bindings(package)
    if not names:
        return
    finder = NoGeneratedBindings(names)
    monkeypatch.setattr(sys, "meta_path", [finder, *sys.meta_path])
    for loaded in [name for name in sys.modules if finder.hides(name)]:
        monkeypatch.delitem(sys.modules, loaded)
    for name in names:
        attribute = name.rpartition(".")[2]
        if attribute in vars(polyapi):
            monkeypatch.delitem(vars(polyapi), attribute)


@pytest.fixture(autouse=True)
def no_generated_bindings(monkeypatch):
    """Flow's tests do not read what the project generated.

    Generated bindings belong to the project, not to Flow. With them, a result
    depends on the project, and the update check cannot open them when a
    context has a name such as "credentials". A test that needs a binding puts
    its own module in ``sys.modules``.
    """
    import polyapi

    hide_bindings(monkeypatch, Path(polyapi.__file__).parent)


@pytest.fixture
def hide_project_bindings(monkeypatch):
    """Hide the generated bindings of the SDK folder that a test names."""
    return lambda package: hide_bindings(monkeypatch, package)


@pytest.fixture(scope="session")
def installed_package_index():
    """The test interpreter's installed distributions do not change mid-suite."""
    return packages_distributions()


@pytest.fixture
def cached_distribution_lookup(monkeypatch, installed_package_index):
    """Keep native SDK parsing, without rescanning site-packages per payload."""
    from polyapi import parser

    def lookup():
        # The stdlib lookup returns fresh mutable containers on every call.
        return {
            name: list(distributions)
            for name, distributions in installed_package_index.items()
        }

    monkeypatch.setattr(parser, "packages_distributions", lookup)
    return lookup
