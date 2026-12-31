"""Auto-layout engine for ``draw_card``."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import TYPE_CHECKING, Literal, TypeAlias

from entari_plugin_htmlrender.graphics.primitives import (
    DrawCommand,
    DrawEllipse,
    DrawImage,
    DrawRect,
    DrawText,
    VectorScene,
)

from .text import measure_lines, wrap_text
from .theme import LayoutOverflow, ResolvedTheme, SemanticTone, palette_for

if TYPE_CHECKING:
    from entari_plugin_htmlrender.graphics.primitives import TextMeasurer


@dataclass(frozen=True, slots=True)
class CardTextBlock:
    kind: Literal["text"]
    text: str


@dataclass(frozen=True, slots=True)
class CardListBlock:
    kind: Literal["list"]
    items: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CardMetricItem:
    label: str
    value: str
    tone: SemanticTone = "normal"


@dataclass(frozen=True, slots=True)
class CardMetricsBlock:
    kind: Literal["metrics"]
    items: tuple[CardMetricItem, ...]


@dataclass(frozen=True, slots=True)
class CardImageBlock:
    kind: Literal["image"]
    asset_id: str
    data: bytes
    natural_width: int
    natural_height: int
    caption: str | None = None


@dataclass(frozen=True, slots=True)
class CardCodeBlock:
    kind: Literal["code"]
    text: str


CardBlock: TypeAlias = (
    CardTextBlock | CardListBlock | CardMetricsBlock | CardImageBlock | CardCodeBlock
)


@dataclass(frozen=True, slots=True)
class CardLayoutSpec:
    title: str
    subtitle: str | None
    blocks: tuple[CardBlock, ...]
    footer: str | None
    theme: ResolvedTheme
    width: int = 800
    max_height: int = 4096


def _truncate_alt(text: str, limit: int = 250) -> str:
    clean = " ".join(text.split())
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1].rstrip() + "…"


def _build_card_alt(spec: CardLayoutSpec) -> str:
    parts: list[str] = [spec.title]
    if spec.subtitle:
        parts.append(spec.subtitle)
    for block in spec.blocks:
        if isinstance(block, CardMetricsBlock):
            metrics = "、".join(f"{item.label} {item.value}" for item in block.items)
            parts.append(metrics)
        elif isinstance(block, CardListBlock):
            parts.append(f"共 {len(block.items)} 条列表项")
        elif isinstance(block, CardTextBlock):
            parts.append(block.text[:48])
        elif isinstance(block, CardCodeBlock):
            parts.append("代码片段")
        elif isinstance(block, CardImageBlock):
            parts.append(block.caption or "附带图片")
    return _truncate_alt("；".join(parts))


def layout_card(
    spec: CardLayoutSpec,
    measurer: TextMeasurer,
) -> tuple[VectorScene, str]:
    """Compute a complete VectorScene and factual alt text for a card."""
    palette = palette_for(spec.theme)
    width = spec.width
    outer_margin = 24.0
    card_pad_x = 36.0
    card_pad_y = 32.0
    content_x = outer_margin + card_pad_x
    content_w = float(width) - 2.0 * content_x
    cursor_y = outer_margin + card_pad_y

    commands: list[DrawCommand] = []

    def check_height(current_bottom: float, path: str) -> None:
        projected = math.ceil(current_bottom + card_pad_y + outer_margin)
        if projected > spec.max_height:
            raise LayoutOverflow(
                f"卡片高度超出上限 ({spec.max_height}px)，请精简内容或拆分卡片。",
                path=path,
            )

    # Title
    title_size = 30
    title_lines = wrap_text(spec.title, content_w, measurer, size=title_size, bold=True)
    _, title_h = measure_lines(title_lines, measurer, size=title_size, bold=True)
    commands.append(
        DrawText(
            x=content_x,
            y=cursor_y,
            width=content_w,
            height=title_h,
            lines=title_lines,
            size=title_size,
            color=palette.text_primary,
            bold=True,
        )
    )
    cursor_y += title_h

    # Subtitle
    if spec.subtitle:
        cursor_y += 6.0
        sub_size = 17
        sub_lines = wrap_text(spec.subtitle, content_w, measurer, size=sub_size)
        _, sub_h = measure_lines(sub_lines, measurer, size=sub_size)
        commands.append(
            DrawText(
                x=content_x,
                y=cursor_y,
                width=content_w,
                height=sub_h,
                lines=sub_lines,
                size=sub_size,
                color=palette.text_secondary,
            )
        )
        cursor_y += sub_h

    cursor_y += 18.0
    commands.append(
        DrawRect(
            x=content_x,
            y=cursor_y,
            width=content_w,
            height=1.5,
            fill=palette.grid,
        )
    )
    cursor_y += 22.0
    check_height(cursor_y, "/title")

    # Blocks
    block_gap = 22.0
    for idx, block in enumerate(spec.blocks):
        block_path = f"/blocks/{idx}"
        if idx > 0:
            cursor_y += block_gap

        if isinstance(block, CardTextBlock):
            body_size = 17
            lines = wrap_text(block.text, content_w, measurer, size=body_size)
            _, h = measure_lines(lines, measurer, size=body_size)
            commands.append(
                DrawText(
                    x=content_x,
                    y=cursor_y,
                    width=content_w,
                    height=h,
                    lines=lines,
                    size=body_size,
                    color=palette.text_primary,
                )
            )
            cursor_y += h

        elif isinstance(block, CardListBlock):
            item_size = 17
            bullet_indent = 22.0
            item_w = content_w - bullet_indent
            lh = measurer.line_height(item_size)
            for item_idx, item in enumerate(block.items):
                if item_idx > 0:
                    cursor_y += 10.0
                lines = wrap_text(item, item_w, measurer, size=item_size)
                _, h = measure_lines(lines, measurer, size=item_size)
                commands.append(
                    DrawEllipse(
                        x=content_x + 4.0,
                        y=cursor_y + (lh - 7.0) / 2.0,
                        width=7.0,
                        height=7.0,
                        fill=palette.bullet,
                    )
                )
                commands.append(
                    DrawText(
                        x=content_x + bullet_indent,
                        y=cursor_y,
                        width=item_w,
                        height=h,
                        lines=lines,
                        size=item_size,
                        color=palette.text_primary,
                    )
                )
                cursor_y += h

        elif isinstance(block, CardMetricsBlock):
            items = block.items
            gap = 14.0
            count = len(items)
            # Determine column count: try all in one row if each cell is roomy enough.
            cols = count
            if count >= 3:
                candidate_w = (content_w - gap * (count - 1)) / count
                needs_wrap = candidate_w < 170.0 or any(
                    measurer.measure_text(it.value, size=24, bold=True)[0]
                    > candidate_w - 28.0
                    for it in items
                )
                if needs_wrap:
                    cols = 2
            cell_w = (content_w - gap * (cols - 1)) / cols
            pad_x = 18.0
            pad_y = 14.0
            inner_w = max(40.0, cell_w - 2.0 * pad_x)
            label_size = 14
            value_size = 24

            for row_start in range(0, count, cols):
                if row_start > 0:
                    cursor_y += gap
                row_items = items[row_start : row_start + cols]
                row_layouts: list[
                    tuple[
                        CardMetricItem, tuple[str, ...], float, tuple[str, ...], float
                    ]
                ] = []
                row_h = 0.0
                for item in row_items:
                    lbl_lines = wrap_text(
                        item.label, inner_w, measurer, size=label_size
                    )
                    _, lbl_h = measure_lines(lbl_lines, measurer, size=label_size)
                    val_lines = wrap_text(
                        item.value, inner_w, measurer, size=value_size, bold=True
                    )
                    _, val_h = measure_lines(
                        val_lines, measurer, size=value_size, bold=True
                    )
                    cell_h = pad_y * 2.0 + lbl_h + 6.0 + val_h
                    row_h = max(row_h, cell_h)
                    row_layouts.append((item, lbl_lines, lbl_h, val_lines, val_h))

                for col_idx, (item, lbl_lines, lbl_h, val_lines, val_h) in enumerate(
                    row_layouts
                ):
                    cx = content_x + col_idx * (cell_w + gap)
                    commands.append(
                        DrawRect(
                            x=cx,
                            y=cursor_y,
                            width=cell_w,
                            height=row_h,
                            fill=palette.tone_surface(item.tone),
                            stroke=palette.border,
                            stroke_width=1.0,
                            radius=12.0,
                        )
                    )
                    commands.append(
                        DrawText(
                            x=cx + pad_x,
                            y=cursor_y + pad_y,
                            width=inner_w,
                            height=lbl_h,
                            lines=lbl_lines,
                            size=label_size,
                            color=palette.text_secondary,
                        )
                    )
                    commands.append(
                        DrawText(
                            x=cx + pad_x,
                            y=cursor_y + pad_y + lbl_h + 6.0,
                            width=inner_w,
                            height=val_h,
                            lines=val_lines,
                            size=value_size,
                            color=palette.tone_color(item.tone),
                            bold=True,
                        )
                    )
                cursor_y += row_h

        elif isinstance(block, CardCodeBlock):
            code_size = 15
            pad_x = 18.0
            pad_y = 14.0
            inner_w = content_w - 2.0 * pad_x
            lines = wrap_text(
                block.text,
                inner_w,
                measurer,
                size=code_size,
                monospace=True,
                preserve_indent=True,
            )
            _, text_h = measure_lines(lines, measurer, size=code_size, monospace=True)
            box_h = text_h + 2.0 * pad_y
            commands.append(
                DrawRect(
                    x=content_x,
                    y=cursor_y,
                    width=content_w,
                    height=box_h,
                    fill=palette.code_bg,
                    stroke=palette.border,
                    stroke_width=1.0,
                    radius=10.0,
                )
            )
            commands.append(
                DrawText(
                    x=content_x + pad_x,
                    y=cursor_y + pad_y,
                    width=inner_w,
                    height=text_h,
                    lines=lines,
                    size=code_size,
                    color=palette.code_text,
                    monospace=True,
                )
            )
            cursor_y += box_h

        elif isinstance(block, CardImageBlock):
            max_img_h = 460.0
            nat_w = max(1, block.natural_width)
            nat_h = max(1, block.natural_height)
            scale = min(content_w / nat_w, max_img_h / nat_h, 1.0)
            draw_w = max(1.0, nat_w * scale)
            draw_h = max(1.0, nat_h * scale)
            img_x = content_x + (content_w - draw_w) / 2.0
            commands.append(
                DrawImage(
                    x=img_x,
                    y=cursor_y,
                    width=draw_w,
                    height=draw_h,
                    data=block.data,
                    fit="contain",
                )
            )
            cursor_y += draw_h
            if block.caption:
                cursor_y += 8.0
                cap_size = 14
                cap_lines = wrap_text(block.caption, content_w, measurer, size=cap_size)
                _, cap_h = measure_lines(cap_lines, measurer, size=cap_size)
                commands.append(
                    DrawText(
                        x=content_x,
                        y=cursor_y,
                        width=content_w,
                        height=cap_h,
                        lines=cap_lines,
                        size=cap_size,
                        color=palette.text_muted,
                        align="center",
                    )
                )
                cursor_y += cap_h

        check_height(cursor_y, block_path)

    # Footer
    if spec.footer:
        cursor_y += 22.0
        commands.append(
            DrawRect(
                x=content_x,
                y=cursor_y,
                width=content_w,
                height=1.0,
                fill=palette.grid,
            )
        )
        cursor_y += 14.0
        foot_size = 14
        foot_lines = wrap_text(spec.footer, content_w, measurer, size=foot_size)
        _, foot_h = measure_lines(foot_lines, measurer, size=foot_size)
        commands.append(
            DrawText(
                x=content_x,
                y=cursor_y,
                width=content_w,
                height=foot_h,
                lines=foot_lines,
                size=foot_size,
                color=palette.text_muted,
            )
        )
        cursor_y += foot_h
        check_height(cursor_y, "/footer")

    card_h = cursor_y - outer_margin + card_pad_y
    total_h = math.ceil(card_h + 2.0 * outer_margin)
    if total_h > spec.max_height:
        raise LayoutOverflow(
            f"卡片高度 ({total_h}px) 超出上限 ({spec.max_height}px)。",
            path="",
        )

    card_bg = DrawRect(
        x=outer_margin,
        y=outer_margin,
        width=float(width) - 2.0 * outer_margin,
        height=card_h,
        fill=palette.surface,
        stroke=palette.border,
        stroke_width=1.5,
        radius=18.0,
    )
    scene = VectorScene(
        width=width,
        height=total_h,
        background=palette.background,
        commands=(card_bg, *commands),
    )
    return scene, _build_card_alt(spec)


__all__ = [
    "CardBlock",
    "CardCodeBlock",
    "CardImageBlock",
    "CardLayoutSpec",
    "CardListBlock",
    "CardMetricItem",
    "CardMetricsBlock",
    "CardTextBlock",
    "layout_card",
]
