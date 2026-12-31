"""Built-in LLM drawing tool registry."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from .builtin import (
    build_canvas_scene,
    build_card_scene,
    build_chart_scene,
    build_diagram_scene,
)
from .contracts import ToolDefinition, ToolName
from .schemas import (
    DRAW_CANVAS_DESCRIPTION,
    DRAW_CARD_DESCRIPTION,
    DRAW_CHART_DESCRIPTION,
    DRAW_CHART_SCHEMA,
    DRAW_DIAGRAM_DESCRIPTION,
    DRAW_DIAGRAM_SCHEMA,
    canvas_schema,
    card_schema,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from entari_plugin_htmlrender.graphics.layout import ResolvedTheme
    from entari_plugin_htmlrender.graphics.primitives import TextMeasurer, VectorScene

    from .budget import DrawingToolBudget
    from .contracts import DrawingToolContext


class SceneBuilder(Protocol):
    async def __call__(
        self,
        arguments: Mapping[str, object],
        *,
        context: DrawingToolContext,
        budget: DrawingToolBudget,
        default_theme: ResolvedTheme,
        allow_input_images: bool,
        measurer: TextMeasurer,
    ) -> tuple[VectorScene, str]: ...


class SchemaFactory(Protocol):
    def __call__(self, *, allow_images: bool) -> dict[str, object]: ...


@dataclass(frozen=True, slots=True)
class RegisteredTool:
    name: ToolName
    description: str
    schema_factory: SchemaFactory
    builder: SceneBuilder

    def definition(self, *, allow_images: bool) -> ToolDefinition:
        return ToolDefinition(
            name=self.name,
            description=self.description,
            input_schema=self.schema_factory(allow_images=allow_images),
        )


def _chart_schema(*, allow_images: bool) -> dict[str, object]:
    del allow_images
    return deepcopy(DRAW_CHART_SCHEMA)


def _diagram_schema(*, allow_images: bool) -> dict[str, object]:
    del allow_images
    return deepcopy(DRAW_DIAGRAM_SCHEMA)


BUILTIN_TOOLS: dict[str, RegisteredTool] = {
    "draw_card": RegisteredTool(
        name="draw_card",
        description=DRAW_CARD_DESCRIPTION,
        schema_factory=card_schema,
        builder=build_card_scene,
    ),
    "draw_chart": RegisteredTool(
        name="draw_chart",
        description=DRAW_CHART_DESCRIPTION,
        schema_factory=_chart_schema,
        builder=build_chart_scene,
    ),
    "draw_diagram": RegisteredTool(
        name="draw_diagram",
        description=DRAW_DIAGRAM_DESCRIPTION,
        schema_factory=_diagram_schema,
        builder=build_diagram_scene,
    ),
    "draw_canvas": RegisteredTool(
        name="draw_canvas",
        description=DRAW_CANVAS_DESCRIPTION,
        schema_factory=canvas_schema,
        builder=build_canvas_scene,
    ),
}


__all__ = ["BUILTIN_TOOLS", "RegisteredTool", "SceneBuilder"]
