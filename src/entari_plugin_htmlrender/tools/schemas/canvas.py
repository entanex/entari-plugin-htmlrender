"""Schema and strict validator for ``draw_canvas``."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Literal, TypeAlias, cast

from entari_plugin_htmlrender.graphics.primitives import ImageFit, Point, TextAlign
from entari_plugin_htmlrender.tools.errors import invalid_arguments

from .common import (
    ASSET_ID_PATTERN,
    HEX_COLOR_PATTERN,
    ThemeOption,
    join_pointer,
    optional_bool,
    optional_enum,
    optional_int,
    optional_str,
    optional_theme,
    reject_unknown_keys,
    require_int,
    require_list,
    require_mapping,
    require_str,
)

DRAW_CANVAS_DESCRIPTION = "需要指定坐标或叠放顺序时绘制几何图、标注或海报。左上角为原点，元素按数组顺序从后到前绘制。"

_POINT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "x": {"type": "integer", "minimum": 0, "maximum": 2048},
        "y": {"type": "integer", "minimum": 0, "maximum": 2048},
    },
    "required": ["x", "y"],
    "additionalProperties": False,
}

_CANVAS_IMAGE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "kind": {"type": "string", "enum": ["image"]},
        "x": {"type": "integer", "minimum": 0, "maximum": 2048},
        "y": {"type": "integer", "minimum": 0, "maximum": 2048},
        "width": {"type": "integer", "minimum": 1, "maximum": 2048},
        "height": {"type": "integer", "minimum": 1, "maximum": 2048},
        "asset_id": {
            "type": "string",
            "pattern": "^asset_[A-Za-z0-9_-]{1,64}$",
            "maxLength": 70,
            "description": "仅使用宿主在当前会话提供的图片 ID。",
        },
        "fit": {"type": "string", "enum": ["cover", "contain"]},
    },
    "required": ["kind", "x", "y", "width", "height", "asset_id"],
    "additionalProperties": False,
}

DRAW_CANVAS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "width": {"type": "integer", "minimum": 64, "maximum": 2048},
        "height": {"type": "integer", "minimum": 64, "maximum": 2048},
        "background": {
            "type": "string",
            "pattern": "^#[0-9A-Fa-f]{6}$",
            "maxLength": 7,
        },
        "elements": {
            "type": "array",
            "items": {
                "anyOf": [
                    {
                        "type": "object",
                        "properties": {
                            "kind": {"type": "string", "enum": ["rect"]},
                            "x": {"type": "integer", "minimum": 0, "maximum": 2048},
                            "y": {"type": "integer", "minimum": 0, "maximum": 2048},
                            "width": {"type": "integer", "minimum": 1, "maximum": 2048},
                            "height": {
                                "type": "integer",
                                "minimum": 1,
                                "maximum": 2048,
                            },
                            "fill": {
                                "type": "string",
                                "pattern": "^#[0-9A-Fa-f]{6}$",
                                "maxLength": 7,
                            },
                            "radius": {
                                "type": "integer",
                                "minimum": 0,
                                "maximum": 1024,
                            },
                        },
                        "required": ["kind", "x", "y", "width", "height", "fill"],
                        "additionalProperties": False,
                    },
                    {
                        "type": "object",
                        "properties": {
                            "kind": {"type": "string", "enum": ["ellipse"]},
                            "x": {"type": "integer", "minimum": 0, "maximum": 2048},
                            "y": {"type": "integer", "minimum": 0, "maximum": 2048},
                            "width": {"type": "integer", "minimum": 1, "maximum": 2048},
                            "height": {
                                "type": "integer",
                                "minimum": 1,
                                "maximum": 2048,
                            },
                            "fill": {
                                "type": "string",
                                "pattern": "^#[0-9A-Fa-f]{6}$",
                                "maxLength": 7,
                            },
                        },
                        "required": ["kind", "x", "y", "width", "height", "fill"],
                        "additionalProperties": False,
                    },
                    {
                        "type": "object",
                        "properties": {
                            "kind": {"type": "string", "enum": ["line"]},
                            "points": {
                                "type": "array",
                                "items": deepcopy(_POINT_SCHEMA),
                                "minItems": 2,
                                "maxItems": 64,
                            },
                            "color": {
                                "type": "string",
                                "pattern": "^#[0-9A-Fa-f]{6}$",
                                "maxLength": 7,
                            },
                            "stroke": {"type": "integer", "minimum": 1, "maximum": 48},
                        },
                        "required": ["kind", "points", "color"],
                        "additionalProperties": False,
                    },
                    {
                        "type": "object",
                        "properties": {
                            "kind": {"type": "string", "enum": ["arrow"]},
                            "points": {
                                "type": "array",
                                "items": deepcopy(_POINT_SCHEMA),
                                "minItems": 2,
                                "maxItems": 64,
                            },
                            "color": {
                                "type": "string",
                                "pattern": "^#[0-9A-Fa-f]{6}$",
                                "maxLength": 7,
                            },
                            "stroke": {"type": "integer", "minimum": 1, "maximum": 48},
                        },
                        "required": ["kind", "points", "color"],
                        "additionalProperties": False,
                    },
                    {
                        "type": "object",
                        "properties": {
                            "kind": {"type": "string", "enum": ["text"]},
                            "x": {"type": "integer", "minimum": 0, "maximum": 2048},
                            "y": {"type": "integer", "minimum": 0, "maximum": 2048},
                            "width": {"type": "integer", "minimum": 1, "maximum": 2048},
                            "height": {
                                "type": "integer",
                                "minimum": 1,
                                "maximum": 2048,
                            },
                            "text": {
                                "type": "string",
                                "minLength": 1,
                                "maxLength": 320,
                            },
                            "size": {"type": "integer", "minimum": 10, "maximum": 180},
                            "color": {
                                "type": "string",
                                "pattern": "^#[0-9A-Fa-f]{6}$",
                                "maxLength": 7,
                            },
                            "align": {
                                "type": "string",
                                "enum": ["left", "center", "right"],
                            },
                            "bold": {"type": "boolean"},
                        },
                        "required": [
                            "kind",
                            "x",
                            "y",
                            "width",
                            "height",
                            "text",
                            "size",
                        ],
                        "additionalProperties": False,
                    },
                    _CANVAS_IMAGE_SCHEMA,
                ]
            },
            "minItems": 1,
            "maxItems": 128,
        },
        "theme": {
            "type": "string",
            "enum": ["auto", "light", "dark"],
            "description": "auto 沿用宿主主题，默认 auto。",
        },
    },
    "required": ["width", "height", "elements"],
    "additionalProperties": False,
}


def canvas_schema(*, allow_images: bool = True) -> dict[str, Any]:
    schema = deepcopy(DRAW_CANVAS_SCHEMA)
    if not allow_images:
        variants = schema["properties"]["elements"]["items"]["anyOf"]
        schema["properties"]["elements"]["items"]["anyOf"] = [
            v for v in variants if v["properties"]["kind"]["enum"] != ["image"]
        ]
    return schema


@dataclass(frozen=True, slots=True)
class ParsedRectElement:
    kind: Literal["rect"]
    x: int
    y: int
    width: int
    height: int
    fill: str
    radius: int


@dataclass(frozen=True, slots=True)
class ParsedEllipseElement:
    kind: Literal["ellipse"]
    x: int
    y: int
    width: int
    height: int
    fill: str


@dataclass(frozen=True, slots=True)
class ParsedLineElement:
    kind: Literal["line"]
    points: tuple[Point, ...]
    color: str
    stroke: int


@dataclass(frozen=True, slots=True)
class ParsedArrowElement:
    kind: Literal["arrow"]
    points: tuple[Point, ...]
    color: str
    stroke: int


@dataclass(frozen=True, slots=True)
class ParsedTextElement:
    kind: Literal["text"]
    x: int
    y: int
    width: int
    height: int
    text: str
    size: int
    color: str | None
    align: TextAlign
    bold: bool


@dataclass(frozen=True, slots=True)
class ParsedImageElement:
    kind: Literal["image"]
    x: int
    y: int
    width: int
    height: int
    asset_id: str
    fit: ImageFit


ParsedCanvasElement: TypeAlias = (
    ParsedRectElement
    | ParsedEllipseElement
    | ParsedLineElement
    | ParsedArrowElement
    | ParsedTextElement
    | ParsedImageElement
)


@dataclass(frozen=True, slots=True)
class CanvasArguments:
    width: int
    height: int
    background: str | None
    elements: tuple[ParsedCanvasElement, ...]
    theme: ThemeOption


_TOP_KEYS = frozenset({"width", "height", "background", "elements", "theme"})
_POINT_KEYS = frozenset({"x", "y"})


def _parse_points(obj: dict[str, object] | Any, *, path: str) -> tuple[Point, ...]:
    raw_pts = require_list(obj, "points", path=path, min_items=2, max_items=64)
    pts: list[Point] = []
    for p_idx, raw_p in enumerate(raw_pts):
        ppath = join_pointer(join_pointer(path, "points"), p_idx)
        pobj = require_mapping(raw_p, path=ppath)
        reject_unknown_keys(pobj, _POINT_KEYS, path=ppath)
        px = require_int(pobj, "x", path=ppath, minimum=0, maximum=2048)
        py = require_int(pobj, "y", path=ppath, minimum=0, maximum=2048)
        pts.append(Point(float(px), float(py)))
    return tuple(pts)


def parse_canvas_arguments(raw: object) -> CanvasArguments:
    obj = require_mapping(raw, path="")
    reject_unknown_keys(obj, _TOP_KEYS, path="")

    width = require_int(obj, "width", path="", minimum=64, maximum=2048)
    height = require_int(obj, "height", path="", minimum=64, maximum=2048)
    background = optional_str(
        obj,
        "background",
        path="",
        min_length=7,
        max_length=7,
        pattern=HEX_COLOR_PATTERN,
        pattern_hint="颜色必须为 #RRGGBB 十六进制格式。",
    )
    theme = optional_theme(obj, path="")

    raw_elements = require_list(obj, "elements", path="", min_items=1, max_items=128)
    elements: list[ParsedCanvasElement] = []

    for idx, raw_el in enumerate(raw_elements):
        epath = join_pointer("/elements", idx)
        eobj = require_mapping(raw_el, path=epath)
        kind = eobj.get("kind")

        if kind == "rect":
            reject_unknown_keys(
                eobj,
                frozenset({"kind", "x", "y", "width", "height", "fill", "radius"}),
                path=epath,
            )
            x = require_int(eobj, "x", path=epath, minimum=0, maximum=2048)
            y = require_int(eobj, "y", path=epath, minimum=0, maximum=2048)
            w = require_int(eobj, "width", path=epath, minimum=1, maximum=2048)
            h = require_int(eobj, "height", path=epath, minimum=1, maximum=2048)
            fill = require_str(
                eobj,
                "fill",
                path=epath,
                min_length=7,
                max_length=7,
                pattern=HEX_COLOR_PATTERN,
                pattern_hint="填充颜色必须为 #RRGGBB 格式。",
            )
            radius = optional_int(
                eobj, "radius", path=epath, minimum=0, maximum=1024, default=0
            )
            max_radius = min(w, h) // 2
            if radius > max_radius:
                raise invalid_arguments(
                    f"圆角半径 ({radius}) 不能大于短边的一半 ({max_radius})。",
                    path=join_pointer(epath, "radius"),
                )
            elements.append(
                ParsedRectElement(
                    kind="rect", x=x, y=y, width=w, height=h, fill=fill, radius=radius
                )
            )
        elif kind == "ellipse":
            reject_unknown_keys(
                eobj,
                frozenset({"kind", "x", "y", "width", "height", "fill"}),
                path=epath,
            )
            x = require_int(eobj, "x", path=epath, minimum=0, maximum=2048)
            y = require_int(eobj, "y", path=epath, minimum=0, maximum=2048)
            w = require_int(eobj, "width", path=epath, minimum=1, maximum=2048)
            h = require_int(eobj, "height", path=epath, minimum=1, maximum=2048)
            fill = require_str(
                eobj,
                "fill",
                path=epath,
                min_length=7,
                max_length=7,
                pattern=HEX_COLOR_PATTERN,
                pattern_hint="填充颜色必须为 #RRGGBB 格式。",
            )
            elements.append(
                ParsedEllipseElement(
                    kind="ellipse", x=x, y=y, width=w, height=h, fill=fill
                )
            )
        elif kind == "line":
            reject_unknown_keys(
                eobj, frozenset({"kind", "points", "color", "stroke"}), path=epath
            )
            pts = _parse_points(eobj, path=epath)
            color = require_str(
                eobj,
                "color",
                path=epath,
                min_length=7,
                max_length=7,
                pattern=HEX_COLOR_PATTERN,
                pattern_hint="线条颜色必须为 #RRGGBB 格式。",
            )
            stroke = optional_int(
                eobj, "stroke", path=epath, minimum=1, maximum=48, default=2
            )
            elements.append(
                ParsedLineElement(kind="line", points=pts, color=color, stroke=stroke)
            )
        elif kind == "arrow":
            reject_unknown_keys(
                eobj, frozenset({"kind", "points", "color", "stroke"}), path=epath
            )
            pts = _parse_points(eobj, path=epath)
            color = require_str(
                eobj,
                "color",
                path=epath,
                min_length=7,
                max_length=7,
                pattern=HEX_COLOR_PATTERN,
                pattern_hint="箭头颜色必须为 #RRGGBB 格式。",
            )
            stroke = optional_int(
                eobj, "stroke", path=epath, minimum=1, maximum=48, default=2
            )
            elements.append(
                ParsedArrowElement(kind="arrow", points=pts, color=color, stroke=stroke)
            )
        elif kind == "text":
            reject_unknown_keys(
                eobj,
                frozenset(
                    {
                        "kind",
                        "x",
                        "y",
                        "width",
                        "height",
                        "text",
                        "size",
                        "color",
                        "align",
                        "bold",
                    }
                ),
                path=epath,
            )
            x = require_int(eobj, "x", path=epath, minimum=0, maximum=2048)
            y = require_int(eobj, "y", path=epath, minimum=0, maximum=2048)
            w = require_int(eobj, "width", path=epath, minimum=1, maximum=2048)
            h = require_int(eobj, "height", path=epath, minimum=1, maximum=2048)
            text = require_str(eobj, "text", path=epath, min_length=1, max_length=320)
            size = require_int(eobj, "size", path=epath, minimum=10, maximum=180)
            color = optional_str(
                eobj,
                "color",
                path=epath,
                min_length=7,
                max_length=7,
                pattern=HEX_COLOR_PATTERN,
                pattern_hint="文字颜色必须为 #RRGGBB 格式。",
            )
            align = cast(
                "TextAlign",
                optional_enum(
                    eobj,
                    "align",
                    ("left", "center", "right"),
                    path=epath,
                    default="left",
                ),
            )
            bold = optional_bool(eobj, "bold", path=epath, default=False)
            elements.append(
                ParsedTextElement(
                    kind="text",
                    x=x,
                    y=y,
                    width=w,
                    height=h,
                    text=text,
                    size=size,
                    color=color,
                    align=align,
                    bold=bold,
                )
            )
        elif kind == "image":
            reject_unknown_keys(
                eobj,
                frozenset({"kind", "x", "y", "width", "height", "asset_id", "fit"}),
                path=epath,
            )
            x = require_int(eobj, "x", path=epath, minimum=0, maximum=2048)
            y = require_int(eobj, "y", path=epath, minimum=0, maximum=2048)
            w = require_int(eobj, "width", path=epath, minimum=1, maximum=2048)
            h = require_int(eobj, "height", path=epath, minimum=1, maximum=2048)
            asset_id = require_str(
                eobj,
                "asset_id",
                path=epath,
                min_length=1,
                max_length=70,
                pattern=ASSET_ID_PATTERN,
                pattern_hint="asset_id 必须为宿主提供的合法图片标识（格式 asset_...）。",
            )
            fit = cast(
                "ImageFit",
                optional_enum(
                    eobj, "fit", ("cover", "contain"), path=epath, default="contain"
                ),
            )
            elements.append(
                ParsedImageElement(
                    kind="image",
                    x=x,
                    y=y,
                    width=w,
                    height=h,
                    asset_id=asset_id,
                    fit=fit,
                )
            )
        else:
            raise invalid_arguments(
                "图元 kind 必须为 rect、ellipse、line、arrow、text 或 image。",
                path=join_pointer(epath, "kind"),
            )

    return CanvasArguments(
        width=width,
        height=height,
        background=background,
        elements=tuple(elements),
        theme=theme,
    )


__all__ = [
    "DRAW_CANVAS_DESCRIPTION",
    "DRAW_CANVAS_SCHEMA",
    "CanvasArguments",
    "ParsedArrowElement",
    "ParsedCanvasElement",
    "ParsedEllipseElement",
    "ParsedImageElement",
    "ParsedLineElement",
    "ParsedRectElement",
    "ParsedTextElement",
    "canvas_schema",
    "parse_canvas_arguments",
]
