"""Freeform canvas layout and exact bounds verification for ``draw_canvas``."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, TypeAlias

from entari_plugin_htmlrender.graphics.primitives import (
    DrawArrow,
    DrawCommand,
    DrawEllipse,
    DrawImage,
    DrawPolyline,
    DrawRect,
    DrawText,
    ImageFit,
    Point,
    TextAlign,
    VectorScene,
    compute_arrow_geometry,
)

from .text import measure_lines, wrap_text
from .theme import LayoutOverflow, ResolvedTheme, palette_for, parse_hex_color

if TYPE_CHECKING:
    from entari_plugin_htmlrender.graphics.primitives import TextMeasurer


@dataclass(frozen=True, slots=True)
class CanvasRectElement:
    kind: Literal["rect"]
    x: int
    y: int
    width: int
    height: int
    fill: str
    radius: int = 0


@dataclass(frozen=True, slots=True)
class CanvasEllipseElement:
    kind: Literal["ellipse"]
    x: int
    y: int
    width: int
    height: int
    fill: str


@dataclass(frozen=True, slots=True)
class CanvasLineElement:
    kind: Literal["line"]
    points: tuple[Point, ...]
    color: str
    stroke: int = 2


@dataclass(frozen=True, slots=True)
class CanvasArrowElement:
    kind: Literal["arrow"]
    points: tuple[Point, ...]
    color: str
    stroke: int = 2


@dataclass(frozen=True, slots=True)
class CanvasTextElement:
    kind: Literal["text"]
    x: int
    y: int
    width: int
    height: int
    text: str
    size: int
    color: str | None = None
    align: TextAlign = "left"
    bold: bool = False


@dataclass(frozen=True, slots=True)
class CanvasImageElement:
    kind: Literal["image"]
    x: int
    y: int
    width: int
    height: int
    asset_id: str
    data: bytes
    fit: ImageFit = "contain"


CanvasElement: TypeAlias = (
    CanvasRectElement
    | CanvasEllipseElement
    | CanvasLineElement
    | CanvasArrowElement
    | CanvasTextElement
    | CanvasImageElement
)


@dataclass(frozen=True, slots=True)
class CanvasLayoutSpec:
    width: int
    height: int
    elements: tuple[CanvasElement, ...]
    background: str | None = None
    theme: ResolvedTheme = "light"


def _check_box_in_canvas(
    *,
    x: float,
    y: float,
    width: float,
    height: float,
    canvas_w: int,
    canvas_h: int,
    path: str,
) -> None:
    if x < 0 or y < 0 or x + width > canvas_w or y + height > canvas_h:
        raise LayoutOverflow(
            f"元素超出画布边界 ({canvas_w}×{canvas_h})，请调整位置或尺寸。",
            path=path,
        )


def _check_point_in_canvas(
    pt: Point,
    *,
    margin: float,
    canvas_w: int,
    canvas_h: int,
    path: str,
) -> None:
    if (
        pt.x - margin < -1e-6
        or pt.y - margin < -1e-6
        or pt.x + margin > canvas_w + 1e-6
        or pt.y + margin > canvas_h + 1e-6
    ):
        raise LayoutOverflow(
            f"线条或箭头包含描边/箭头尖端后超出画布边界 ({canvas_w}×{canvas_h})，请向内调整坐标。",
            path=path,
        )


def _build_canvas_alt(spec: CanvasLayoutSpec) -> str:
    texts = [
        el.text.strip()
        for el in spec.elements
        if isinstance(el, CanvasTextElement) and el.text.strip()
    ]
    if texts:
        preview = " / ".join(texts[:3])
        alt = f"{spec.width}×{spec.height} 自定义画布（含 {len(spec.elements)} 个图元）：{preview}"
    else:
        alt = f"{spec.width}×{spec.height} 自定义画布，包含 {len(spec.elements)} 个图形元素。"
    clean = " ".join(alt.split())
    return clean if len(clean) <= 250 else clean[:249].rstrip() + "…"


def layout_canvas(
    spec: CanvasLayoutSpec,
    measurer: TextMeasurer,
) -> tuple[VectorScene, str]:
    """Validate element bounds and build a VectorScene for ``draw_canvas``."""
    palette = palette_for(spec.theme)
    bg = (
        parse_hex_color(spec.background)
        if spec.background is not None
        else palette.background
    )
    commands: list[DrawCommand] = []

    for idx, el in enumerate(spec.elements):
        path = f"/elements/{idx}"

        if isinstance(el, CanvasRectElement):
            _check_box_in_canvas(
                x=el.x,
                y=el.y,
                width=el.width,
                height=el.height,
                canvas_w=spec.width,
                canvas_h=spec.height,
                path=path,
            )
            commands.append(
                DrawRect(
                    x=float(el.x),
                    y=float(el.y),
                    width=float(el.width),
                    height=float(el.height),
                    fill=parse_hex_color(el.fill),
                    radius=float(el.radius),
                )
            )
        elif isinstance(el, CanvasEllipseElement):
            _check_box_in_canvas(
                x=el.x,
                y=el.y,
                width=el.width,
                height=el.height,
                canvas_w=spec.width,
                canvas_h=spec.height,
                path=path,
            )
            commands.append(
                DrawEllipse(
                    x=float(el.x),
                    y=float(el.y),
                    width=float(el.width),
                    height=float(el.height),
                    fill=parse_hex_color(el.fill),
                )
            )
        elif isinstance(el, CanvasLineElement):
            half_stroke = el.stroke / 2.0
            for pt in el.points:
                _check_point_in_canvas(
                    pt,
                    margin=half_stroke,
                    canvas_w=spec.width,
                    canvas_h=spec.height,
                    path=path,
                )
            commands.append(
                DrawPolyline(
                    points=el.points,
                    color=parse_hex_color(el.color),
                    stroke_width=float(el.stroke),
                )
            )
        elif isinstance(el, CanvasArrowElement):
            half_stroke = el.stroke / 2.0
            for pt in el.points:
                _check_point_in_canvas(
                    pt,
                    margin=half_stroke,
                    canvas_w=spec.width,
                    canvas_h=spec.height,
                    path=path,
                )
            geom = compute_arrow_geometry(el.points, stroke_width=float(el.stroke))
            if geom is not None:
                tip, left, right, _ = geom
                for vertex in (tip, left, right):
                    _check_point_in_canvas(
                        vertex,
                        margin=0.0,
                        canvas_w=spec.width,
                        canvas_h=spec.height,
                        path=path,
                    )
            commands.append(
                DrawArrow(
                    points=el.points,
                    color=parse_hex_color(el.color),
                    stroke_width=float(el.stroke),
                )
            )
        elif isinstance(el, CanvasTextElement):
            _check_box_in_canvas(
                x=el.x,
                y=el.y,
                width=el.width,
                height=el.height,
                canvas_w=spec.width,
                canvas_h=spec.height,
                path=path,
            )
            lines = wrap_text(
                el.text,
                float(el.width),
                measurer,
                size=el.size,
                bold=el.bold,
            )
            lh = measurer.line_height(el.size, bold=el.bold)
            # Single-line text only needs its glyph height; multi-line uses line_height.
            if len(lines) == 1:
                max_w, measured_h = measurer.measure_text(
                    lines[0], size=el.size, bold=el.bold
                )
                required_h = measured_h
            else:
                max_w, required_h = measure_lines(
                    lines, measurer, size=el.size, bold=el.bold, line_height=lh
                )
            if max_w > float(el.width) + 2.0 or required_h > float(el.height) + 2.0:
                raise LayoutOverflow(
                    "文字内容超出文本框尺寸，请增大文本框宽高、减小字号或精简文案。",
                    path=path,
                )
            color = (
                parse_hex_color(el.color)
                if el.color is not None
                else palette.text_primary
            )
            commands.append(
                DrawText(
                    x=float(el.x),
                    y=float(el.y),
                    width=float(el.width),
                    height=float(el.height),
                    lines=lines,
                    size=el.size,
                    color=color,
                    align=el.align,
                    bold=el.bold,
                    line_height=lh,
                )
            )
        elif isinstance(el, CanvasImageElement):
            _check_box_in_canvas(
                x=el.x,
                y=el.y,
                width=el.width,
                height=el.height,
                canvas_w=spec.width,
                canvas_h=spec.height,
                path=path,
            )
            commands.append(
                DrawImage(
                    x=float(el.x),
                    y=float(el.y),
                    width=float(el.width),
                    height=float(el.height),
                    data=el.data,
                    fit=el.fit,
                )
            )

    scene = VectorScene(
        width=spec.width,
        height=spec.height,
        background=bg,
        commands=tuple(commands),
    )
    return scene, _build_canvas_alt(spec)


__all__ = [
    "CanvasArrowElement",
    "CanvasElement",
    "CanvasEllipseElement",
    "CanvasImageElement",
    "CanvasLayoutSpec",
    "CanvasLineElement",
    "CanvasRectElement",
    "CanvasTextElement",
    "layout_canvas",
]
