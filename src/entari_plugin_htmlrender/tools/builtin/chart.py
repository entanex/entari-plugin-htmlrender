"""Built-in ``draw_chart`` tool handler."""

from __future__ import annotations

from typing import TYPE_CHECKING

from entari_plugin_htmlrender.graphics.layout import (
    ChartLayoutSpec,
    ResolvedTheme,
    layout_chart,
)
from entari_plugin_htmlrender.tools.schemas.chart import parse_chart_arguments

if TYPE_CHECKING:
    from collections.abc import Mapping

    from entari_plugin_htmlrender.graphics.primitives import TextMeasurer, VectorScene
    from entari_plugin_htmlrender.tools.budget import DrawingToolBudget
    from entari_plugin_htmlrender.tools.contracts import DrawingToolContext


async def build_chart_scene(
    arguments: Mapping[str, object],
    *,
    context: DrawingToolContext,
    budget: DrawingToolBudget,
    default_theme: ResolvedTheme,
    allow_input_images: bool,
    measurer: TextMeasurer,
) -> tuple[VectorScene, str]:
    del allow_input_images
    parsed = parse_chart_arguments(arguments)
    theme: ResolvedTheme = (
        (context.theme or default_theme) if parsed.theme == "auto" else parsed.theme
    )
    spec = ChartLayoutSpec(
        title=parsed.title,
        kind=parsed.kind,
        labels=parsed.labels,
        series=parsed.series,
        unit=parsed.unit,
        theme=theme,
        width=min(960, budget.max_output_width),
        height=min(540, budget.max_output_height),
    )
    return layout_chart(spec, measurer)


__all__ = ["build_chart_scene"]
