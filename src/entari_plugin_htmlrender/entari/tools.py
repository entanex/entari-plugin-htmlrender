"""Host adapter helpers for exposing HTMLRender drawing tools to LLM/MCP hosts."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from entari_plugin_htmlrender.tools.contracts import (
        DrawingToolContext,
        DrawingToolSet,
    )


def export_tool_definitions(
    tools: DrawingToolSet,
    context: DrawingToolContext | None = None,
) -> list[dict[str, Any]]:
    """Export canonical ``{name, description, inputSchema}`` tool descriptors."""
    return [definition.to_dict() for definition in tools.describe(context)]


def export_openai_tools(
    tools: DrawingToolSet,
    context: DrawingToolContext | None = None,
) -> list[dict[str, Any]]:
    """Export tool definitions in OpenAI Function Calling ``tools`` format."""
    return [definition.to_openai_tool() for definition in tools.describe(context)]


def export_mcp_tools(
    tools: DrawingToolSet,
    context: DrawingToolContext | None = None,
) -> list[dict[str, Any]]:
    """Export tool definitions in Model Context Protocol ``Tool`` format."""
    return [definition.to_mcp_tool() for definition in tools.describe(context)]


__all__ = [
    "export_mcp_tools",
    "export_openai_tools",
    "export_tool_definitions",
]
