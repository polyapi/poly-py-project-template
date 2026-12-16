"""Check that Flow can plan the deployment of the sample workflow.

The sample artefacts must resolve against the sample functions, and a first
dry run must plan every resource without a write. These tests belong to the
sample workflow: remove them with it.

These checks need no credentials and make no PolyAPI requests.
"""

import copy
from dataclasses import replace
from pathlib import Path

import pytest

from cli import flow

ROOT = Path(__file__).resolve().parents[4]
SAMPLE = ROOT / "workflows/src/sample_workflow"


class FakeClient:
    def __init__(self, responses=None):
        self.responses = responses or {}
        self.calls = []

    def request(self, method, path, **kwargs):
        self.calls.append((method, path, kwargs))
        if method != "GET":
            return {"id": "created"}
        if path not in self.responses:
            raise AssertionError(f"Unexpected GET {path}")
        return copy.deepcopy(self.responses[path])

    @property
    def writes(self):
        return [call for call in self.calls if call[0] != "GET"]


@pytest.fixture
def settings(tmp_path, monkeypatch, sample_namespace):
    monkeypatch.setenv("POLYAPI_NAMESPACE", "example")
    args = flow.CliArgs(False, False, False, False, (), None, False)
    config = replace(
        flow.build_config(tmp_path, args),
        repo_root=ROOT,
        namespace=sample_namespace,
        namespaces=(sample_namespace,),
    )
    return config, args, flow.Logger(False), flow.Summary()


def function_registry(config, args, logger):
    registry = flow.FunctionRegistry()
    for spec in flow.load_function_specs(config, args, logger):
        registry.upsert(
            spec.function_type,
            {"id": spec.name, "name": spec.name, "context": spec.context},
        )
    return registry


def test_sample_artefacts_resolve_using_the_sample_functions(
    settings, sample_namespace
):
    config, args, logger, _ = settings
    registry = function_registry(config, args, logger)
    for item in flow.load_artifact_files(config, args, config.variable_globs):
        payload = flow.build_variable_payload(item.path, item.data)
        assert payload["secrecy"] in {"NONE", "SECRET", "OBSCURED"}
        if payload["secrecy"] == "SECRET":
            assert payload["value"] == {}
    webhooks = {}
    for item in flow.load_artifact_files(config, args, config.webhook_globs):
        payload = flow.build_webhook_payload(item.path, item.data, registry)
        assert payload["securityFunctions"][0]["id"] == "validate_motd_payload"
        assert payload["requirePolyApiKey"]
        webhooks[(payload["context"], payload["name"])] = {**payload, "id": "webhook"}
    for item in flow.load_artifact_files(config, args, config.trigger_globs):
        spec = flow.build_trigger_spec(item.path, item.data, registry, webhooks)
        assert spec["create_payload"]["destination"]["serverFunctionId"]
    for item in flow.load_artifact_files(config, args, config.job_globs):
        payload = flow.build_job_payload(item.path, item.data, registry)
        assert not payload["enabled"]
        assert payload["functions"][0]["eventPayload"]["mood"] == "wise"
    for item in flow.extra_resource_files(config, args, "ai-functions"):
        tools = [
            {
                "id": name,
                "name": name,
                "context": f"{sample_namespace}.sample_workflow",
            }
            for name in ("searchLocations", "getCurrentWeather")
        ]
        payload = flow.resolve_ai_payload(item.data, tools, [], config)
        assert payload["enabled"]
        assert {tool["id"] for tool in payload["toolFunctions"]} == {
            "searchLocations",
            "getCurrentWeather",
        }
        assert all(
            argument["source"] in {"ai", "hardcoded"}
            for tool in payload["toolFunctions"]
            for argument in tool["argumentConfig"]
        )


def test_sample_webhook_keeps_its_declared_schema(settings):
    config, args, logger, _ = settings
    registry = function_registry(config, args, logger)
    item = flow.load_artifact_files(config, args, config.webhook_globs)[0]
    payload = flow.build_webhook_payload(item.path, item.data, registry)
    assert payload["eventPayloadTypeSchema"] == item.data["eventPayloadTypeSchema"]
    flow.validate_endpoint_payload("CreateWebhookHandleDto", payload)
    flow.validate_endpoint_payload("UpdateWebhookHandleDto", payload)


def test_first_deployment_dry_run_resolves_local_functions_webhook_and_job(settings):
    config, args, logger, summary = settings
    args = replace(args, dry_run=True, path_filters=(SAMPLE,))
    registry = flow.FunctionRegistry()
    client = FakeClient(
        {
            "/functions/server": [],
            "/functions/client": [],
            "/specs": [],
            "/webhooks": [],
            "/triggers": [],
            "/jobs": [],
        }
    )
    registry, changed = flow.sync_functions(
        client=client,
        config=config,
        cli_args=args,
        logger=logger,
        summary=summary,
        resume_state=flow.ResumeState(config.repo_root, load=False),
    )
    webhooks = flow.sync_webhooks(
        client=client,
        config=config,
        cli_args=args,
        logger=logger,
        summary=summary,
        function_registry=registry,
        resume_state=flow.ResumeState(config.repo_root, load=False),
    )
    flow.sync_triggers(
        client=client,
        config=config,
        cli_args=args,
        logger=logger,
        summary=summary,
        function_registry=registry,
        webhook_index=webhooks,
        otp_manager=flow.OtpManager(False),
        resume_state=flow.ResumeState(config.repo_root, load=False),
    )
    flow.sync_jobs(
        client=client,
        config=config,
        cli_args=args,
        logger=logger,
        summary=summary,
        function_registry=registry,
        resume_state=flow.ResumeState(config.repo_root, load=False),
    )
    assert changed
    assert summary.functions.created == 4
    assert (
        summary.webhooks.created == 1
        # The webhook binds motd_server directly; only the error trigger remains.
        and summary.triggers.created == 1
        and summary.jobs.created == 1
    )
    assert not flow.summary_has_incomplete_work(summary)
    assert not client.writes


def test_weather_dry_run_resolves_owned_tools_without_a_secret(
    settings, sample_namespace
):
    config, args, logger, summary = settings
    args = replace(args, dry_run=True, path_filters=(SAMPLE,))
    responses = {
        f"/functions/{kind}{suffix}": []
        for kind in ("api", "server", "client")
        for suffix in ("", "/tenant", "/public")
    }
    responses.update({"/functions/ai": [], "/variables": []})
    responses["/functions/api"] = [
        {
            "id": name,
            "context": f"{sample_namespace}.sample_workflow",
            "name": name,
        }
        for name in ("searchLocations", "getCurrentWeather")
    ]
    client = FakeClient(responses)
    assert flow.sync_ai_functions(client, config, args, logger, summary)
    assert summary.ai_functions.created == 1
    assert not client.writes
