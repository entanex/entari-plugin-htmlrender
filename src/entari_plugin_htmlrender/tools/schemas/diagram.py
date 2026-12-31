"""Schema and strict validator for ``draw_diagram``."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any, cast

from entari_plugin_htmlrender.graphics.layout import (
    DiagramDirection,
    DiagramEdge,
    DiagramNode,
    NodeShape,
    SemanticTone,
)
from entari_plugin_htmlrender.tools.errors import invalid_arguments

from .common import (
    NODE_ID_PATTERN,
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
)

DRAW_DIAGRAM_DESCRIPTION = (
    "将流程、依赖或组织关系绘制成有向图。只描述节点和连线，自动布局。"
)

DRAW_DIAGRAM_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "minLength": 1, "maxLength": 80},
        "direction": {
            "type": "string",
            "enum": ["TB", "LR"],
            "description": "TB 从上到下，LR 从左到右。默认 TB。",
        },
        "nodes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {
                        "type": "string",
                        "pattern": "^[a-zA-Z][a-zA-Z0-9_-]{0,31}$",
                        "maxLength": 32,
                    },
                    "label": {"type": "string", "minLength": 1, "maxLength": 56},
                    "shape": {
                        "type": "string",
                        "enum": ["process", "decision", "terminal"],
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
                "required": ["id", "label"],
                "additionalProperties": False,
            },
            "minItems": 1,
            "maxItems": 32,
        },
        "edges": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "from": {
                        "type": "string",
                        "pattern": "^[a-zA-Z][a-zA-Z0-9_-]{0,31}$",
                        "maxLength": 32,
                    },
                    "to": {
                        "type": "string",
                        "pattern": "^[a-zA-Z][a-zA-Z0-9_-]{0,31}$",
                        "maxLength": 32,
                    },
                    "label": {"type": "string", "minLength": 1, "maxLength": 24},
                },
                "required": ["from", "to"],
                "additionalProperties": False,
            },
            "minItems": 0,
            "maxItems": 64,
            "description": "起点和终点必须使用已声明的节点 ID。",
        },
        "theme": {
            "type": "string",
            "enum": ["auto", "light", "dark"],
            "description": "auto 沿用宿主主题，默认 auto。",
        },
    },
    "required": ["nodes", "edges"],
    "additionalProperties": False,
}


@dataclass(frozen=True, slots=True)
class DiagramArguments:
    title: str | None
    direction: DiagramDirection
    nodes: tuple[DiagramNode, ...]
    edges: tuple[DiagramEdge, ...]
    theme: ThemeOption


_TOP_KEYS = frozenset({"title", "direction", "nodes", "edges", "theme"})
_NODE_KEYS = frozenset({"id", "label", "shape", "tone"})
_EDGE_KEYS = frozenset({"from", "to", "label"})


def _check_acyclic(
    nodes: list[DiagramNode],
    edges: list[tuple[int, DiagramEdge]],
) -> None:
    """Detect directed cycles via DFS and report the offending edge index."""
    adj: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for idx, edge in edges:
        adj[edge.source].append((edge.target, idx))

    # 0 = unvisited, 1 = visiting, 2 = done
    state: dict[str, int] = {node.id: 0 for node in nodes}

    def dfs(nid: str) -> None:
        state[nid] = 1
        for nxt, edge_idx in adj[nid]:
            if state[nxt] == 1:
                raise invalid_arguments(
                    f"检测到有向环（连线 {nid} -> {nxt}），首版流程图仅支持有向无环图。",
                    path=join_pointer("/edges", edge_idx),
                )
            if state[nxt] == 0:
                dfs(nxt)
        state[nid] = 2

    for node in nodes:
        if state[node.id] == 0:
            dfs(node.id)


def parse_diagram_arguments(raw: object) -> DiagramArguments:
    obj = require_mapping(raw, path="")
    reject_unknown_keys(obj, _TOP_KEYS, path="")

    title = optional_str(obj, "title", path="", min_length=1, max_length=80)
    direction = cast(
        "DiagramDirection",
        optional_enum(obj, "direction", ("TB", "LR"), path="", default="TB"),
    )
    theme = optional_theme(obj, path="")

    raw_nodes = require_list(obj, "nodes", path="", min_items=1, max_items=32)
    nodes: list[DiagramNode] = []
    node_ids: set[str] = set()
    for idx, raw_n in enumerate(raw_nodes):
        npath = join_pointer("/nodes", idx)
        nobj = require_mapping(raw_n, path=npath)
        reject_unknown_keys(nobj, _NODE_KEYS, path=npath)
        nid = require_str(
            nobj,
            "id",
            path=npath,
            min_length=1,
            max_length=32,
            pattern=NODE_ID_PATTERN,
            pattern_hint="节点 id 必须以字母开头，仅含字母、数字、下划线或连字符。",
        )
        if nid in node_ids:
            raise invalid_arguments(
                f"节点 ID {nid!r} 重复，请确保每个节点 ID 唯一。",
                path=join_pointer(npath, "id"),
            )
        node_ids.add(nid)
        label = require_str(nobj, "label", path=npath, min_length=1, max_length=56)
        shape = cast(
            "NodeShape",
            optional_enum(
                nobj,
                "shape",
                ("process", "decision", "terminal"),
                path=npath,
                default="process",
            ),
        )
        tone = cast(
            "SemanticTone",
            optional_enum(nobj, "tone", VALID_TONES, path=npath, default="normal"),
        )
        nodes.append(DiagramNode(id=nid, label=label, shape=shape, tone=tone))

    raw_edges = require_list(obj, "edges", path="", min_items=0, max_items=64)
    indexed_edges: list[tuple[int, DiagramEdge]] = []
    for idx, raw_e in enumerate(raw_edges):
        epath = join_pointer("/edges", idx)
        eobj = require_mapping(raw_e, path=epath)
        reject_unknown_keys(eobj, _EDGE_KEYS, path=epath)
        src = require_str(
            eobj,
            "from",
            path=epath,
            min_length=1,
            max_length=32,
            pattern=NODE_ID_PATTERN,
            pattern_hint="连线起点必须是合法的节点 ID。",
        )
        dst = require_str(
            eobj,
            "to",
            path=epath,
            min_length=1,
            max_length=32,
            pattern=NODE_ID_PATTERN,
            pattern_hint="连线终点必须是合法的节点 ID。",
        )
        if src not in node_ids:
            raise invalid_arguments(
                f"连线起点 {src!r} 未在 nodes 中声明。",
                path=join_pointer(epath, "from"),
            )
        if dst not in node_ids:
            raise invalid_arguments(
                f"连线终点 {dst!r} 未在 nodes 中声明。",
                path=join_pointer(epath, "to"),
            )
        if src == dst:
            raise invalid_arguments(
                f"不支持自环连线 ({src} -> {dst})。",
                path=epath,
            )
        elabel = optional_str(eobj, "label", path=epath, min_length=1, max_length=24)
        indexed_edges.append((idx, DiagramEdge(source=src, target=dst, label=elabel)))

    _check_acyclic(nodes, indexed_edges)

    return DiagramArguments(
        title=title,
        direction=direction,
        nodes=tuple(nodes),
        edges=tuple(edge for _, edge in indexed_edges),
        theme=theme,
    )


__all__ = [
    "DRAW_DIAGRAM_DESCRIPTION",
    "DRAW_DIAGRAM_SCHEMA",
    "DiagramArguments",
    "parse_diagram_arguments",
]
