"""Flow's own tests give the same result in every project."""

import importlib

import polyapi
import pytest


def test_flow_tests_do_not_load_the_bindings_a_project_generated(
    tmp_path, monkeypatch, hide_project_bindings
):
    # A project generated variables in a context named "credentials".
    package = tmp_path / "polyapi"
    for folder in ("vari", "vari/example", "vari/example/credentials"):
        (package / folder).mkdir(parents=True)
        (package / folder / "__init__.py").write_text(
            "raise RuntimeError('A Flow test loaded the project bindings')\n"
        )
    monkeypatch.setattr(polyapi, "__path__", [*polyapi.__path__, str(package)])

    hide_project_bindings(package)

    for name in ("polyapi.vari", "polyapi.vari.example.credentials"):
        with pytest.raises(ModuleNotFoundError) as error:
            importlib.import_module(name)
        assert error.value.name == "polyapi.vari"
    # The modules of the SDK itself stay available.
    assert importlib.import_module("polyapi.parser")
