"""Built-in ``draw_canvas`` tool handler."""

from __future__ import annotations

from typing import TYPE_CHECKING

from entari_plugin_htmlrender.graphics.layout import (
    CanvasArrowElement,
    CanvasElement,
    CanvasEllipseElement,
    CanvasImageElement,
    CanvasLayoutSpec,
    CanvasLineElement,
    CanvasRectElement,
    CanvasTextElement,
    ResolvedTheme,
    layout_canvas,
)
from entari_plugin_htmlrender.tools.errors import budget_exceeded
from entari_plugin_htmlrender.tools.schemas.canvas import (
    ParsedArrowElement,
    ParsedEllipseElement,
    ParsedImageElement,
    ParsedLineElement,
    ParsedRectElement,
    ParsedTextElement,
    parse_canvas_arguments,
)

from ._assets import resolve_attachments

if TYPE_CHECKING:
    from collections.abc import Mapping

    from entari_plugin_htmlrender.graphics.primitives import TextMeasurer, VectorScene
    from entari_plugin_htmlrender.tools.budget import DrawingToolBudget
    from entari_plugin_htmlrender.tools.contracts import DrawingToolContext


async def build_canvas_scene(
    arguments: Mapping[str, object],
    *,
    context: DrawingToolContext,
    budget: DrawingToolBudget,
    default_theme: ResolvedTheme,
    allow_input_images: bool,
    measurer: TextMeasurer,
) -> tuple[VectorScene, str]:
    parsed = parse_canvas_arguments(arguments)
    if len(parsed.elements) > budget.max_elements:
        raise budget_exceeded(
            f"画布图元数量 ({len(parsed.elements)}) 超出上限 ({budget.max_elements})。",
            path="/elements",
        )
    if (
        parsed.width > budget.max_output_width
        or parsed.height > budget.max_output_height
        or parsed.width * parsed.height > budget.max_output_pixels
    ):
        raise budget_exceeded(
            f"画布尺寸 ({parsed.width}×{parsed.height}) 超出像素或宽高预算。",
            path="",
        )

    theme: ResolvedTheme = (
        (context.theme or default_theme) if parsed.theme == "auto" else parsed.theme
    )

    image_requests: list[tuple[str, str]] = [
        (el.asset_id, f"/elements/{idx}/asset_id")
        for idx, el in enumerate(parsed.elements)
        if isinstance(el, ParsedImageElement)
    ]
    resolved_images = await resolve_attachments(
        image_requests,
        context=context,
        budget=budget,
        allow_input_images=allow_input_images,
    )

    elements: list[CanvasElement] = []
    for el in parsed.elements:
        if isinstance(el, ParsedRectElement):
            elements.append(
                CanvasRectElement(
                    kind="rect",
                    x=el.x,
                    y=el.y,
                    width=el.width,
                    height=el.height,
                    fill=el.fill,
                    radius=el.radius,
                )
            )
        elif isinstance(el, ParsedEllipseElement):
            elements.append(
                CanvasEllipseElement(
                    kind="ellipse",
                    x=el.x,
                    y=el.y,
                    width=el.width,
                    height=el.height,
                    fill=el.fill,
                )
            )
        elif isinstance(el, ParsedLineElement):
            elements.append(
                CanvasLineElement(
                    kind="line",
                    points=el.points,
                    color=el.color,
                    stroke=el.stroke,
                )
            )
        elif isinstance(el, ParsedArrowElement):
            elements.append(
                CanvasArrowElement(
                    kind="arrow",
                    points=el.points,
                    color=el.color,
                    stroke=el.stroke,
                )
            )
        elif isinstance(el, ParsedTextElement):
            elements.append(
                CanvasTextElement(
                    kind="text",
                    x=el.x,
                    y=el.y,
                    width=el.width,
                    height=el.height,
                    text=el.text,
                    size=el.size,
                    color=el.color,
                    align=el.align,
                    bold=el.bold,
                )
            )
        elif isinstance(el, ParsedImageElement):
            att = resolved_images[el.asset_id]
            elements.append(
                CanvasImageElement(
                    kind="image",
                    x=el.x,
                    y=el.y,
                    width=el.width,
                    height=el.height,
                    asset_id=att.asset_id,
                    data=att.data,
                    fit=el.fit,
                )
            )

    spec = CanvasLayoutSpec(
        width=parsed.width,
        height=parsed.height,
        background=parsed.background,
        elements=tuple(elements),
        theme=theme,
    )
    return layout_canvas(spec, measurer)


__all__ = ["build_canvas_scene"]
