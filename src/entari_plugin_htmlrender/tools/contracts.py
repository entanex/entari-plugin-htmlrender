"""Framework- and provider-neutral contracts for LLM drawing tools."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal, Protocol, TypeAlias, runtime_checkable

from .errors import ToolErrorCode, clamp_message, clamp_path

if TYPE_CHECKING:
    from collections.abc import Collection, Mapping

    from entari_plugin_htmlrender.rendering.artifacts import RenderedImage

ToolName: TypeAlias = Literal[
    "draw_card",
    "draw_chart",
    "draw_diagram",
    "draw_canvas",
]

ALL_BUILTIN_TOOL_NAMES: tuple[ToolName, ...] = (
    "draw_card",
    "draw_chart",
    "draw_diagram",
    "draw_canvas",
)


@dataclass(frozen=True, slots=True)
class ToolDefinition:
    """Provider-neutral JSON Schema descriptor for one drawing tool."""

    name: ToolName
    description: str
    input_schema: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        """Return the canonical ``{name, description, inputSchema}`` mapping."""
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": deepcopy(self.input_schema),
        }

    def to_openai_tool(self) -> dict[str, Any]:
        """Convert to OpenAI Function Calling ``tools`` entry format."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": deepcopy(self.input_schema),
            },
        }

    def to_mcp_tool(self) -> dict[str, Any]:
        """Convert to Model Context Protocol ``Tool`` descriptor format."""
        return self.to_dict()


@dataclass(frozen=True, slots=True)
class ToolResultSuccess:
    """Structured receipt returned to the LLM after host attachment succeeds."""

    asset_id: str
    width: int
    height: int
    alt: str
    mime_type: Literal["image/png"] = "image/png"
    ok: Literal[True] = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": True,
            "asset_id": self.asset_id,
            "mime_type": self.mime_type,
            "width": self.width,
            "height": self.height,
            "alt": self.alt,
        }


@dataclass(frozen=True, slots=True)
class ToolResultError:
    """Structured, model-actionable error returned when tool invocation fails."""

    code: ToolErrorCode
    path: str
    message: str
    retryable: bool
    ok: Literal[False] = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "path", clamp_path(self.path))
        object.__setattr__(self, "message", clamp_message(self.message))

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": False,
            "code": self.code,
            "path": self.path,
            "message": self.message,
            "retryable": self.retryable,
        }


ToolResultPayload: TypeAlias = ToolResultSuccess | ToolResultError


@dataclass(frozen=True, slots=True)
class ToolInvocationResult:
    """Combined result separating the model receipt from the host image bytes."""

    payload: ToolResultPayload
    image: RenderedImage | None = None
    alt: str | None = None

    @property
    def ok(self) -> bool:
        return self.payload.ok

    def to_dict(self) -> dict[str, Any]:
        """Return the model-facing JSON-serializable tool result."""
        return self.payload.to_dict()


@runtime_checkable
class DrawingToolContext(Protocol):
    """Host-injected authorization, theme, and attachment boundary for one call."""

    @property
    def session_id(self) -> str: ...

    @property
    def call_id(self) -> str | None: ...

    @property
    def turn_id(self) -> str | None: ...

    @property
    def theme(self) -> Literal["light", "dark"] | None: ...

    @property
    def allowed_tools(self) -> Collection[str] | None: ...

    @property
    def supports_attachments(self) -> bool: ...

    @property
    def supports_input_images(self) -> bool: ...

    async def resolve_image(self, asset_id: str) -> bytes | None: ...

    async def attach(self, image: RenderedImage, alt: str) -> str: ...


@runtime_checkable
class DrawingToolSet(Protocol):
    """Caller-facing facade for describing and invoking built-in drawing tools."""

    def describe(
        self, context: DrawingToolContext | None = None
    ) -> tuple[ToolDefinition, ...]: ...

    async def invoke(
        self,
        name: str,
        arguments: Mapping[str, object],
        *,
        context: DrawingToolContext,
    ) -> ToolInvocationResult: ...


__all__ = [
    "ALL_BUILTIN_TOOL_NAMES",
    "DrawingToolContext",
    "DrawingToolSet",
    "ToolDefinition",
    "ToolInvocationResult",
    "ToolName",
    "ToolResultError",
    "ToolResultPayload",
    "ToolResultSuccess",
]
