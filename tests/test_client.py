import json

import httpx
import pytest

from argorant import ArgorantClient, ArgorantError


def test_missing_key_raises():
    with pytest.raises(ArgorantError, match="ARGORANT_API_KEY"):
        ArgorantClient()


def test_key_from_env(monkeypatch, recorder):
    monkeypatch.setenv("ARGORANT_API_KEY", "ag_live_test")
    c = ArgorantClient(http_client=httpx.Client(transport=httpx.MockTransport(recorder)))
    assert c.account()["email"] == "you@example.com"
    assert recorder.requests[0].headers["authorization"] == "Bearer ag_live_test"
    assert str(recorder.requests[0].url).startswith("https://app.argorant.com/api/v1/account")


def test_lookup_company(client, recorder):
    out = client.lookup_company("shopify.com")
    assert out["company"]["company_name"] == "Shopify"
    assert recorder.requests[0].url.params["domain"] == "shopify.com"


def test_company_people_filters(client, recorder):
    out = client.company_people("hubspot.com", seniority="VP", limit=3)
    assert out["people"][0]["seniority"] == "VP"
    params = recorder.requests[0].url.params
    assert params["seniority"] == "VP" and params["limit"] == "3" and "title" not in params


def test_company_people_bad_input(client):
    with pytest.raises(ArgorantError):
        client.company_people("hubspot.com", seniority="Boss")
    with pytest.raises(ArgorantError):
        client.company_people("hubspot.com", limit=99)


def test_find_email_body(client, recorder):
    out = client.find_email("amazon.com", first_name="Jane", last_name="Doe")
    assert out["email"] == "jane.doe@amazon.com"
    req = recorder.requests[0]
    assert req.method == "POST"
    assert json.loads(req.content) == {"domain": "amazon.com", "first_name": "Jane", "last_name": "Doe"}


def test_find_email_needs_name(client):
    with pytest.raises(ArgorantError, match="name"):
        client.find_email("amazon.com", first_name="Jane")


def test_check_email(client):
    assert client.check_email("jane.doe@amazon.com")["deliverable"] is True


def test_api_error_is_mapped(client):
    with pytest.raises(ArgorantError) as info:
        client.check_email("broke@x.com")
    err = info.value
    assert err.status_code == 402 and err.code == "insufficient_credits" and err.request_id == "req_402"


def test_wrong_key(recorder):
    c = ArgorantClient("ag_live_wrong", http_client=httpx.Client(transport=httpx.MockTransport(recorder)))
    with pytest.raises(ArgorantError) as info:
        c.account()
    assert info.value.code == "unauthorized"
