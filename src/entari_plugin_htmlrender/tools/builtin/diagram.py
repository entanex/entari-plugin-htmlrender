"""Built-in ``draw_diagram`` tool handler."""

from __future__ import annotations

from typing import TYPE_CHECKING

from entari_plugin_htmlrender.graphics.layout import (
    DiagramLayoutSpec,
    ResolvedTheme,
    layout_diagram,
)
from entari_plugin_htmlrender.tools.schemas.diagram import parse_diagram_arguments

if TYPE_CHECKING:
    from collections.abc import Mapping

    from entari_plugin_htmlrender.graphics.primitives import TextMeasurer, VectorScene
    from entari_plugin_htmlrender.tools.budget import DrawingToolBudget
    from entari_plugin_htmlrender.tools.contracts import DrawingToolContext


async def build_diagram_scene(
    arguments: Mapping[str, object],
    *,
    context: DrawingToolContext,
    budget: DrawingToolBudget,
    default_theme: ResolvedTheme,
    allow_input_images: bool,
    measurer: TextMeasurer,
) -> tuple[VectorScene, str]:
    del allow_input_images
    parsed = parse_diagram_arguments(arguments)
    theme: ResolvedTheme = (
        (context.theme or default_theme) if parsed.theme == "auto" else parsed.theme
    )
    spec = DiagramLayoutSpec(
        title=parsed.title,
        direction=parsed.direction,
        nodes=parsed.nodes,
        edges=parsed.edges,
        theme=theme,
        max_width=budget.max_output_width,
        max_height=budget.max_output_height,
        max_pixels=budget.max_output_pixels,
    )
    return layout_diagram(spec, measurer)


__all__ = ["build_diagram_scene"]
