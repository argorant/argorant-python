import json

import pytest

pytest.importorskip("langchain_core")

from argorant.langchain import (  # noqa: E402
    ArgorantCheckEmailTool,
    ArgorantFindEmailTool,
    ArgorantToolkit,
)


def test_toolkit_has_five_tools(client):
    tools = ArgorantToolkit(client=client).get_tools()
    assert [t.name for t in tools] == [
        "argorant_lookup_company", "argorant_company_people", "argorant_find_email",
        "argorant_check_email", "argorant_account",
    ]
    assert all(t.description for t in tools)


def test_find_email_tool_invoke(client, recorder):
    tool = ArgorantFindEmailTool(client=client)
    out = json.loads(tool.invoke({"domain": "amazon.com", "name": "Jane Doe"}))
    assert out["email"] == "jane.doe@amazon.com"
    assert json.loads(recorder.requests[0].content) == {"domain": "amazon.com", "name": "Jane Doe"}


def test_people_tool_schema(client):
    tool = ArgorantToolkit(client=client).get_tools()[1]
    props = tool.args_schema.model_json_schema()["properties"]
    assert {"domain", "title", "seniority", "departments", "country", "limit"} <= set(props)


def test_api_error_becomes_tool_message(client):
    out = ArgorantCheckEmailTool(client=client).invoke({"email": "broke@x.com"})
    assert "Not enough credits" in out


def test_account_tool_no_args(client):
    tool = ArgorantToolkit(client=client).get_tools()[4]
    assert json.loads(tool.invoke({}))["credits"]["available"] == 10
