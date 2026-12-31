"""Backend-neutral vector drawing primitives shared by internal layout engines."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import TYPE_CHECKING, Literal, Protocol, TypeAlias

from entari_plugin_htmlrender.graphics.models import (
    DEFAULT_RASTER_ENCODE_OPTIONS,
    GraphicsBackendName,
    RasterEncodeOptions,
    RGBAColor,
)

if TYPE_CHECKING:
    from entari_plugin_htmlrender.rendering.artifacts import RenderedImage

TextAlign: TypeAlias = Literal["left", "center", "right"]
ImageFit: TypeAlias = Literal["contain", "cover"]


@dataclass(frozen=True, slots=True)
class Point:
    """2D coordinate in physical pixels from the top-left origin."""

    x: float
    y: float


@dataclass(frozen=True, slots=True)
class DrawRect:
    """Axis-aligned rectangle with optional rounded corners, fill, and stroke."""

    x: float
    y: float
    width: float
    height: float
    fill: RGBAColor | None = None
    stroke: RGBAColor | None = None
    stroke_width: float = 0.0
    radius: float = 0.0


@dataclass(frozen=True, slots=True)
class DrawEllipse:
    """Ellipse inscribed inside its bounding box."""

    x: float
    y: float
    width: float
    height: float
    fill: RGBAColor | None = None
    stroke: RGBAColor | None = None
    stroke_width: float = 0.0


@dataclass(frozen=True, slots=True)
class DrawPolygon:
    """Closed polygon defined by ordered vertices."""

    points: tuple[Point, ...]
    fill: RGBAColor | None = None
    stroke: RGBAColor | None = None
    stroke_width: float = 0.0


@dataclass(frozen=True, slots=True)
class DrawPolyline:
    """Open multi-segment polyline."""

    points: tuple[Point, ...]
    color: RGBAColor
    stroke_width: float = 2.0


@dataclass(frozen=True, slots=True)
class DrawArrow:
    """Polyline terminating with a filled triangular arrowhead at the last point."""

    points: tuple[Point, ...]
    color: RGBAColor
    stroke_width: float = 2.0
    head_length: float | None = None
    head_width: float | None = None


@dataclass(frozen=True, slots=True)
class DrawText:
    """Pre-wrapped lines of text rendered inside a bounding box."""

    x: float
    y: float
    width: float
    height: float
    lines: tuple[str, ...]
    size: int
    color: RGBAColor
    align: TextAlign = "left"
    bold: bool = False
    monospace: bool = False
    line_height: float | None = None


@dataclass(frozen=True, slots=True)
class DrawImage:
    """Embedded static PNG or JPEG image placed in a bounding box."""

    x: float
    y: float
    width: float
    height: float
    data: bytes
    fit: ImageFit = "contain"


DrawCommand: TypeAlias = (
    DrawRect
    | DrawEllipse
    | DrawPolygon
    | DrawPolyline
    | DrawArrow
    | DrawText
    | DrawImage
)


@dataclass(frozen=True, slots=True)
class VectorScene:
    """Complete physical-pixel vector scene rendered by an in-process backend."""

    width: int
    height: int
    background: RGBAColor
    commands: tuple[DrawCommand, ...] = ()


class TextMeasurer(Protocol):
    """Backend-aligned text metrics used during layout."""

    def measure_text(
        self,
        text: str,
        *,
        size: int,
        bold: bool = False,
        monospace: bool = False,
    ) -> tuple[float, float]: ...

    def line_height(
        self,
        size: int,
        *,
        bold: bool = False,
        monospace: bool = False,
    ) -> float: ...


class VectorSceneBackend(Protocol):
    """Internal rendering contract for vector scenes backed by Pillow or Skia."""

    @property
    def backend_name(self) -> GraphicsBackendName: ...

    @property
    def text_measurer(self) -> TextMeasurer: ...

    async def render_vector_scene(
        self,
        scene: VectorScene,
        *,
        output: RasterEncodeOptions = DEFAULT_RASTER_ENCODE_OPTIONS,
    ) -> RenderedImage: ...


def compute_arrow_geometry(
    points: tuple[Point, ...],
    *,
    stroke_width: float,
    head_length: float | None = None,
    head_width: float | None = None,
) -> tuple[Point, Point, Point, Point] | None:
    """Return ``(tip, left_wing, right_wing, shaft_end)`` for an arrow.

    Returns ``None`` when the final non-degenerate segment has zero length.
    """
    if len(points) < 2:
        return None
    tip = points[-1]
    prev = points[-2]
    for candidate in reversed(points[:-1]):
        if math.hypot(tip.x - candidate.x, tip.y - candidate.y) > 1e-6:
            prev = candidate
            break
    dx = tip.x - prev.x
    dy = tip.y - prev.y
    dist = math.hypot(dx, dy)
    if dist <= 1e-6:
        return None

    ux = dx / dist
    uy = dy / dist
    px = -uy
    py = ux

    length = head_length if head_length is not None else max(10.0, stroke_width * 4.0)
    width = head_width if head_width is not None else max(8.0, stroke_width * 3.0)
    # Clamp head length so very short arrows still look well-formed.
    effective_length = min(length, dist)
    base_x = tip.x - ux * effective_length
    base_y = tip.y - uy * effective_length
    half_w = width / 2.0
    left = Point(base_x + px * half_w, base_y + py * half_w)
    right = Point(base_x - px * half_w, base_y - py * half_w)
    shaft_end = Point(
        tip.x - ux * (effective_length * 0.7),
        tip.y - uy * (effective_length * 0.7),
    )
    return tip, left, right, shaft_end


__all__ = [
    "DrawArrow",
    "DrawCommand",
    "DrawEllipse",
    "DrawImage",
    "DrawPolygon",
    "DrawPolyline",
    "DrawRect",
    "DrawText",
    "ImageFit",
    "Point",
    "TextAlign",
    "TextMeasurer",
    "VectorScene",
    "VectorSceneBackend",
    "compute_arrow_geometry",
]
