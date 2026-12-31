"""Pillow vector-scene drawing and text measurement."""

from __future__ import annotations

from functools import lru_cache
from io import BytesIO
from pathlib import Path
from typing import TYPE_CHECKING, final

from PIL import Image, ImageDraw, ImageFont

from entari_plugin_htmlrender.graphics.primitives import (
    DrawArrow,
    DrawEllipse,
    DrawImage,
    DrawPolygon,
    DrawPolyline,
    DrawRect,
    DrawText,
    VectorScene,
    compute_arrow_geometry,
)

if TYPE_CHECKING:
    from PIL.ImageFont import FreeTypeFont
    from PIL.ImageFont import ImageFont as BitmapFont

    from entari_plugin_htmlrender.graphics.models import RasterEncodeOptions
    from entari_plugin_htmlrender.rendering.artifacts import RenderedImage

    _LoadedFont = FreeTypeFont | BitmapFont

_SANS_REGULAR_CANDIDATES: tuple[str, ...] = (
    # macOS (CJK + Latin)
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    # Linux (CJK + Latin)
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    # Windows
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
)

_SANS_BOLD_CANDIDATES: tuple[str, ...] = (
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    *_SANS_REGULAR_CANDIDATES,
)

_MONO_CANDIDATES: tuple[str, ...] = (
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/Monaco.ttf",
    "/System/Library/Fonts/SFNSMono.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansMono-Regular.ttf",
    "C:/Windows/Fonts/consola.ttf",
    *_SANS_REGULAR_CANDIDATES,
)


@lru_cache(maxsize=8)
def _resolve_font_path(*, bold: bool, monospace: bool) -> str | None:
    if monospace:
        candidates = _MONO_CANDIDATES
    elif bold:
        candidates = _SANS_BOLD_CANDIDATES
    else:
        candidates = _SANS_REGULAR_CANDIDATES
    for candidate in candidates:
        if Path(candidate).is_file():
            return candidate
    return None


@lru_cache(maxsize=128)
def _load_font(size: int, *, bold: bool, monospace: bool) -> _LoadedFont:
    path = _resolve_font_path(bold=bold, monospace=monospace)
    if path is not None:
        try:
            # For TTC collections like PingFang, index 0 is standard regular;
            # index 2 is semibold when available.
            if bold and path.endswith("PingFang.ttc"):
                try:
                    return ImageFont.truetype(path, size=size, index=2)
                except OSError:
                    pass
            return ImageFont.truetype(path, size=size)
        except OSError:
            pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


@final
class PillowTextMeasurer:
    """Measure text using the same Pillow font stack used during rendering."""

    def measure_text(
        self,
        text: str,
        *,
        size: int,
        bold: bool = False,
        monospace: bool = False,
    ) -> tuple[float, float]:
        font = _load_font(size, bold=bold, monospace=monospace)
        if not text:
            return 0.0, self.line_height(size, bold=bold, monospace=monospace)
        bbox = font.getbbox(text)
        width = float(max(0, bbox[2] - bbox[0]))
        height = float(max(1, bbox[3] - bbox[1]))
        # Use getlength for accurate advance width when available.
        advance = float(font.getlength(text))
        return max(width, advance), max(height, float(size))

    def line_height(
        self,
        size: int,
        *,
        bold: bool = False,
        monospace: bool = False,
    ) -> float:
        del bold, monospace
        return round(size * 1.35, 2)


def _draw_image_command(target: Image.Image, cmd: DrawImage) -> None:
    box_w = max(1, round(cmd.width))
    box_h = max(1, round(cmd.height))
    dest_x = round(cmd.x)
    dest_y = round(cmd.y)

    # Always operate on frame 0 only (single-frame static image).
    with Image.open(BytesIO(cmd.data)) as opened, opened.convert("RGBA") as src:
        src_w, src_h = src.size
        if src_w <= 0 or src_h <= 0:
            return
        if cmd.fit == "cover":
            scale = max(box_w / src_w, box_h / src_h)
            scaled_w = max(1, round(src_w * scale))
            scaled_h = max(1, round(src_h * scale))
            with src.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS) as resized:
                crop_x = max(0, (scaled_w - box_w) // 2)
                crop_y = max(0, (scaled_h - box_h) // 2)
                with resized.crop(
                    (crop_x, crop_y, crop_x + box_w, crop_y + box_h)
                ) as cropped:
                    target.alpha_composite(cropped, dest=(dest_x, dest_y))
        else:
            scale = min(box_w / src_w, box_h / src_h)
            scaled_w = max(1, round(src_w * scale))
            scaled_h = max(1, round(src_h * scale))
            offset_x = dest_x + (box_w - scaled_w) // 2
            offset_y = dest_y + (box_h - scaled_h) // 2
            with src.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS) as resized:
                target.alpha_composite(resized, dest=(offset_x, offset_y))


def _draw_polyline_segments(
    draw: ImageDraw.ImageDraw,
    coords: list[tuple[float, float]],
    color: tuple[int, int, int, int],
    stroke_width: float,
) -> None:
    width = max(1, round(stroke_width))
    draw.line(coords, fill=color, width=width, joint="curve")


def draw_vector_scene_pillow(
    scene: VectorScene,
    output: RasterEncodeOptions,
    *,
    encode_fn: object,
) -> RenderedImage:
    """Render a backend-neutral VectorScene using Pillow."""
    from .renderer import _encode  # noqa: PLC0415

    del encode_fn
    with Image.new(
        "RGBA",
        (scene.width, scene.height),
        scene.background.as_tuple(),
    ) as image:
        draw = ImageDraw.Draw(image, "RGBA")
        measurer = PillowTextMeasurer()

        for cmd in scene.commands:
            if isinstance(cmd, DrawRect):
                x0 = cmd.x
                y0 = cmd.y
                x1 = cmd.x + cmd.width
                y1 = cmd.y + cmd.height
                fill = cmd.fill.as_tuple() if cmd.fill is not None else None
                outline = cmd.stroke.as_tuple() if cmd.stroke is not None else None
                width = max(1, round(cmd.stroke_width)) if outline is not None else 0
                if cmd.radius > 0:
                    radius = min(cmd.radius, cmd.width / 2.0, cmd.height / 2.0)
                    draw.rounded_rectangle(
                        (x0, y0, x1, y1),
                        radius=radius,
                        fill=fill,
                        outline=outline,
                        width=width,
                    )
                else:
                    draw.rectangle(
                        (x0, y0, x1, y1),
                        fill=fill,
                        outline=outline,
                        width=width,
                    )
            elif isinstance(cmd, DrawEllipse):
                x0 = cmd.x
                y0 = cmd.y
                x1 = cmd.x + cmd.width
                y1 = cmd.y + cmd.height
                fill = cmd.fill.as_tuple() if cmd.fill is not None else None
                outline = cmd.stroke.as_tuple() if cmd.stroke is not None else None
                width = max(1, round(cmd.stroke_width)) if outline is not None else 0
                draw.ellipse(
                    (x0, y0, x1, y1),
                    fill=fill,
                    outline=outline,
                    width=width,
                )
            elif isinstance(cmd, DrawPolygon):
                if len(cmd.points) < 3:
                    continue
                coords = [(pt.x, pt.y) for pt in cmd.points]
                fill = cmd.fill.as_tuple() if cmd.fill is not None else None
                outline = cmd.stroke.as_tuple() if cmd.stroke is not None else None
                width = max(1, round(cmd.stroke_width)) if outline is not None else 0
                draw.polygon(coords, fill=fill, outline=outline, width=width)
            elif isinstance(cmd, DrawPolyline):
                if len(cmd.points) < 2:
                    continue
                coords = [(pt.x, pt.y) for pt in cmd.points]
                _draw_polyline_segments(
                    draw, coords, cmd.color.as_tuple(), cmd.stroke_width
                )
            elif isinstance(cmd, DrawArrow):
                if len(cmd.points) < 2:
                    continue
                geom = compute_arrow_geometry(
                    cmd.points,
                    stroke_width=cmd.stroke_width,
                    head_length=cmd.head_length,
                    head_width=cmd.head_width,
                )
                color = cmd.color.as_tuple()
                if geom is None:
                    coords = [(pt.x, pt.y) for pt in cmd.points]
                    _draw_polyline_segments(draw, coords, color, cmd.stroke_width)
                else:
                    tip, left, right, shaft_end = geom
                    shaft_coords = [(pt.x, pt.y) for pt in cmd.points[:-1]]
                    shaft_coords.append((shaft_end.x, shaft_end.y))
                    _draw_polyline_segments(draw, shaft_coords, color, cmd.stroke_width)
                    draw.polygon(
                        [(tip.x, tip.y), (left.x, left.y), (right.x, right.y)],
                        fill=color,
                    )
            elif isinstance(cmd, DrawText):
                font = _load_font(cmd.size, bold=cmd.bold, monospace=cmd.monospace)
                lh = (
                    cmd.line_height
                    if cmd.line_height is not None
                    else measurer.line_height(
                        cmd.size, bold=cmd.bold, monospace=cmd.monospace
                    )
                )
                color = cmd.color.as_tuple()
                cursor_y = cmd.y
                for line in cmd.lines:
                    if line:
                        line_w, _ = measurer.measure_text(
                            line,
                            size=cmd.size,
                            bold=cmd.bold,
                            monospace=cmd.monospace,
                        )
                        if cmd.align == "center":
                            draw_x = cmd.x + max(0.0, (cmd.width - line_w) / 2.0)
                        elif cmd.align == "right":
                            draw_x = cmd.x + max(0.0, cmd.width - line_w)
                        else:
                            draw_x = cmd.x
                        draw.text((draw_x, cursor_y), line, fill=color, font=font)
                    cursor_y += lh
            elif isinstance(cmd, DrawImage):
                _draw_image_command(image, cmd)

        return _encode(image, output)


__all__ = ["PillowTextMeasurer", "draw_vector_scene_pillow"]
