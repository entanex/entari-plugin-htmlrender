"""skia-python vector-scene drawing and text measurement."""

from __future__ import annotations

from contextlib import suppress
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast, final

import skia  # ty: ignore[unresolved-import] -- native extension has no Python source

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
    from entari_plugin_htmlrender.graphics.models import RasterEncodeOptions, RGBAColor
    from entari_plugin_htmlrender.rendering.artifacts import RenderedImage

_SANS_REGULAR_CANDIDATES: tuple[str, ...] = (
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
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

_skia_any = cast("Any", skia)


@lru_cache(maxsize=8)
def _load_typeface(*, bold: bool, monospace: bool) -> Any:
    if monospace:
        candidates = _MONO_CANDIDATES
    elif bold:
        candidates = _SANS_BOLD_CANDIDATES
    else:
        candidates = _SANS_REGULAR_CANDIDATES
    for candidate in candidates:
        if Path(candidate).is_file():
            with suppress(Exception):
                index = 2 if (bold and candidate.endswith("PingFang.ttc")) else 0
                tf = _skia_any.Typeface.MakeFromFile(candidate, index)
                if tf is not None:
                    return tf
    return _skia_any.Typeface.MakeDefault()


@lru_cache(maxsize=128)
def _load_font(size: int, *, bold: bool, monospace: bool) -> Any:
    tf = _load_typeface(bold=bold, monospace=monospace)
    return _skia_any.Font(tf, float(size))


@final
class SkiaTextMeasurer:
    """Measure text using the same Skia font stack used during rendering."""

    def measure_text(
        self,
        text: str,
        *,
        size: int,
        bold: bool = False,
        monospace: bool = False,
    ) -> tuple[float, float]:
        if not text:
            return 0.0, self.line_height(size, bold=bold, monospace=monospace)
        font = _load_font(size, bold=bold, monospace=monospace)
        width = float(font.measureText(text))
        return max(0.0, width), float(size)

    def line_height(
        self,
        size: int,
        *,
        bold: bool = False,
        monospace: bool = False,
    ) -> float:
        del bold, monospace
        return round(size * 1.35, 2)


def _color(c: RGBAColor) -> int:
    return int(_skia_any.ColorSetARGB(c.alpha, c.red, c.green, c.blue))


def _fill_paint(c: RGBAColor) -> Any:
    paint = _skia_any.Paint(AntiAlias=True)
    paint.setStyle(_skia_any.Paint.kFill_Style)
    paint.setColor(_color(c))
    paint.setBlendMode(_skia_any.BlendMode.kSrcOver)
    return paint


def _stroke_paint(c: RGBAColor, stroke_width: float) -> Any:
    paint = _skia_any.Paint(AntiAlias=True)
    paint.setStyle(_skia_any.Paint.kStroke_Style)
    paint.setStrokeWidth(float(max(1.0, stroke_width)))
    paint.setStrokeCap(_skia_any.Paint.kRound_Cap)
    paint.setStrokeJoin(_skia_any.Paint.kRound_Join)
    paint.setColor(_color(c))
    paint.setBlendMode(_skia_any.BlendMode.kSrcOver)
    return paint


def _draw_image_skia(canvas: Any, cmd: DrawImage) -> None:
    encoded = _skia_any.Data.MakeWithoutCopy(cmd.data)
    img = _skia_any.Image.MakeFromEncoded(encoded)
    if img is None:
        return
    src_w = float(img.width())
    src_h = float(img.height())
    if src_w <= 0 or src_h <= 0:
        return
    box_w = max(1.0, float(cmd.width))
    box_h = max(1.0, float(cmd.height))
    paint = _skia_any.Paint(AntiAlias=True)
    paint.setBlendMode(_skia_any.BlendMode.kSrcOver)
    sampling = _skia_any.SamplingOptions(_skia_any.FilterMode.kLinear)

    if cmd.fit == "cover":
        scale = max(box_w / src_w, box_h / src_h)
        crop_w = box_w / scale
        crop_h = box_h / scale
        sx = max(0.0, (src_w - crop_w) / 2.0)
        sy = max(0.0, (src_h - crop_h) / 2.0)
        src_rect = _skia_any.Rect.MakeXYWH(sx, sy, crop_w, crop_h)
        dst_rect = _skia_any.Rect.MakeXYWH(cmd.x, cmd.y, box_w, box_h)
        canvas.drawImageRect(img, src_rect, dst_rect, sampling, paint)
    else:
        scale = min(box_w / src_w, box_h / src_h)
        dst_w = src_w * scale
        dst_h = src_h * scale
        dx = cmd.x + (box_w - dst_w) / 2.0
        dy = cmd.y + (box_h - dst_h) / 2.0
        src_rect = _skia_any.Rect.MakeXYWH(0.0, 0.0, src_w, src_h)
        dst_rect = _skia_any.Rect.MakeXYWH(dx, dy, dst_w, dst_h)
        canvas.drawImageRect(img, src_rect, dst_rect, sampling, paint)


def draw_vector_scene_skia(
    scene: VectorScene,
    output: RasterEncodeOptions,
) -> RenderedImage:
    """Render a backend-neutral VectorScene using skia-python."""
    from .renderer import _encode_image, _surface  # noqa: PLC0415

    surface = cast("Any", _surface(scene.width, scene.height))
    canvas = surface.getCanvas()
    canvas.clear(_color(scene.background))
    measurer = SkiaTextMeasurer()

    for cmd in scene.commands:
        if isinstance(cmd, DrawRect):
            rect = _skia_any.Rect.MakeXYWH(cmd.x, cmd.y, cmd.width, cmd.height)
            radius = min(cmd.radius, cmd.width / 2.0, cmd.height / 2.0)
            if cmd.fill is not None:
                paint = _fill_paint(cmd.fill)
                if radius > 0:
                    canvas.drawRoundRect(rect, radius, radius, paint)
                else:
                    canvas.drawRect(rect, paint)
            if cmd.stroke is not None and cmd.stroke_width > 0:
                paint = _stroke_paint(cmd.stroke, cmd.stroke_width)
                if radius > 0:
                    canvas.drawRoundRect(rect, radius, radius, paint)
                else:
                    canvas.drawRect(rect, paint)
        elif isinstance(cmd, DrawEllipse):
            rect = _skia_any.Rect.MakeXYWH(cmd.x, cmd.y, cmd.width, cmd.height)
            if cmd.fill is not None:
                canvas.drawOval(rect, _fill_paint(cmd.fill))
            if cmd.stroke is not None and cmd.stroke_width > 0:
                canvas.drawOval(rect, _stroke_paint(cmd.stroke, cmd.stroke_width))
        elif isinstance(cmd, DrawPolygon):
            if len(cmd.points) < 3:
                continue
            path = _skia_any.Path()
            path.moveTo(cmd.points[0].x, cmd.points[0].y)
            for pt in cmd.points[1:]:
                path.lineTo(pt.x, pt.y)
            path.close()
            if cmd.fill is not None:
                canvas.drawPath(path, _fill_paint(cmd.fill))
            if cmd.stroke is not None and cmd.stroke_width > 0:
                canvas.drawPath(path, _stroke_paint(cmd.stroke, cmd.stroke_width))
        elif isinstance(cmd, DrawPolyline):
            if len(cmd.points) < 2:
                continue
            path = _skia_any.Path()
            path.moveTo(cmd.points[0].x, cmd.points[0].y)
            for pt in cmd.points[1:]:
                path.lineTo(pt.x, pt.y)
            canvas.drawPath(path, _stroke_paint(cmd.color, cmd.stroke_width))
        elif isinstance(cmd, DrawArrow):
            if len(cmd.points) < 2:
                continue
            geom = compute_arrow_geometry(
                cmd.points,
                stroke_width=cmd.stroke_width,
                head_length=cmd.head_length,
                head_width=cmd.head_width,
            )
            path = _skia_any.Path()
            path.moveTo(cmd.points[0].x, cmd.points[0].y)
            if geom is None:
                for pt in cmd.points[1:]:
                    path.lineTo(pt.x, pt.y)
                canvas.drawPath(path, _stroke_paint(cmd.color, cmd.stroke_width))
            else:
                tip, left, right, shaft_end = geom
                for pt in cmd.points[1:-1]:
                    path.lineTo(pt.x, pt.y)
                path.lineTo(shaft_end.x, shaft_end.y)
                canvas.drawPath(path, _stroke_paint(cmd.color, cmd.stroke_width))
                head = _skia_any.Path()
                head.moveTo(tip.x, tip.y)
                head.lineTo(left.x, left.y)
                head.lineTo(right.x, right.y)
                head.close()
                canvas.drawPath(head, _fill_paint(cmd.color))
        elif isinstance(cmd, DrawText):
            font = _load_font(cmd.size, bold=cmd.bold, monospace=cmd.monospace)
            metrics = font.getMetrics()
            ascent = abs(float(metrics.fAscent))
            lh = (
                cmd.line_height
                if cmd.line_height is not None
                else measurer.line_height(
                    cmd.size, bold=cmd.bold, monospace=cmd.monospace
                )
            )
            paint = _fill_paint(cmd.color)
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
                    canvas.drawString(line, draw_x, cursor_y + ascent, font, paint)
                cursor_y += lh
        elif isinstance(cmd, DrawImage):
            _draw_image_skia(canvas, cmd)

    image = surface.makeImageSnapshot()
    if output.format == "jpeg":
        matte_surface = cast("Any", _surface(scene.width, scene.height))
        matte_canvas = matte_surface.getCanvas()
        matte_canvas.clear(_color(output.jpeg_matte))
        matte_paint = _skia_any.Paint(AntiAlias=False)
        matte_paint.setBlendMode(_skia_any.BlendMode.kSrcOver)
        matte_canvas.drawImage(
            image,
            0,
            0,
            _skia_any.SamplingOptions(),
            matte_paint,
        )
        image = matte_surface.makeImageSnapshot()
    return _encode_image(image, output)


__all__ = ["SkiaTextMeasurer", "draw_vector_scene_skia"]
