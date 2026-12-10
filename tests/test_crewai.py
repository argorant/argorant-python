import json

import pytest

pytest.importorskip("crewai")

from argorant.crewai import ArgorantLookupCompanyTool, argorant_tools  # noqa: E402


def test_tool_set(client):
    tools = argorant_tools(client)
    assert len(tools) == 5
    assert tools[0].name == "argorant_lookup_company"


def test_lookup_run(client):
    out = json.loads(ArgorantLookupCompanyTool(client=client).run(domain="shopify.com"))
    assert out["company"]["company_name"] == "Shopify"


def test_error_is_text(client):
    tool = argorant_tools(client)[3]
    assert "Not enough credits" in tool.run(email="broke@x.com")
