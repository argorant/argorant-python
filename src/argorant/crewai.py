"""CrewAI tools for Argorant. Install with ``pip install "argorant[crewai]"``."""

from __future__ import annotations

from typing import Any, Optional

try:
    from crewai.tools import BaseTool
except ImportError as exc:  # pragma: no cover
    raise ImportError('CrewAI tools need crewai: pip install "argorant[crewai]"') from exc

from pydantic import ConfigDict, Field

from argorant._specs import TOOL_SPECS, ToolSpec, run_spec
from argorant.client import ArgorantClient, ArgorantError


class _ArgorantCrewTool(BaseTool):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    client: ArgorantClient = Field(default=None, exclude=True)  # type: ignore[assignment]
    _spec: ToolSpec

    def __init__(self, client: Optional[ArgorantClient] = None, **kwargs: Any) -> None:
        super().__init__(client=client or ArgorantClient(), **kwargs)

    def _run(self, **kwargs: Any) -> str:
        try:
            return run_spec(self._spec, self.client, kwargs)
        except ArgorantError as exc:
            return f"Argorant error: {exc}"


def _make(spec: ToolSpec) -> type[_ArgorantCrewTool]:
    return type(
        f"Argorant{spec.class_name}CrewTool",
        (_ArgorantCrewTool,),
        {
            "__annotations__": {"name": str, "description": str, "args_schema": type},
            "name": spec.name,
            "description": spec.description,
            "args_schema": spec.args_schema,
            "_spec": spec,
            "__module__": __name__,
            "__doc__": spec.description,
        },
    )


ArgorantLookupCompanyTool = _make(TOOL_SPECS[0])
ArgorantCompanyPeopleTool = _make(TOOL_SPECS[1])
ArgorantFindEmailTool = _make(TOOL_SPECS[2])
ArgorantCheckEmailTool = _make(TOOL_SPECS[3])
ArgorantAccountTool = _make(TOOL_SPECS[4])

_ALL = (ArgorantLookupCompanyTool, ArgorantCompanyPeopleTool, ArgorantFindEmailTool,
        ArgorantCheckEmailTool, ArgorantAccountTool)


def argorant_tools(client: Optional[ArgorantClient] = None) -> list[BaseTool]:
    """All Argorant tools for a CrewAI agent, sharing one client."""
    shared = client or ArgorantClient()
    return [cls(client=shared) for cls in _ALL]


__all__ = [
    "argorant_tools",
    "ArgorantLookupCompanyTool",
    "ArgorantCompanyPeopleTool",
    "ArgorantFindEmailTool",
    "ArgorantCheckEmailTool",
    "ArgorantAccountTool",
]
