"""Shared tool definitions used by the LangChain and CrewAI integrations."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable, Literal, Optional, Type

from pydantic import BaseModel, Field

from argorant.client import ArgorantClient

Seniority = Literal["Owner", "Founder", "Partner", "C-Level", "VP",
                    "Director", "Manager", "Senior", "Entry", "Intern"]


class LookupCompanyInput(BaseModel):
    domain: str = Field(description="Company website domain, e.g. shopify.com. A URL or an email at the company also works.")


class CompanyPeopleInput(BaseModel):
    domain: str = Field(description="Company website domain, e.g. hubspot.com.")
    title: Optional[str] = Field(default=None, description="Job title words to match, e.g. 'head of sales'.")
    seniority: Optional[Seniority] = Field(default=None, description="Seniority level to filter by.")
    departments: Optional[str] = Field(default=None, description="Department to filter by, e.g. Sales or Engineering.")
    country: Optional[str] = Field(default=None, description="Country to filter by.")
    limit: Optional[int] = Field(default=None, ge=1, le=25, description="How many people to return, 1 to 25.")


class FindEmailInput(BaseModel):
    domain: str = Field(description="Company domain, e.g. amazon.com. A URL or an email at the company also works.")
    first_name: Optional[str] = Field(default=None, description="First name of the person.")
    last_name: Optional[str] = Field(default=None, description="Last name of the person.")
    name: Optional[str] = Field(default=None, description="Full name, instead of first_name and last_name.")


class CheckEmailInput(BaseModel):
    email: str = Field(description="The email address to check.")


class AccountInput(BaseModel):
    pass


@dataclass(frozen=True)
class ToolSpec:
    class_name: str
    name: str
    description: str
    args_schema: Type[BaseModel]
    call: Callable[..., dict[str, Any]]


TOOL_SPECS: tuple[ToolSpec, ...] = (
    ToolSpec(
        "LookupCompany", "argorant_lookup_company",
        "Look up one company by its domain and get firmographics: name, description, "
        "industry, employee range, revenue band, founding year and location.",
        LookupCompanyInput,
        lambda c, **kw: c.lookup_company(**kw),
    ),
    ToolSpec(
        "CompanyPeople", "argorant_company_people",
        "List people who work at a company, filtered by title, seniority, department or "
        "country. Returns titles, seniority and whether a work email is on file.",
        CompanyPeopleInput,
        lambda c, **kw: c.company_people(**kw),
    ),
    ToolSpec(
        "FindEmail", "argorant_find_email",
        "Find the work email of a person at a company from their name and the company "
        "domain. Returns the email, a status and a confidence score.",
        FindEmailInput,
        lambda c, **kw: c.find_email(**kw),
    ),
    ToolSpec(
        "CheckEmail", "argorant_check_email",
        "Check whether one email address is deliverable before you send to it.",
        CheckEmailInput,
        lambda c, **kw: c.check_email(**kw),
    ),
    ToolSpec(
        "Account", "argorant_account",
        "Show the Argorant account behind the API key: plan, available credits and limits.",
        AccountInput,
        lambda c, **kw: c.account(),
    ),
)


def run_spec(spec: ToolSpec, client: ArgorantClient, kwargs: dict[str, Any]) -> str:
    """Call the API for one tool and return compact JSON text for the model."""
    args = {k: v for k, v in kwargs.items() if v is not None}
    return json.dumps(spec.call(client, **args), ensure_ascii=False)
