"""Built-in ``draw_card`` tool handler."""

from __future__ import annotations

from typing import TYPE_CHECKING

from entari_plugin_htmlrender.graphics.layout import (
    CardBlock,
    CardCodeBlock,
    CardImageBlock,
    CardLayoutSpec,
    CardListBlock,
    CardMetricItem,
    CardMetricsBlock,
    CardTextBlock,
    ResolvedTheme,
    layout_card,
)
from entari_plugin_htmlrender.tools.schemas.card import (
    ParsedCardCodeBlock,
    ParsedCardImageBlock,
    ParsedCardListBlock,
    ParsedCardMetricsBlock,
    ParsedCardTextBlock,
    parse_card_arguments,
)

from ._assets import resolve_attachments

if TYPE_CHECKING:
    from collections.abc import Mapping

    from entari_plugin_htmlrender.graphics.primitives import TextMeasurer, VectorScene
    from entari_plugin_htmlrender.tools.budget import DrawingToolBudget
    from entari_plugin_htmlrender.tools.contracts import DrawingToolContext


async def build_card_scene(
    arguments: Mapping[str, object],
    *,
    context: DrawingToolContext,
    budget: DrawingToolBudget,
    default_theme: ResolvedTheme,
    allow_input_images: bool,
    measurer: TextMeasurer,
) -> tuple[VectorScene, str]:
    parsed = parse_card_arguments(arguments)
    theme: ResolvedTheme = (
        (context.theme or default_theme) if parsed.theme == "auto" else parsed.theme
    )

    image_requests: list[tuple[str, str]] = [
        (block.asset_id, f"/blocks/{idx}/asset_id")
        for idx, block in enumerate(parsed.blocks)
        if isinstance(block, ParsedCardImageBlock)
    ]
    resolved_images = await resolve_attachments(
        image_requests,
        context=context,
        budget=budget,
        allow_input_images=allow_input_images,
    )

    layout_blocks: list[CardBlock] = []
    for block in parsed.blocks:
        if isinstance(block, ParsedCardTextBlock):
            layout_blocks.append(CardTextBlock(kind="text", text=block.text))
        elif isinstance(block, ParsedCardListBlock):
            layout_blocks.append(CardListBlock(kind="list", items=block.items))
        elif isinstance(block, ParsedCardMetricsBlock):
            layout_blocks.append(
                CardMetricsBlock(
                    kind="metrics",
                    items=tuple(
                        CardMetricItem(label=m.label, value=m.value, tone=m.tone)
                        for m in block.items
                    ),
                )
            )
        elif isinstance(block, ParsedCardCodeBlock):
            layout_blocks.append(CardCodeBlock(kind="code", text=block.text))
        elif isinstance(block, ParsedCardImageBlock):
            att = resolved_images[block.asset_id]
            layout_blocks.append(
                CardImageBlock(
                    kind="image",
                    asset_id=att.asset_id,
                    data=att.data,
                    natural_width=att.width,
                    natural_height=att.height,
                    caption=block.caption,
                )
            )

    spec = CardLayoutSpec(
        title=parsed.title,
        subtitle=parsed.subtitle,
        blocks=tuple(layout_blocks),
        footer=parsed.footer,
        theme=theme,
        width=min(800, budget.max_output_width),
        max_height=budget.max_output_height,
    )
    return layout_card(spec, measurer)


__all__ = ["build_card_scene"]
