"""Chart layout engine for ``draw_chart`` (bar, line, donut)."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import TYPE_CHECKING, Literal, TypeAlias

from entari_plugin_htmlrender.graphics.primitives import (
    DrawCommand,
    DrawEllipse,
    DrawPolygon,
    DrawPolyline,
    DrawRect,
    DrawText,
    Point,
    VectorScene,
)

from .text import wrap_text
from .theme import LayoutOverflow, ResolvedTheme, ThemePalette, palette_for

if TYPE_CHECKING:
    from entari_plugin_htmlrender.graphics.primitives import TextMeasurer

ChartKind: TypeAlias = Literal["bar", "line", "donut"]


@dataclass(frozen=True, slots=True)
class ChartSeries:
    name: str
    values: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class ChartLayoutSpec:
    title: str
    kind: ChartKind
    labels: tuple[str, ...]
    series: tuple[ChartSeries, ...]
    unit: str | None = None
    theme: ResolvedTheme = "light"
    width: int = 960
    height: int = 540


def _format_number(value: float) -> str:
    if abs(value) < 1e-9:
        return "0"
    if abs(value - round(value)) < 1e-6:
        return f"{round(value):,}"
    if abs(value) >= 1000:
        return f"{value:,.1f}"
    return f"{value:.2f}".rstrip("0").rstrip(".")


def _nice_ticks(
    min_val: float, max_val: float, *, include_zero: bool, target_ticks: int = 5
) -> tuple[float, float, tuple[float, ...]]:
    low = min(min_val, 0.0) if include_zero else min_val
    high = max(max_val, 0.0) if include_zero else max_val
    if math.isclose(low, high, abs_tol=1e-9):
        if math.isclose(low, 0.0, abs_tol=1e-9):
            return 0.0, 4.0, (0.0, 1.0, 2.0, 3.0, 4.0)
        pad = abs(low) * 0.25 or 1.0
        low = min(0.0, low - pad) if include_zero else low - pad
        high = max(0.0, high + pad) if include_zero else high + pad

    span = high - low
    raw_step = span / max(1, target_ticks - 1)
    exponent = math.floor(math.log10(raw_step))
    magnitude = 10.0**exponent
    normalized = raw_step / magnitude
    if normalized <= 1.0:
        nice_step = 1.0 * magnitude
    elif normalized <= 2.0:
        nice_step = 2.0 * magnitude
    elif normalized <= 2.5:
        nice_step = 2.5 * magnitude
    elif normalized <= 5.0:
        nice_step = 5.0 * magnitude
    else:
        nice_step = 10.0 * magnitude

    nice_min = math.floor(low / nice_step) * nice_step
    nice_max = math.ceil(high / nice_step) * nice_step
    ticks: list[float] = []
    cur = nice_min
    while cur <= nice_max + nice_step * 0.25:
        ticks.append(0.0 if abs(cur) < 1e-9 else cur)
        cur += nice_step
        if len(ticks) > 12:
            break
    return nice_min, nice_max, tuple(ticks)


def _truncate_alt(text: str, limit: int = 250) -> str:
    clean = " ".join(text.split())
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1].rstrip() + "…"


def _build_chart_alt(spec: ChartLayoutSpec) -> str:
    unit = spec.unit or ""
    if spec.kind == "donut":
        s = spec.series[0]
        total = sum(s.values)
        pairs = sorted(
            zip(spec.labels, s.values, strict=True),
            key=lambda item: item[1],
            reverse=True,
        )
        top_desc = "、".join(
            f"{lbl} {_format_number(val)}{unit} ({val / total * 100:.1f}%)"
            for lbl, val in pairs[:3]
        )
        return _truncate_alt(
            f"{spec.title}环形图，合计 {_format_number(total)}{unit}，主要占比：{top_desc}。"
        )

    kind_cn = "柱状图" if spec.kind == "bar" else "折线图"
    if len(spec.series) == 1:
        s = spec.series[0]
        first_lbl, last_lbl = spec.labels[0], spec.labels[-1]
        min_v = min(s.values)
        max_v = max(s.values)
        return _truncate_alt(
            f"{spec.title}{kind_cn}（{first_lbl}至{last_lbl}，共 {len(spec.labels)} 项），"
            f"{s.name}范围 {_format_number(min_v)}{unit} 至 {_format_number(max_v)}{unit}。"
        )
    names = "、".join(s.name for s in spec.series)
    return _truncate_alt(
        f"{spec.title}{kind_cn}，包含 {len(spec.series)} 组数据（{names}），共 {len(spec.labels)} 个分类。"
    )


def _draw_legend(
    commands: list[DrawCommand],
    items: list[tuple[str, int]],
    *,
    x: float,
    y: float,
    max_width: float,
    palette: ThemePalette,
    measurer: TextMeasurer,
) -> float:
    """Draw a horizontal legend strip and return its height."""
    size = 14
    swatch = 12.0
    gap = 18.0
    cx = x
    cy = y
    lh = measurer.line_height(size)
    row_h = max(lh, swatch + 4.0)

    for label, color_idx in items:
        tw, _ = measurer.measure_text(label, size=size)
        item_w = swatch + 6.0 + tw
        if cx > x and cx + item_w > x + max_width:
            cx = x
            cy += row_h + 6.0
        color = palette.series_colors[color_idx % len(palette.series_colors)]
        commands.append(
            DrawRect(
                x=cx,
                y=cy + (row_h - swatch) / 2.0,
                width=swatch,
                height=swatch,
                fill=color,
                radius=3.0,
            )
        )
        commands.append(
            DrawText(
                x=cx + swatch + 6.0,
                y=cy,
                width=tw + 4.0,
                height=row_h,
                lines=(label,),
                size=size,
                color=palette.text_secondary,
            )
        )
        cx += item_w + gap
    return (cy - y) + row_h


def _ring_wedge_polygon(
    cx: float,
    cy: float,
    outer_r: float,
    inner_r: float,
    start_deg: float,
    end_deg: float,
) -> tuple[Point, ...]:
    sweep = max(0.5, end_deg - start_deg)
    steps = max(4, math.ceil(sweep / 3.0))
    outer_pts: list[Point] = []
    inner_pts: list[Point] = []
    for i in range(steps + 1):
        angle = math.radians(start_deg + sweep * (i / steps))
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        outer_pts.append(Point(cx + outer_r * cos_a, cy + outer_r * sin_a))
        inner_pts.append(Point(cx + inner_r * cos_a, cy + inner_r * sin_a))
    inner_pts.reverse()
    return tuple(outer_pts + inner_pts)


def _layout_donut(
    spec: ChartLayoutSpec,
    palette: ThemePalette,
    measurer: TextMeasurer,
    commands: list[DrawCommand],
    *,
    content_x: float,
    content_y: float,
    content_w: float,
    content_h: float,
) -> None:
    series = spec.series[0]
    total = sum(series.values)
    unit = spec.unit or ""

    ring_area_w = content_w * 0.52
    legend_x = content_x + ring_area_w + 24.0
    legend_w = content_w - ring_area_w - 24.0

    radius = min(ring_area_w, content_h) * 0.42
    inner_r = radius * 0.58
    cx = content_x + ring_area_w / 2.0
    cy = content_y + content_h / 2.0

    start_angle = -90.0
    for idx, val in enumerate(series.values):
        if val <= 0:
            continue
        sweep = (val / total) * 360.0
        color = palette.series_colors[idx % len(palette.series_colors)]
        pts = _ring_wedge_polygon(
            cx, cy, radius, inner_r, start_angle, start_angle + sweep
        )
        commands.append(
            DrawPolygon(
                points=pts,
                fill=color,
                stroke=palette.surface,
                stroke_width=2.0,
            )
        )
        start_angle += sweep

    # Center total label
    total_text = f"{_format_number(total)}{unit}"
    total_size = 24 if len(total_text) <= 10 else 18
    commands.append(
        DrawText(
            x=cx - inner_r + 8.0,
            y=cy - total_size * 0.8,
            width=inner_r * 2.0 - 16.0,
            height=total_size * 1.4,
            lines=(total_text,),
            size=total_size,
            color=palette.text_primary,
            align="center",
            bold=True,
        )
    )
    commands.append(
        DrawText(
            x=cx - inner_r + 8.0,
            y=cy + total_size * 0.45,
            width=inner_r * 2.0 - 16.0,
            height=20.0,
            lines=(series.name,),
            size=13,
            color=palette.text_muted,
            align="center",
        )
    )

    # Right-side vertical legend
    item_count = len(spec.labels)
    row_h = min(38.0, max(24.0, (content_h - 16.0) / max(1, item_count)))
    legend_total_h = row_h * item_count
    ly = content_y + max(0.0, (content_h - legend_total_h) / 2.0)
    font_size = 15 if row_h >= 30.0 else 13

    for idx, (label, val) in enumerate(zip(spec.labels, series.values, strict=True)):
        pct = (val / total) * 100.0
        color = palette.series_colors[idx % len(palette.series_colors)]
        y = ly + idx * row_h
        commands.append(
            DrawEllipse(
                x=legend_x,
                y=y + (row_h - 12.0) / 2.0,
                width=12.0,
                height=12.0,
                fill=color,
            )
        )
        stat_str = f"{_format_number(val)}{unit} ({pct:.1f}%)"
        stat_w, _ = measurer.measure_text(stat_str, size=font_size, bold=True)
        label_max_w = max(40.0, legend_w - 22.0 - stat_w - 12.0)
        lbl_lines = wrap_text(label, label_max_w, measurer, size=font_size)
        commands.append(
            DrawText(
                x=legend_x + 20.0,
                y=y + (row_h - font_size * 1.3) / 2.0,
                width=label_max_w,
                height=row_h,
                lines=(lbl_lines[0],),
                size=font_size,
                color=palette.text_primary,
            )
        )
        commands.append(
            DrawText(
                x=legend_x + legend_w - stat_w - 4.0,
                y=y + (row_h - font_size * 1.3) / 2.0,
                width=stat_w + 4.0,
                height=row_h,
                lines=(stat_str,),
                size=font_size,
                color=palette.text_secondary,
                align="right",
                bold=True,
            )
        )


def _layout_cartesian(
    spec: ChartLayoutSpec,
    palette: ThemePalette,
    measurer: TextMeasurer,
    commands: list[DrawCommand],
    *,
    content_x: float,
    content_y: float,
    content_w: float,
    content_h: float,
) -> None:
    all_values = [v for s in spec.series for v in s.values]
    raw_min = min(all_values)
    raw_max = max(all_values)
    include_zero = spec.kind == "bar" or raw_min >= 0.0
    y_min, y_max, ticks = _nice_ticks(raw_min, raw_max, include_zero=include_zero)
    y_span = max(1e-9, y_max - y_min)

    tick_size = 13
    tick_labels = [_format_number(t) for t in ticks]
    max_tick_w = max(
        measurer.measure_text(lbl, size=tick_size)[0] for lbl in tick_labels
    )

    x_label_size = 13 if len(spec.labels) <= 12 else 11
    x_axis_h = 46.0
    plot_left = content_x + max_tick_w + 14.0
    plot_right = content_x + content_w - 12.0
    plot_top = content_y + 20.0
    plot_bottom = content_y + content_h - x_axis_h
    plot_w = plot_right - plot_left
    plot_h = plot_bottom - plot_top

    if plot_w < 80.0 or plot_h < 80.0:
        raise LayoutOverflow(
            "图表绘图区域空间不足，请减少标签数量或缩短标签文本。",
            path="/labels",
        )

    def y_of(val: float) -> float:
        return plot_bottom - ((val - y_min) / y_span) * plot_h

    # Gridlines & Y-axis ticks
    for tick, lbl in zip(ticks, tick_labels, strict=True):
        ty = y_of(tick)
        is_zero = abs(tick) < 1e-9
        commands.append(
            DrawPolyline(
                points=(Point(plot_left, ty), Point(plot_right, ty)),
                color=palette.border if is_zero else palette.grid,
                stroke_width=1.5 if is_zero else 1.0,
            )
        )
        commands.append(
            DrawText(
                x=content_x,
                y=ty - tick_size * 0.65,
                width=max_tick_w + 4.0,
                height=tick_size * 1.4,
                lines=(lbl,),
                size=tick_size,
                color=palette.text_muted,
                align="right",
            )
        )

    n_cats = len(spec.labels)
    n_series = len(spec.series)
    cat_slot = plot_w / n_cats

    # X-axis labels (stepped if crowded)
    max_x_lbl_w = max(
        measurer.measure_text(lbl, size=x_label_size)[0] for lbl in spec.labels
    )
    label_step = 1
    if cat_slot < min(max_x_lbl_w + 8.0, 44.0) and n_cats > 8:
        label_step = math.ceil(48.0 / max(1.0, cat_slot))

    for i, lbl in enumerate(spec.labels):
        if i % label_step != 0 and i != n_cats - 1:
            continue
        cx = plot_left + (i + 0.5) * cat_slot
        box_w = max(32.0, cat_slot * label_step - 6.0)
        wrapped = wrap_text(lbl, box_w, measurer, size=x_label_size)[:2]
        commands.append(
            DrawText(
                x=cx - box_w / 2.0,
                y=plot_bottom + 8.0,
                width=box_w,
                height=x_axis_h - 8.0,
                lines=wrapped,
                size=x_label_size,
                color=palette.text_secondary,
                align="center",
            )
        )

    if spec.kind == "bar":
        zero_y = y_of(0.0)
        group_pad = min(20.0, cat_slot * 0.2)
        group_w = max(6.0, cat_slot - group_pad)
        bar_gap = 4.0 if n_series > 1 else 0.0
        bar_w = max(3.0, (group_w - bar_gap * (n_series - 1)) / n_series)
        show_values = bar_w >= 28.0 and n_cats * n_series <= 24

        for c_idx in range(n_cats):
            gx = plot_left + c_idx * cat_slot + (cat_slot - group_w) / 2.0
            for s_idx, series in enumerate(spec.series):
                val = series.values[c_idx]
                vy = y_of(val)
                bx = gx + s_idx * (bar_w + bar_gap)
                top = min(vy, zero_y)
                height = abs(zero_y - vy)
                color = palette.series_colors[s_idx % len(palette.series_colors)]
                if height >= 1.0:
                    commands.append(
                        DrawRect(
                            x=bx,
                            y=top,
                            width=bar_w,
                            height=height,
                            fill=color,
                            radius=min(4.0, bar_w / 3.0, height / 2.0),
                        )
                    )
                if show_values:
                    val_str = _format_number(val)
                    lbl_y = top - 18.0 if val >= 0 else top + height + 3.0
                    commands.append(
                        DrawText(
                            x=bx - 12.0,
                            y=lbl_y,
                            width=bar_w + 24.0,
                            height=16.0,
                            lines=(val_str,),
                            size=12,
                            color=palette.text_secondary,
                            align="center",
                        )
                    )
    else:
        # Line chart
        show_values = n_cats <= 12 and n_series <= 2
        for s_idx, series in enumerate(spec.series):
            color = palette.series_colors[s_idx % len(palette.series_colors)]
            pts = tuple(
                Point(plot_left + (c_idx + 0.5) * cat_slot, y_of(val))
                for c_idx, val in enumerate(series.values)
            )
            commands.append(DrawPolyline(points=pts, color=color, stroke_width=3.0))
            for pt, val in zip(pts, series.values, strict=True):
                commands.append(
                    DrawEllipse(
                        x=pt.x - 5.5,
                        y=pt.y - 5.5,
                        width=11.0,
                        height=11.0,
                        fill=palette.surface,
                        stroke=color,
                        stroke_width=2.5,
                    )
                )
                if show_values:
                    val_str = _format_number(val)
                    commands.append(
                        DrawText(
                            x=pt.x - 36.0,
                            y=pt.y - 24.0,
                            width=72.0,
                            height=18.0,
                            lines=(val_str,),
                            size=12,
                            color=palette.text_primary,
                            align="center",
                            bold=True,
                        )
                    )


def layout_chart(
    spec: ChartLayoutSpec,
    measurer: TextMeasurer,
) -> tuple[VectorScene, str]:
    """Compute a complete VectorScene and factual alt text for a chart."""
    palette = palette_for(spec.theme)
    width = spec.width
    height = spec.height
    outer = 24.0
    pad_x = 32.0
    pad_y = 28.0

    commands: list[DrawCommand] = [
        DrawRect(
            x=outer,
            y=outer,
            width=float(width) - 2.0 * outer,
            height=float(height) - 2.0 * outer,
            fill=palette.surface,
            stroke=palette.border,
            stroke_width=1.5,
            radius=16.0,
        )
    ]

    content_x = outer + pad_x
    content_w = float(width) - 2.0 * content_x
    cursor_y = outer + pad_y

    # Header: Title + optional Unit
    title_size = 24
    title_lines = wrap_text(
        spec.title, content_w - 110.0, measurer, size=title_size, bold=True
    )
    title_h = len(title_lines) * measurer.line_height(title_size, bold=True)
    commands.append(
        DrawText(
            x=content_x,
            y=cursor_y,
            width=content_w - 110.0,
            height=title_h,
            lines=title_lines,
            size=title_size,
            color=palette.text_primary,
            bold=True,
        )
    )
    if spec.unit:
        unit_text = f"单位：{spec.unit}"
        commands.append(
            DrawText(
                x=content_x + content_w - 120.0,
                y=cursor_y + 6.0,
                width=120.0,
                height=22.0,
                lines=(unit_text,),
                size=14,
                color=palette.text_muted,
                align="right",
            )
        )
    cursor_y += title_h + 8.0

    # Legend for cartesian charts (when >1 series, or single series with name)
    if spec.kind != "donut" and len(spec.series) >= 1:
        legend_items = [(s.name, idx) for idx, s in enumerate(spec.series)]
        legend_h = _draw_legend(
            commands,
            legend_items,
            x=content_x,
            y=cursor_y,
            max_width=content_w,
            palette=palette,
            measurer=measurer,
        )
        cursor_y += legend_h + 10.0

    content_h = (float(height) - outer - pad_y) - cursor_y
    if content_h < 140.0:
        raise LayoutOverflow(
            "图表内容区域高度不足，请缩短标题或减少系列数量。",
            path="/title",
        )

    if spec.kind == "donut":
        _layout_donut(
            spec,
            palette,
            measurer,
            commands,
            content_x=content_x,
            content_y=cursor_y,
            content_w=content_w,
            content_h=content_h,
        )
    else:
        _layout_cartesian(
            spec,
            palette,
            measurer,
            commands,
            content_x=content_x,
            content_y=cursor_y,
            content_w=content_w,
            content_h=content_h,
        )

    scene = VectorScene(
        width=width,
        height=height,
        background=palette.background,
        commands=tuple(commands),
    )
    return scene, _build_chart_alt(spec)


__all__ = [
    "ChartKind",
    "ChartLayoutSpec",
    "ChartSeries",
    "layout_chart",
]
