import json

import httpx
import pytest

from argorant import ArgorantClient

RESPONSES = {
    ("GET", "/api/v1/companies/lookup"): {"domain": "shopify.com", "found": True,
                                          "company": {"company_name": "Shopify", "company_domain": "shopify.com"}},
    ("GET", "/api/v1/companies/hubspot.com/people"): {"company_domain": "hubspot.com", "people_count": 1,
                                                      "people": [{"title": "VP Sales", "seniority": "VP"}]},
    ("POST", "/api/v1/email-finder/find"): {"status": "valid", "found": True,
                                            "email": "jane.doe@amazon.com", "confirmed": True, "confidence": 95},
    ("POST", "/api/v1/verifications/single"): {"email": "jane.doe@amazon.com", "status": "valid", "deliverable": True},
    ("GET", "/api/v1/account"): {"email": "you@example.com", "credits": {"available": 10}},
}


class Recorder:
    def __init__(self):
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.headers.get("authorization") != "Bearer ag_live_test":
            return httpx.Response(401, json={"error": {"code": "unauthorized",
                                  "message": "The API key is missing, wrong or revoked.", "details": {}},
                                  "request_id": "req_test"})
        if request.url.path == "/api/v1/verifications/single" and json.loads(request.content)["email"] == "broke@x.com":
            return httpx.Response(402, json={"error": {"code": "insufficient_credits",
                                  "message": "Not enough credits.", "details": {}}, "request_id": "req_402"})
        body = RESPONSES.get((request.method, request.url.path))
        if body is None:
            return httpx.Response(404, json={"error": {"code": "not_found", "message": "Not found."}})
        return httpx.Response(200, json=body)


@pytest.fixture
def recorder():
    return Recorder()


@pytest.fixture
def client(recorder):
    return ArgorantClient("ag_live_test", http_client=httpx.Client(transport=httpx.MockTransport(recorder)))


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    monkeypatch.delenv("ARGORANT_API_KEY", raising=False)
    monkeypatch.delenv("ARGORANT_BASE_URL", raising=False)
