"""Authorization policy for built-in LLM drawing tools."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from .contracts import ALL_BUILTIN_TOOL_NAMES, ToolName

if TYPE_CHECKING:
    from entari_plugin_htmlrender.graphics.models import GraphicsBackendName


@dataclass(frozen=True, slots=True)
class DrawingToolPolicy:
    """Host-configured permissions for built-in LLM drawing tools."""

    enabled: bool = False
    allowed_tools: tuple[ToolName, ...] = ALL_BUILTIN_TOOL_NAMES
    allow_input_images: bool = True
    default_theme: Literal["light", "dark"] = "light"
    preferred_backend: GraphicsBackendName | None = None

    def allows_tool(self, name: str) -> bool:
        return self.enabled and name in self.allowed_tools


__all__ = ["DrawingToolPolicy"]
