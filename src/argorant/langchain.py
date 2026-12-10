"""LangChain tools for Argorant. Install with ``pip install "argorant[langchain]"``."""

from __future__ import annotations

from typing import Any, Optional

try:
    from langchain_core.tools import BaseTool, BaseToolkit, ToolException
except ImportError as exc:  # pragma: no cover
    raise ImportError('LangChain tools need langchain-core: pip install "argorant[langchain]"') from exc

from pydantic import ConfigDict, Field

from argorant._specs import TOOL_SPECS, ToolSpec, run_spec
from argorant.client import ArgorantClient, ArgorantError


class _ArgorantTool(BaseTool):
    """Base class: holds the client and turns API errors into tool errors."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    client: ArgorantClient = Field(default=None, exclude=True)  # type: ignore[assignment]
    handle_tool_error: bool = True
    _spec: ToolSpec

    def __init__(self, client: Optional[ArgorantClient] = None, **kwargs: Any) -> None:
        super().__init__(client=client or ArgorantClient(), **kwargs)

    def _run(self, *args: Any, run_manager: Any = None, **kwargs: Any) -> str:
        try:
            return run_spec(self._spec, self.client, kwargs)
        except ArgorantError as exc:
            raise ToolException(str(exc)) from exc


def _make(spec: ToolSpec) -> type[_ArgorantTool]:
    cls = type(
        f"Argorant{spec.class_name}Tool",
        (_ArgorantTool,),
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
    return cls


ArgorantLookupCompanyTool = _make(TOOL_SPECS[0])
ArgorantCompanyPeopleTool = _make(TOOL_SPECS[1])
ArgorantFindEmailTool = _make(TOOL_SPECS[2])
ArgorantCheckEmailTool = _make(TOOL_SPECS[3])
ArgorantAccountTool = _make(TOOL_SPECS[4])

_ALL = (ArgorantLookupCompanyTool, ArgorantCompanyPeopleTool, ArgorantFindEmailTool,
        ArgorantCheckEmailTool, ArgorantAccountTool)


class ArgorantToolkit(BaseToolkit):
    """All Argorant tools, sharing one client."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    client: ArgorantClient = Field(default=None)  # type: ignore[assignment]

    def __init__(self, client: Optional[ArgorantClient] = None, **kwargs: Any) -> None:
        super().__init__(client=client or ArgorantClient(), **kwargs)

    def get_tools(self) -> list[BaseTool]:
        return [cls(client=self.client) for cls in _ALL]


__all__ = [
    "ArgorantToolkit",
    "ArgorantLookupCompanyTool",
    "ArgorantCompanyPeopleTool",
    "ArgorantFindEmailTool",
    "ArgorantCheckEmailTool",
    "ArgorantAccountTool",
]
