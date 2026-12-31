"""Schema and strict validator for ``draw_card``."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal, TypeAlias, cast

from entari_plugin_htmlrender.tools.errors import invalid_arguments

if TYPE_CHECKING:
    from entari_plugin_htmlrender.graphics.layout import SemanticTone

from .common import (
    ASSET_ID_PATTERN,
    VALID_TONES,
    ThemeOption,
    join_pointer,
    optional_enum,
    optional_str,
    optional_theme,
    reject_unknown_keys,
    require_list,
    require_mapping,
    require_str,
    validate_str_value,
)

DRAW_CARD_DESCRIPTION = (
    "把通知、摘要、清单或指标排成一张卡片。只填文字和数据，自动决定高度和排版。"
)

_CARD_IMAGE_BLOCK_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "kind": {"type": "string", "enum": ["image"]},
        "asset_id": {
            "type": "string",
            "pattern": "^asset_[A-Za-z0-9_-]{1,64}$",
            "maxLength": 70,
            "description": "仅使用宿主在当前会话提供的图片 ID。",
        },
        "caption": {"type": "string", "minLength": 1, "maxLength": 100},
    },
    "required": ["kind", "asset_id"],
    "additionalProperties": False,
}

DRAW_CARD_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "minLength": 1, "maxLength": 80},
        "subtitle": {"type": "string", "minLength": 1, "maxLength": 140},
        "blocks": {
            "type": "array",
            "items": {
                "anyOf": [
                    {
                        "type": "object",
                        "properties": {
                            "kind": {"type": "string", "enum": ["text"]},
                            "text": {
                                "type": "string",
                                "minLength": 1,
                                "maxLength": 500,
                            },
                        },
                        "required": ["kind", "text"],
                        "additionalProperties": False,
                    },
                    {
                        "type": "object",
                        "properties": {
                            "kind": {"type": "string", "enum": ["list"]},
                            "items": {
                                "type": "array",
                                "items": {
                                    "type": "string",
                                    "minLength": 1,
                                    "maxLength": 120,
                                },
                                "minItems": 1,
                                "maxItems": 10,
                            },
                        },
                        "required": ["kind", "items"],
                        "additionalProperties": False,
                    },
                    {
                        "type": "object",
                        "properties": {
                            "kind": {"type": "string", "enum": ["metrics"]},
                            "items": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "label": {
                                            "type": "string",
                                            "minLength": 1,
                                            "maxLength": 24,
                                        },
                                        "value": {
                                            "type": "string",
                                            "minLength": 1,
                                            "maxLength": 40,
                                        },
                                        "tone": {
                                            "type": "string",
                                            "enum": [
                                                "normal",
                                                "accent",
                                                "positive",
                                                "warning",
                                                "negative",
                                            ],
                                        },
                                    },
                                    "required": ["label", "value"],
                                    "additionalProperties": False,
                                },
                                "minItems": 1,
                                "maxItems": 4,
                            },
                        },
                        "required": ["kind", "items"],
                        "additionalProperties": False,
                    },
                    _CARD_IMAGE_BLOCK_SCHEMA,
                    {
                        "type": "object",
                        "properties": {
                            "kind": {"type": "string", "enum": ["code"]},
                            "text": {
                                "type": "string",
                                "minLength": 1,
                                "maxLength": 500,
                            },
                        },
                        "required": ["kind", "text"],
                        "additionalProperties": False,
                    },
                ]
            },
            "minItems": 1,
            "maxItems": 8,
        },
        "footer": {"type": "string", "minLength": 1, "maxLength": 100},
        "theme": {
            "type": "string",
            "enum": ["auto", "light", "dark"],
            "description": "auto 沿用宿主主题，默认 auto。",
        },
    },
    "required": ["title", "blocks"],
    "additionalProperties": False,
}


def card_schema(*, allow_images: bool = True) -> dict[str, Any]:
    schema = deepcopy(DRAW_CARD_SCHEMA)
    if not allow_images:
        variants = schema["properties"]["blocks"]["items"]["anyOf"]
        schema["properties"]["blocks"]["items"]["anyOf"] = [
            v for v in variants if v["properties"]["kind"]["enum"] != ["image"]
        ]
    return schema


@dataclass(frozen=True, slots=True)
class ParsedCardTextBlock:
    kind: Literal["text"]
    text: str


@dataclass(frozen=True, slots=True)
class ParsedCardListBlock:
    kind: Literal["list"]
    items: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ParsedCardMetric:
    label: str
    value: str
    tone: SemanticTone


@dataclass(frozen=True, slots=True)
class ParsedCardMetricsBlock:
    kind: Literal["metrics"]
    items: tuple[ParsedCardMetric, ...]


@dataclass(frozen=True, slots=True)
class ParsedCardImageBlock:
    kind: Literal["image"]
    asset_id: str
    caption: str | None


@dataclass(frozen=True, slots=True)
class ParsedCardCodeBlock:
    kind: Literal["code"]
    text: str


ParsedCardBlock: TypeAlias = (
    ParsedCardTextBlock
    | ParsedCardListBlock
    | ParsedCardMetricsBlock
    | ParsedCardImageBlock
    | ParsedCardCodeBlock
)


@dataclass(frozen=True, slots=True)
class CardArguments:
    title: str
    subtitle: str | None
    blocks: tuple[ParsedCardBlock, ...]
    footer: str | None
    theme: ThemeOption


_TOP_KEYS = frozenset({"title", "subtitle", "blocks", "footer", "theme"})


def parse_card_arguments(raw: object) -> CardArguments:
    obj = require_mapping(raw, path="")
    reject_unknown_keys(obj, _TOP_KEYS, path="")

    title = require_str(obj, "title", path="", min_length=1, max_length=80)
    subtitle = optional_str(obj, "subtitle", path="", min_length=1, max_length=140)
    footer = optional_str(obj, "footer", path="", min_length=1, max_length=100)
    theme = optional_theme(obj, path="")

    raw_blocks = require_list(obj, "blocks", path="", min_items=1, max_items=8)
    blocks: list[ParsedCardBlock] = []
    for idx, raw_block in enumerate(raw_blocks):
        bpath = join_pointer("/blocks", idx)
        bobj = require_mapping(raw_block, path=bpath)
        kind = bobj.get("kind")
        if kind == "text":
            reject_unknown_keys(bobj, frozenset({"kind", "text"}), path=bpath)
            text = require_str(bobj, "text", path=bpath, min_length=1, max_length=500)
            blocks.append(ParsedCardTextBlock(kind="text", text=text))
        elif kind == "list":
            reject_unknown_keys(bobj, frozenset({"kind", "items"}), path=bpath)
            raw_items = require_list(
                bobj, "items", path=bpath, min_items=1, max_items=10
            )
            items = tuple(
                validate_str_value(
                    item,
                    path=join_pointer(join_pointer(bpath, "items"), i),
                    min_length=1,
                    max_length=120,
                )
                for i, item in enumerate(raw_items)
            )
            blocks.append(ParsedCardListBlock(kind="list", items=items))
        elif kind == "metrics":
            reject_unknown_keys(bobj, frozenset({"kind", "items"}), path=bpath)
            raw_items = require_list(
                bobj, "items", path=bpath, min_items=1, max_items=4
            )
            metrics: list[ParsedCardMetric] = []
            for i, raw_m in enumerate(raw_items):
                mpath = join_pointer(join_pointer(bpath, "items"), i)
                mobj = require_mapping(raw_m, path=mpath)
                reject_unknown_keys(
                    mobj, frozenset({"label", "value", "tone"}), path=mpath
                )
                label = require_str(
                    mobj, "label", path=mpath, min_length=1, max_length=24
                )
                value = require_str(
                    mobj, "value", path=mpath, min_length=1, max_length=40
                )
                tone = cast(
                    "SemanticTone",
                    optional_enum(
                        mobj, "tone", VALID_TONES, path=mpath, default="normal"
                    ),
                )
                metrics.append(ParsedCardMetric(label=label, value=value, tone=tone))
            blocks.append(ParsedCardMetricsBlock(kind="metrics", items=tuple(metrics)))
        elif kind == "image":
            reject_unknown_keys(
                bobj, frozenset({"kind", "asset_id", "caption"}), path=bpath
            )
            asset_id = require_str(
                bobj,
                "asset_id",
                path=bpath,
                min_length=1,
                max_length=70,
                pattern=ASSET_ID_PATTERN,
                pattern_hint="asset_id 必须为宿主提供的合法图片标识（格式 asset_...）。",
            )
            caption = optional_str(
                bobj, "caption", path=bpath, min_length=1, max_length=100
            )
            blocks.append(
                ParsedCardImageBlock(kind="image", asset_id=asset_id, caption=caption)
            )
        elif kind == "code":
            reject_unknown_keys(bobj, frozenset({"kind", "text"}), path=bpath)
            text = require_str(bobj, "text", path=bpath, min_length=1, max_length=500)
            blocks.append(ParsedCardCodeBlock(kind="code", text=text))
        else:
            raise invalid_arguments(
                "区块 kind 必须为 text、list、metrics、image 或 code。",
                path=join_pointer(bpath, "kind"),
            )

    return CardArguments(
        title=title,
        subtitle=subtitle,
        blocks=tuple(blocks),
        footer=footer,
        theme=theme,
    )


__all__ = [
    "DRAW_CARD_DESCRIPTION",
    "DRAW_CARD_SCHEMA",
    "CardArguments",
    "ParsedCardBlock",
    "ParsedCardCodeBlock",
    "ParsedCardImageBlock",
    "ParsedCardListBlock",
    "ParsedCardMetric",
    "ParsedCardMetricsBlock",
    "ParsedCardTextBlock",
    "card_schema",
    "parse_card_arguments",
]
