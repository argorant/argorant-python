"""Small synchronous client for the Argorant REST API (v1)."""

from __future__ import annotations

import os
from typing import Any, Optional

import httpx

DEFAULT_BASE_URL = "https://app.argorant.com"
API_KEY_ENV = "ARGORANT_API_KEY"
USER_AGENT = "argorant-python/0.1.0"

SENIORITIES = (
    "Owner", "Founder", "Partner", "C-Level", "VP",
    "Director", "Manager", "Senior", "Entry", "Intern",
)


class ArgorantError(Exception):
    """Raised when the API answers with an error or the key is missing."""

    def __init__(self, message: str, *, status_code: Optional[int] = None,
                 code: Optional[str] = None, details: Optional[dict] = None,
                 request_id: Optional[str] = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details or {}
        self.request_id = request_id

    def __str__(self) -> str:
        parts = [self.message]
        if self.code:
            parts.append(f"(code: {self.code})")
        if self.request_id:
            parts.append(f"[request_id: {self.request_id}]")
        return " ".join(parts)


class ArgorantClient:
    """Client for https://app.argorant.com/api/v1.

    The API key comes from ``api_key`` or the ``ARGORANT_API_KEY`` environment variable.
    """

    def __init__(self, api_key: Optional[str] = None, *, base_url: Optional[str] = None,
                 timeout: float = 70.0, http_client: Optional[httpx.Client] = None) -> None:
        key = api_key or os.environ.get(API_KEY_ENV)
        if not key:
            raise ArgorantError(
                f"No API key. Set {API_KEY_ENV} or pass api_key. "
                "Create a key at app.argorant.com/profile."
            )
        self._api_key = key
        self.base_url = (base_url or os.environ.get("ARGORANT_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self._client = http_client or httpx.Client(timeout=timeout)

    # -- internals -------------------------------------------------------
    def _request(self, method: str, path: str, *, params: Optional[dict] = None,
                 json: Optional[dict] = None) -> dict[str, Any]:
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }
        clean_params = {k: v for k, v in (params or {}).items() if v is not None} or None
        clean_json = {k: v for k, v in json.items() if v is not None} if json is not None else None
        try:
            resp = self._client.request(method, f"{self.base_url}{path}", params=clean_params,
                                        json=clean_json, headers=headers)
        except httpx.HTTPError as exc:  # network problems
            raise ArgorantError(f"Request to Argorant failed: {exc}") from exc
        if resp.status_code >= 400:
            raise self._error_from(resp)
        try:
            return resp.json()
        except ValueError as exc:
            raise ArgorantError("Argorant answered with something that is not JSON.",
                                status_code=resp.status_code) from exc

    @staticmethod
    def _error_from(resp: httpx.Response) -> ArgorantError:
        try:
            body = resp.json()
        except ValueError:
            body = {}
        err = body.get("error") if isinstance(body, dict) else None
        if isinstance(err, dict):
            return ArgorantError(err.get("message") or f"HTTP {resp.status_code}",
                                 status_code=resp.status_code, code=err.get("code"),
                                 details=err.get("details"), request_id=body.get("request_id"))
        return ArgorantError(f"HTTP {resp.status_code} from Argorant", status_code=resp.status_code)

    # -- endpoints -------------------------------------------------------
    def lookup_company(self, domain: str) -> dict[str, Any]:
        """GET /api/v1/companies/lookup: one company by domain, URL or email."""
        return self._request("GET", "/api/v1/companies/lookup", params={"domain": domain})

    def company_people(self, domain: str, *, title: Optional[str] = None,
                       seniority: Optional[str] = None, departments: Optional[str] = None,
                       country: Optional[str] = None, limit: Optional[int] = None) -> dict[str, Any]:
        """GET /api/v1/companies/{domain}/people: people at one company."""
        if seniority is not None and seniority not in SENIORITIES:
            raise ArgorantError(f"seniority must be one of: {', '.join(SENIORITIES)}")
        if limit is not None and not 1 <= int(limit) <= 25:
            raise ArgorantError("limit must be between 1 and 25")
        domain_path = httpx.URL(f"/{domain.strip()}").raw_path.decode()[1:]
        return self._request("GET", f"/api/v1/companies/{domain_path}/people", params={
            "title": title, "seniority": seniority, "departments": departments,
            "country": country, "limit": limit,
        })

    def find_email(self, domain: str, *, first_name: Optional[str] = None,
                   last_name: Optional[str] = None, name: Optional[str] = None,
                   max_wait_seconds: Optional[int] = None) -> dict[str, Any]:
        """POST /api/v1/email-finder/find: work email for a person at a company."""
        if not name and not (first_name and last_name):
            raise ArgorantError("Give name, or first_name and last_name.")
        return self._request("POST", "/api/v1/email-finder/find", json={
            "domain": domain, "first_name": first_name, "last_name": last_name,
            "name": name, "max_wait_seconds": max_wait_seconds,
        })

    def check_email(self, email: str) -> dict[str, Any]:
        """POST /api/v1/verifications/single: check one address."""
        return self._request("POST", "/api/v1/verifications/single", json={"email": email})

    def account(self) -> dict[str, Any]:
        """GET /api/v1/account: account, plan, credits and limits."""
        return self._request("GET", "/api/v1/account")

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "ArgorantClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
