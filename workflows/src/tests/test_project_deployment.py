"""Check what this repository deploys through Flow.

Every local input must pass preflight, and every function must keep its SDK
contract. These tests belong to the project, not to Flow: `flow self-update`
replaces `cli/`, and it never changes this folder. Update the expected values
here when you add, remove or change a function.

These checks need no credentials and make no PolyAPI requests.
"""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from cli import flow

ROOT = Path(__file__).resolve().parents[3]
FUNCTION_COUNT = 7


@pytest.fixture
def settings(tmp_path, monkeypatch):
    monkeypatch.setenv("POLYAPI_NAMESPACE", "example")
    args = flow.CliArgs(False, False, False, False, (), None, False)
    return flow.build_config(tmp_path, args), args, flow.Logger(False), flow.Summary()


def test_all_project_inputs_pass_preflight(monkeypatch, sample_namespace):
    monkeypatch.setenv("POLYAPI_NAMESPACE", sample_namespace)
    monkeypatch.delenv("POLYAPI_NAMESPACES", raising=False)
    args = flow.CliArgs(True, False, False, False, (), None, False)
    config = flow.build_config(ROOT, args)
    result = flow.validate_local_artifacts(config, args, flow.Logger(False))
    assert result.invalid_paths == ()
    flow.validate_local_namespace(config, result, flow.Logger(False))


def test_every_project_function_builds_with_real_sdk_parser(
    monkeypatch, sample_namespace
):
    monkeypatch.setenv("POLYAPI_NAMESPACE", sample_namespace)
    args = flow.CliArgs(True, False, False, False, (), None, False)
    config = flow.build_config(ROOT, args)
    specs = flow.load_function_specs(config, args, flow.Logger(False))
    assert len(specs) == FUNCTION_COUNT
    flow.validate_local_namespace(config, args, flow.Logger(False))
    for spec in specs:
        payload = flow.build_function_payload(spec)
        assert payload["name"] == spec.name
        assert payload["language"] == "python"
        assert payload["returnType"]


def test_all_project_functions_build_with_the_pinned_python_parser(
    settings, sample_namespace
):
    config, args, logger, _ = settings
    config = replace(
        config,
        repo_root=ROOT,
        namespace=sample_namespace,
        namespaces=(sample_namespace,),
    )
    specs = flow.load_function_specs(config, args, logger)
    assert len(specs) == FUNCTION_COUNT
    for spec in specs:
        payload = flow.build_function_payload(spec)
        assert payload["name"] == spec.name and payload["language"] == "python"
        assert payload["context"] == spec.context


def test_maintained_functions_emit_native_sdk_boundary_contracts(
    monkeypatch, sample_namespace
):
    monkeypatch.setenv("POLYAPI_NAMESPACE", sample_namespace)
    monkeypatch.delenv("POLYAPI_NAMESPACES", raising=False)
    monkeypatch.setattr(flow, "get_execution_api_key", lambda: None)
    args = flow.parse_args(["push", "--types", "functions", "--dry-run"])
    config = flow.build_config(ROOT, args)
    specs = flow.load_function_specs(config, args, flow.Logger(False))
    contexts = flow.build_local_func_context(specs)
    expected = {
        "motd_client": (["string"], "string", None),
        "motd_server": (
            ["object", "object", "object"],
            None,
            {"statusCode": "integer", "message": "string"},
        ),
        "motd_error_handler": (["object"], None, {"message": "string"}),
        "validate_motd_payload": (["object", "object", "object"], "boolean", None),
        "log": (["string", "string", "string", "object"], "boolean", None),
        "send_alert": (None, "boolean", None),
        "error_alerts": (["object"], None, {"notified": "boolean"}),
    }
    assert {spec.name for spec in specs} == set(expected)
    for spec in specs:
        payload = flow.build_function_payload(spec, contexts)
        argument_types, return_type, fields = expected[spec.name]
        assert payload["returnType"] != "any", spec.name
        assert all(arg["type"] != "any" for arg in payload["arguments"]), spec.name
        if argument_types:
            assert [
                arg["type"] for arg in payload["arguments"]
            ] == argument_types, spec.name
        if return_type:
            assert payload["returnType"] == return_type, spec.name
        if fields:
            schema = payload["returnTypeSchema"]
            assert {
                key: value["type"] for key, value in schema["properties"].items()
            } == fields
            assert set(schema["required"]) == set(fields)
        if spec.name == "send_alert":
            schema = json.loads(payload["arguments"][0]["typeSchema"])
            assert schema["properties"]["message"]["type"] == "string"
            assert schema["required"] == ["message"]
