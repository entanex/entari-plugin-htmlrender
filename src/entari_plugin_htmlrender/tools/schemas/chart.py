"""Schema and strict validator for ``draw_chart``."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, cast

from entari_plugin_htmlrender.graphics.layout import ChartKind, ChartSeries
from entari_plugin_htmlrender.tools.errors import invalid_arguments

from .common import (
    ThemeOption,
    join_pointer,
    optional_str,
    optional_theme,
    reject_unknown_keys,
    require_enum,
    require_list,
    require_mapping,
    require_str,
    validate_number_value,
    validate_str_value,
)

DRAW_CHART_DESCRIPTION = (
    "用已有数值绘制柱状图、折线图或环形图。按分类顺序提供每一组数据，不要编造缺失值。"
)

DRAW_CHART_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "minLength": 1, "maxLength": 80},
        "kind": {"type": "string", "enum": ["bar", "line", "donut"]},
        "unit": {"type": "string", "minLength": 1, "maxLength": 16},
        "labels": {
            "type": "array",
            "items": {"type": "string", "minLength": 1, "maxLength": 32},
            "minItems": 1,
            "maxItems": 32,
            "description": "分类标签，按展示顺序填写。",
        },
        "series": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "minLength": 1, "maxLength": 32},
                    "values": {
                        "type": "array",
                        "items": {
                            "type": "number",
                            "minimum": -1000000000000.0,
                            "maximum": 1000000000000.0,
                        },
                        "minItems": 1,
                        "maxItems": 32,
                    },
                },
                "required": ["name", "values"],
                "additionalProperties": False,
            },
            "minItems": 1,
            "maxItems": 6,
            "description": "每组 values 长度须与 labels 相同。环形图只接受一组非负数据且总和大于零。",
        },
        "theme": {
            "type": "string",
            "enum": ["auto", "light", "dark"],
            "description": "auto 沿用宿主主题，默认 auto。",
        },
    },
    "required": ["title", "kind", "labels", "series"],
    "additionalProperties": False,
}


@dataclass(frozen=True, slots=True)
class ChartArguments:
    title: str
    kind: ChartKind
    unit: str | None
    labels: tuple[str, ...]
    series: tuple[ChartSeries, ...]
    theme: ThemeOption


_TOP_KEYS = frozenset({"title", "kind", "unit", "labels", "series", "theme"})
_SERIES_KEYS = frozenset({"name", "values"})


def parse_chart_arguments(raw: object) -> ChartArguments:
    obj = require_mapping(raw, path="")
    reject_unknown_keys(obj, _TOP_KEYS, path="")

    title = require_str(obj, "title", path="", min_length=1, max_length=80)
    kind = cast(
        "ChartKind",
        require_enum(obj, "kind", ("bar", "line", "donut"), path=""),
    )
    unit = optional_str(obj, "unit", path="", min_length=1, max_length=16)
    theme = optional_theme(obj, path="")

    raw_labels = require_list(obj, "labels", path="", min_items=1, max_items=32)
    labels: list[str] = []
    seen_labels: set[str] = set()
    for idx, raw_lbl in enumerate(raw_labels):
        lpath = join_pointer("/labels", idx)
        lbl = validate_str_value(raw_lbl, path=lpath, min_length=1, max_length=32)
        if lbl in seen_labels:
            raise invalid_arguments(
                f"分类标签 {lbl!r} 重复，请确保标签唯一。", path=lpath
            )
        seen_labels.add(lbl)
        labels.append(lbl)

    if kind == "line" and len(labels) < 2:
        raise invalid_arguments("折线图至少需要 2 个分类数据点。", path="/labels")

    raw_series = require_list(obj, "series", path="", min_items=1, max_items=6)
    if kind == "donut" and len(raw_series) != 1:
        raise invalid_arguments("环形图仅支持 1 组数据序列。", path="/series")

    series_list: list[ChartSeries] = []
    seen_names: set[str] = set()
    for s_idx, raw_s in enumerate(raw_series):
        spath = join_pointer("/series", s_idx)
        sobj = require_mapping(raw_s, path=spath)
        reject_unknown_keys(sobj, _SERIES_KEYS, path=spath)
        name = require_str(sobj, "name", path=spath, min_length=1, max_length=32)
        if name in seen_names:
            raise invalid_arguments(
                f"系列名称 {name!r} 重复，请确保每个系列名称唯一。",
                path=join_pointer(spath, "name"),
            )
        seen_names.add(name)

        vpath = join_pointer(spath, "values")
        raw_vals = require_list(sobj, "values", path=spath, min_items=1, max_items=32)
        if len(raw_vals) != len(labels):
            raise invalid_arguments(
                f"分类有 {len(labels)} 项，但这个序列只有 {len(raw_vals)} 项。请核对缺失的分类和数值。",
                path=vpath,
            )
        values: list[float] = []
        for v_idx, raw_v in enumerate(raw_vals):
            num = validate_number_value(raw_v, path=join_pointer(vpath, v_idx))
            if kind == "donut" and num < 0.0:
                raise invalid_arguments(
                    "环形图不允许出现负数。",
                    path=join_pointer(vpath, v_idx),
                )
            values.append(num)

        if kind == "donut" and sum(values) <= 0.0:
            raise invalid_arguments(
                "环形图数据总和必须大于 0。",
                path=vpath,
            )
        series_list.append(ChartSeries(name=name, values=tuple(values)))

    return ChartArguments(
        title=title,
        kind=kind,
        unit=unit,
        labels=tuple(labels),
        series=tuple(series_list),
        theme=theme,
    )


__all__ = [
    "DRAW_CHART_DESCRIPTION",
    "DRAW_CHART_SCHEMA",
    "ChartArguments",
    "parse_chart_arguments",
]
