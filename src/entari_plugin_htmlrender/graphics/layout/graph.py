"""Directed acyclic graph (DAG) layout engine for ``draw_diagram``."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
import math
from typing import TYPE_CHECKING, Literal, TypeAlias

from entari_plugin_htmlrender.graphics.primitives import (
    DrawArrow,
    DrawCommand,
    DrawPolygon,
    DrawRect,
    DrawText,
    Point,
    VectorScene,
)

from .text import measure_lines, wrap_text
from .theme import LayoutOverflow, ResolvedTheme, SemanticTone, palette_for

if TYPE_CHECKING:
    from entari_plugin_htmlrender.graphics.primitives import TextMeasurer

DiagramDirection: TypeAlias = Literal["TB", "LR"]
NodeShape: TypeAlias = Literal["process", "decision", "terminal"]


@dataclass(frozen=True, slots=True)
class DiagramNode:
    id: str
    label: str
    shape: NodeShape = "process"
    tone: SemanticTone = "normal"


@dataclass(frozen=True, slots=True)
class DiagramEdge:
    source: str
    target: str
    label: str | None = None


@dataclass(frozen=True, slots=True)
class DiagramLayoutSpec:
    nodes: tuple[DiagramNode, ...]
    edges: tuple[DiagramEdge, ...]
    title: str | None = None
    direction: DiagramDirection = "TB"
    theme: ResolvedTheme = "light"
    max_width: int = 2048
    max_height: int = 4096
    max_pixels: int = 4_194_304


@dataclass(slots=True)
class _MeasuredNode:
    node: DiagramNode
    order: int
    lines: tuple[str, ...]
    width: float
    height: float
    layer: int = 0
    x: float = 0.0
    y: float = 0.0

    @property
    def cx(self) -> float:
        return self.x + self.width / 2.0

    @property
    def cy(self) -> float:
        return self.y + self.height / 2.0


def _assign_layers(
    nodes: tuple[DiagramNode, ...],
    edges: tuple[DiagramEdge, ...],
) -> dict[str, int]:
    """Assign topological layers using longest-path layering with input-order ties."""
    order = {node.id: idx for idx, node in enumerate(nodes)}
    indegree: dict[str, int] = {node.id: 0 for node in nodes}
    outgoing: dict[str, list[str]] = defaultdict(list)

    for edge in edges:
        outgoing[edge.source].append(edge.target)
        indegree[edge.target] += 1

    queue: deque[str] = deque(node.id for node in nodes if indegree[node.id] == 0)
    layers: dict[str, int] = {node.id: 0 for node in nodes}

    while queue:
        nid = queue.popleft()
        cur_layer = layers[nid]
        for nxt in sorted(outgoing[nid], key=lambda item: order[item]):
            layers[nxt] = max(layers[nxt], cur_layer + 1)
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)

    return layers


def _truncate_alt(text: str, limit: int = 250) -> str:
    clean = " ".join(text.split())
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1].rstrip() + "…"


def _build_diagram_alt(spec: DiagramLayoutSpec) -> str:
    dir_cn = "从上到下" if spec.direction == "TB" else "从左到右"
    prefix = f"{spec.title}流程图" if spec.title else "流程图"
    node_names = "、".join(n.label for n in spec.nodes[:4])
    if len(spec.nodes) > 4:
        node_names += " 等"
    return _truncate_alt(
        f"{prefix}（{dir_cn}，共 {len(spec.nodes)} 个节点、{len(spec.edges)} 条连线）：{node_names}。"
    )


def layout_diagram(
    spec: DiagramLayoutSpec,
    measurer: TextMeasurer,
) -> tuple[VectorScene, str]:
    """Compute a layered DAG VectorScene and factual alt text."""
    palette = palette_for(spec.theme)
    font_size = 16
    edge_font_size = 13

    # 1. Measure each node
    measured: dict[str, _MeasuredNode] = {}
    for idx, node in enumerate(spec.nodes):
        max_text_w = 180.0 if node.shape == "decision" else 210.0
        lines = wrap_text(node.label, max_text_w, measurer, size=font_size, bold=True)
        text_w, text_h = measure_lines(lines, measurer, size=font_size, bold=True)
        if node.shape == "decision":
            # Diamond needs extra width/height so text fits inside the inscribed rect.
            w = max(148.0, text_w * 1.48 + 44.0)
            h = max(84.0, text_h * 1.65 + 34.0)
        elif node.shape == "terminal":
            w = max(136.0, text_w + 52.0)
            h = max(52.0, text_h + 24.0)
        else:
            w = max(140.0, text_w + 44.0)
            h = max(56.0, text_h + 26.0)
        measured[node.id] = _MeasuredNode(
            node=node,
            order=idx,
            lines=lines,
            width=w,
            height=h,
        )

    # 2. Layer assignment
    layer_map = _assign_layers(spec.nodes, spec.edges)
    by_layer: dict[int, list[_MeasuredNode]] = defaultdict(list)
    for node in spec.nodes:
        mn = measured[node.id]
        mn.layer = layer_map[node.id]
        by_layer[mn.layer].append(mn)

    sorted_layers = [
        sorted(by_layer[layer_idx], key=lambda m: m.order)
        for layer_idx in sorted(by_layer)
    ]

    # 3. Coordinate assignment
    margin_x = 44.0
    margin_y = 36.0
    title_block_h = 0.0
    title_lines: tuple[str, ...] = ()
    title_size = 24
    if spec.title:
        title_lines = wrap_text(spec.title, 760.0, measurer, size=title_size, bold=True)
        _, th = measure_lines(title_lines, measurer, size=title_size, bold=True)
        title_block_h = th + 24.0

    layer_gap = 78.0
    sibling_gap = 42.0

    if spec.direction == "TB":
        row_widths = [
            sum(m.width for m in row) + sibling_gap * max(0, len(row) - 1)
            for row in sorted_layers
        ]
        content_w = max(row_widths) if row_widths else 200.0
        total_w = max(480, math.ceil(content_w + 2.0 * margin_x))

        cursor_y = margin_y + title_block_h
        for row, rw in zip(sorted_layers, row_widths, strict=True):
            row_h = max(m.height for m in row)
            cursor_x = (total_w - rw) / 2.0
            for m in row:
                m.x = cursor_x
                m.y = cursor_y + (row_h - m.height) / 2.0
                cursor_x += m.width + sibling_gap
            cursor_y += row_h + layer_gap
        total_h = max(240, math.ceil(cursor_y - layer_gap + margin_y))
    else:
        col_heights = [
            sum(m.height for m in col) + sibling_gap * max(0, len(col) - 1)
            for col in sorted_layers
        ]
        content_h = max(col_heights) if col_heights else 160.0
        total_h = max(280, math.ceil(content_h + title_block_h + 2.0 * margin_y))

        cursor_x = margin_x
        top_offset = margin_y + title_block_h
        avail_h = total_h - top_offset - margin_y
        for col, ch in zip(sorted_layers, col_heights, strict=True):
            col_w = max(m.width for m in col)
            cursor_y = top_offset + (avail_h - ch) / 2.0
            for m in col:
                m.x = cursor_x + (col_w - m.width) / 2.0
                m.y = cursor_y
                cursor_y += m.height + sibling_gap
            cursor_x += col_w + layer_gap
        total_w = max(480, math.ceil(cursor_x - layer_gap + margin_x))

    if (
        total_w > spec.max_width
        or total_h > spec.max_height
        or total_w * total_h > spec.max_pixels
    ):
        alt_dir = "LR" if spec.direction == "TB" else "TB"
        raise LayoutOverflow(
            f"流程图尺寸 ({total_w}×{total_h}) 超出预算限制，请减少节点、缩短标签、切换方向为 {alt_dir} 或拆分图表。",
            path="/nodes",
        )

    commands: list[DrawCommand] = []

    # Optional title
    if spec.title and title_lines:
        commands.append(
            DrawText(
                x=margin_x,
                y=margin_y,
                width=float(total_w) - 2.0 * margin_x,
                height=title_block_h,
                lines=title_lines,
                size=title_size,
                color=palette.text_primary,
                align="center",
                bold=True,
            )
        )

    # 4. Draw edges first (behind nodes)
    edge_label_commands: list[DrawCommand] = []
    # Track parallel/skip-layer offsets so long edges route cleanly around nodes.
    long_edge_count = 0

    for edge in spec.edges:
        src = measured[edge.source]
        dst = measured[edge.target]
        layer_diff = dst.layer - src.layer

        if spec.direction == "TB":
            start = Point(src.cx, src.y + src.height)
            end = Point(dst.cx, dst.y)
            if layer_diff > 1:
                long_edge_count += 1
                side = 1.0 if long_edge_count % 2 == 1 else -1.0
                detour_x = (
                    max(src.x + src.width, dst.x + dst.width)
                    + 28.0 * ((long_edge_count + 1) // 2)
                    if side > 0
                    else min(src.x, dst.x) - 28.0 * ((long_edge_count + 1) // 2)
                )
                detour_x = max(16.0, min(float(total_w) - 16.0, detour_x))
                pts = (
                    start,
                    Point(start.x, start.y + 16.0),
                    Point(detour_x, start.y + 16.0),
                    Point(detour_x, end.y - 16.0),
                    Point(end.x, end.y - 16.0),
                    end,
                )
                label_anchor = Point(detour_x, (start.y + end.y) / 2.0)
            elif abs(start.x - end.x) < 1.0:
                pts = (start, end)
                label_anchor = Point(start.x, (start.y + end.y) / 2.0)
            else:
                mid_y = (start.y + end.y) / 2.0
                pts = (start, Point(start.x, mid_y), Point(end.x, mid_y), end)
                label_anchor = Point(end.x, (mid_y + end.y) / 2.0)
        else:
            start = Point(src.x + src.width, src.cy)
            end = Point(dst.x, dst.cy)
            if layer_diff > 1:
                long_edge_count += 1
                side = 1.0 if long_edge_count % 2 == 1 else -1.0
                detour_y = (
                    max(src.y + src.height, dst.y + dst.height)
                    + 24.0 * ((long_edge_count + 1) // 2)
                    if side > 0
                    else min(src.y, dst.y) - 24.0 * ((long_edge_count + 1) // 2)
                )
                detour_y = max(
                    margin_y + title_block_h, min(float(total_h) - 16.0, detour_y)
                )
                pts = (
                    start,
                    Point(start.x + 16.0, start.y),
                    Point(start.x + 16.0, detour_y),
                    Point(end.x - 16.0, detour_y),
                    Point(end.x - 16.0, end.y),
                    end,
                )
                label_anchor = Point((start.x + end.x) / 2.0, detour_y)
            elif abs(start.y - end.y) < 1.0:
                pts = (start, end)
                label_anchor = Point((start.x + end.x) / 2.0, start.y)
            else:
                mid_x = (start.x + end.x) / 2.0
                pts = (start, Point(mid_x, start.y), Point(mid_x, end.y), end)
                label_anchor = Point((mid_x + end.x) / 2.0, end.y)

        commands.append(
            DrawArrow(
                points=pts,
                color=palette.edge,
                stroke_width=2.0,
                head_length=10.0,
                head_width=8.0,
            )
        )

        if edge.label:
            lw, lh = measurer.measure_text(edge.label, size=edge_font_size)
            pill_w = lw + 14.0
            pill_h = max(lh, edge_font_size * 1.35) + 4.0
            px = max(
                8.0, min(float(total_w) - pill_w - 8.0, label_anchor.x - pill_w / 2.0)
            )
            py = max(
                8.0, min(float(total_h) - pill_h - 8.0, label_anchor.y - pill_h / 2.0)
            )
            edge_label_commands.append(
                DrawRect(
                    x=px,
                    y=py,
                    width=pill_w,
                    height=pill_h,
                    fill=palette.edge_label_bg,
                    stroke=palette.border,
                    stroke_width=1.0,
                    radius=pill_h / 2.0,
                )
            )
            edge_label_commands.append(
                DrawText(
                    x=px,
                    y=py + 2.0,
                    width=pill_w,
                    height=pill_h - 2.0,
                    lines=(edge.label,),
                    size=edge_font_size,
                    color=palette.text_secondary,
                    align="center",
                )
            )

    commands.extend(edge_label_commands)

    # 5. Draw nodes on top of edges
    for node in spec.nodes:
        m = measured[node.id]
        fill = (
            palette.tone_surface(node.tone)
            if node.tone != "normal"
            else palette.surface
        )
        stroke = (
            palette.tone_color(node.tone) if node.tone != "normal" else palette.border
        )
        text_color = (
            palette.tone_color(node.tone)
            if node.tone != "normal"
            else palette.text_primary
        )

        if node.shape == "decision":
            pts = (
                Point(m.cx, m.y),
                Point(m.x + m.width, m.cy),
                Point(m.cx, m.y + m.height),
                Point(m.x, m.cy),
            )
            commands.append(
                DrawPolygon(
                    points=pts,
                    fill=fill,
                    stroke=stroke,
                    stroke_width=2.0,
                )
            )
        elif node.shape == "terminal":
            commands.append(
                DrawRect(
                    x=m.x,
                    y=m.y,
                    width=m.width,
                    height=m.height,
                    fill=fill,
                    stroke=stroke,
                    stroke_width=2.0,
                    radius=m.height / 2.0,
                )
            )
        else:
            commands.append(
                DrawRect(
                    x=m.x,
                    y=m.y,
                    width=m.width,
                    height=m.height,
                    fill=fill,
                    stroke=stroke,
                    stroke_width=2.0,
                    radius=12.0,
                )
            )

        _, text_h = measure_lines(m.lines, measurer, size=font_size, bold=True)
        text_y = m.y + (m.height - text_h) / 2.0
        commands.append(
            DrawText(
                x=m.x + 12.0,
                y=text_y,
                width=max(20.0, m.width - 24.0),
                height=text_h,
                lines=m.lines,
                size=font_size,
                color=text_color,
                align="center",
                bold=True,
            )
        )

    scene = VectorScene(
        width=total_w,
        height=total_h,
        background=palette.background,
        commands=tuple(commands),
    )
    return scene, _build_diagram_alt(spec)


__all__ = [
    "DiagramDirection",
    "DiagramEdge",
    "DiagramLayoutSpec",
    "DiagramNode",
    "NodeShape",
    "layout_diagram",
]
