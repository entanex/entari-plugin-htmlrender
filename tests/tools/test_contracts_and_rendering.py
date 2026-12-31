"""Lean contract, rendering, and validation tests for built-in LLM drawing tools."""

from __future__ import annotations

from io import BytesIO
import json
from pathlib import Path
from typing import Any, Literal

from PIL import Image
import pytest

from entari_plugin_htmlrender.composition import build_runtime_plan
from entari_plugin_htmlrender.config import (
    DrawingToolsSettings,
    GraphicsSettings,
    HtmlRenderConfig,
)
from entari_plugin_htmlrender.entari.tools import (
    export_mcp_tools,
    export_openai_tools,
    export_tool_definitions,
)
from entari_plugin_htmlrender.rendering.artifacts import RenderedImage
from entari_plugin_htmlrender.tools import ASSET_ID_PATTERN, SimpleToolContext

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_ASSETS = REPO_ROOT / "docs" / "assets" / "llm-tools"


def _sample_image(
    fmt: Literal["PNG", "JPEG"] = "PNG", size: tuple[int, int] = (64, 48)
) -> bytes:
    buf = BytesIO()
    mode = "RGBA" if fmt == "PNG" else "RGB"
    color = (37, 99, 235, 255) if fmt == "PNG" else (22, 163, 74)
    with Image.new(mode, size, color) as img:
        img.save(buf, format=fmt)
    return buf.getvalue()


def _runtime(backend: Literal["pillow", "skia"] = "pillow"):
    if backend == "skia":
        pytest.importorskip("skia")
    config = HtmlRenderConfig(
        graphics=GraphicsSettings(backend=backend),
        tools=DrawingToolsSettings(enabled=True, backend=backend),
    )
    return build_runtime_plan(config).build_runtime()


def test_runtime_schemas_match_tools_json_and_host_exports() -> None:
    expected = json.loads((TOOLS_ASSETS / "tools.json").read_text("utf-8"))
    runtime = _runtime("pillow")

    assert export_tool_definitions(runtime.tools) == expected
    openai_tools = export_openai_tools(runtime.tools)
    mcp_tools = export_mcp_tools(runtime.tools)
    assert [t["function"]["name"] for t in openai_tools] == [
        t["name"] for t in mcp_tools
    ]
    assert all(
        t["type"] == "function" and "parameters" in t["function"] for t in openai_tools
    )

    no_img_ctx = SimpleToolContext(session_id="s1", supports_input_images=False)
    defs = {d.name: d.input_schema for d in runtime.tools.describe(no_img_ctx)}
    assert "image" not in [
        v["properties"]["kind"]["enum"][0]
        for v in defs["draw_card"]["properties"]["blocks"]["items"]["anyOf"]
    ]
    assert "image" not in [
        v["properties"]["kind"]["enum"][0]
        for v in defs["draw_canvas"]["properties"]["elements"]["items"]["anyOf"]
    ]


@pytest.mark.anyio
@pytest.mark.parametrize("backend", ["pillow", "skia"])
@pytest.mark.parametrize(
    ("tool_name", "example_file"),
    [
        ("draw_card", "draw_card.example.json"),
        ("draw_chart", "draw_chart.example.json"),
        ("draw_diagram", "draw_diagram.example.json"),
        ("draw_canvas", "draw_canvas.example.json"),
    ],
)
async def test_official_examples_render_valid_pngs_on_both_backends(
    backend: Literal["pillow", "skia"],
    tool_name: str,
    example_file: str,
) -> None:
    runtime = _runtime(backend)
    args = json.loads((TOOLS_ASSETS / example_file).read_text("utf-8"))
    ctx = SimpleToolContext(session_id=f"s-{backend}", call_id=f"c-{tool_name}")

    result = await runtime.tools.invoke(tool_name, args, context=ctx)
    assert result.ok, result.to_dict()
    assert result.image is not None

    payload = result.to_dict()
    assert payload["ok"] is True
    assert ASSET_ID_PATTERN.fullmatch(payload["asset_id"])
    assert payload["mime_type"] == "image/png"
    assert 1 <= len(payload["alt"]) <= 256

    parsed = RenderedImage.from_bytes(result.image.data, expected_format="png")
    assert (parsed.width, parsed.height) == (payload["width"], payload["height"])
    assert len(ctx.attachments) == 1


@pytest.mark.anyio
async def test_rich_layout_variants_and_canvas_z_order() -> None:
    runtime = _runtime("pillow")
    ctx = SimpleToolContext(
        session_id="rich",
        theme="dark",
        input_images={
            "asset_jpg_01": _sample_image("JPEG", (120, 80)),
            "asset_png_01": _sample_image("PNG", (60, 60)),
        },
    )

    # Rich card: auto->dark, CJK/newline/URL wrap, 4 metrics grid, code, image + caption, footer
    card_res = await runtime.tools.invoke(
        "draw_card",
        {
            "title": "巡检日报",
            "subtitle": "自动深色主题",
            "theme": "auto",
            "blocks": [
                {
                    "kind": "text",
                    "text": "中文换行与空格  测试。\nhttps://example.com/very/long/path/wrapping",
                },
                {
                    "kind": "metrics",
                    "items": [
                        {"label": "在线", "value": "12/12", "tone": "positive"},
                        {"label": "延迟", "value": "18ms", "tone": "accent"},
                        {"label": "告警", "value": "1", "tone": "warning"},
                        {"label": "错误", "value": "0", "tone": "negative"},
                    ],
                },
                {"kind": "code", "text": "def ok():\n    return True"},
                {"kind": "image", "asset_id": "asset_jpg_01", "caption": "缩略图"},
            ],
            "footer": "HTMLRender",
        },
        context=ctx,
    )
    assert card_res.ok and card_res.image is not None and card_res.image.width == 800

    # Charts: multi-series negative bar, all-zero bar, and donut
    for chart_args in (
        {
            "title": "季度利润",
            "kind": "bar",
            "unit": "万",
            "labels": ["Q1", "Q2", "Q3"],
            "series": [
                {"name": "2025", "values": [12, -5, 18]},
                {"name": "2026", "values": [15, 8, -3]},
            ],
            "theme": "dark",
        },
        {
            "title": "零值统计",
            "kind": "bar",
            "labels": ["A", "B"],
            "series": [{"name": "计数", "values": [0, 0]}],
        },
        {
            "title": "流量占比",
            "kind": "donut",
            "unit": "次",
            "labels": ["搜索", "直达", "外链"],
            "series": [{"name": "访问", "values": [420, 260, 180]}],
        },
    ):
        res = await runtime.tools.invoke("draw_chart", chart_args, context=ctx)
        assert res.ok, res.to_dict()

    # Diagram: LR direction, skip-layer edge, isolated node, all shapes & tones
    diag_res = await runtime.tools.invoke(
        "draw_diagram",
        {
            "title": "发布流",
            "direction": "LR",
            "theme": "dark",
            "nodes": [
                {"id": "s", "label": "开始", "shape": "terminal", "tone": "accent"},
                {"id": "c", "label": "通过？", "shape": "decision", "tone": "warning"},
                {"id": "b", "label": "构建", "shape": "process"},
                {"id": "d", "label": "上线", "shape": "terminal", "tone": "positive"},
                {"id": "m", "label": "独立监控", "shape": "process"},
            ],
            "edges": [
                {"from": "s", "to": "c"},
                {"from": "c", "to": "b", "label": "是"},
                {"from": "b", "to": "d"},
                {"from": "s", "to": "d", "label": "直达"},
            ],
        },
        context=ctx,
    )
    assert diag_res.ok

    # Canvas: all 6 element kinds + z-order verification
    canvas_res = await runtime.tools.invoke(
        "draw_canvas",
        {
            "width": 360,
            "height": 240,
            "background": "#FFFFFF",
            "elements": [
                {
                    "kind": "rect",
                    "x": 10,
                    "y": 10,
                    "width": 80,
                    "height": 80,
                    "fill": "#FF0000",
                },
                {
                    "kind": "rect",
                    "x": 20,
                    "y": 20,
                    "width": 60,
                    "height": 60,
                    "fill": "#0000FF",
                    "radius": 6,
                },
                {
                    "kind": "ellipse",
                    "x": 110,
                    "y": 20,
                    "width": 50,
                    "height": 50,
                    "fill": "#10B981",
                },
                {
                    "kind": "line",
                    "points": [{"x": 10, "y": 150}, {"x": 150, "y": 150}],
                    "color": "#334155",
                    "stroke": 3,
                },
                {
                    "kind": "arrow",
                    "points": [{"x": 170, "y": 150}, {"x": 300, "y": 150}],
                    "color": "#EF4444",
                    "stroke": 3,
                },
                {
                    "kind": "text",
                    "x": 10,
                    "y": 175,
                    "width": 200,
                    "height": 45,
                    "text": "标注",
                    "size": 22,
                    "align": "center",
                    "bold": True,
                },
                {
                    "kind": "image",
                    "x": 220,
                    "y": 20,
                    "width": 80,
                    "height": 80,
                    "asset_id": "asset_png_01",
                    "fit": "cover",
                },
            ],
        },
        context=ctx,
    )
    assert canvas_res.ok and canvas_res.image is not None
    with Image.open(BytesIO(canvas_res.image.data)) as img:
        pixel = img.convert("RGB").getpixel((50, 50))
        assert isinstance(pixel, tuple) and pixel[2] > 200 and pixel[0] < 50


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("tool_name", "arguments", "expected_code", "expected_path"),
    [
        (
            "draw_card",
            {"title": "T", "blocks": [{"kind": "text", "text": "x"}], "extra": 1},
            "invalid_arguments",
            "/extra",
        ),
        (
            "draw_card",
            {"title": "T", "blocks": [{"kind": "image", "asset_id": "/etc/passwd"}]},
            "invalid_arguments",
            "/blocks/0/asset_id",
        ),
        (
            "draw_chart",
            {
                "title": "访问",
                "kind": "line",
                "labels": ["A", "B", "C"],
                "series": [{"name": "S", "values": [1, 2]}],
            },
            "invalid_arguments",
            "/series/0/values",
        ),
        (
            "draw_chart",
            {
                "title": "NaN",
                "kind": "bar",
                "labels": ["A", "B"],
                "series": [{"name": "S", "values": [1, float("nan")]}],
            },
            "invalid_arguments",
            "",
        ),
        (
            "draw_chart",
            {
                "title": "环形负值",
                "kind": "donut",
                "labels": ["A", "B"],
                "series": [{"name": "S", "values": [10, -1]}],
            },
            "invalid_arguments",
            "/series/0/values/1",
        ),
        (
            "draw_chart",
            {
                "title": "环形零和",
                "kind": "donut",
                "labels": ["A", "B"],
                "series": [{"name": "S", "values": [0, 0]}],
            },
            "invalid_arguments",
            "/series/0/values",
        ),
        (
            "draw_diagram",
            {
                "nodes": [{"id": "a", "label": "A"}],
                "edges": [{"from": "a", "to": "missing"}],
            },
            "invalid_arguments",
            "/edges/0/to",
        ),
        (
            "draw_diagram",
            {
                "nodes": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}],
                "edges": [{"from": "a", "to": "b"}, {"from": "b", "to": "a"}],
            },
            "invalid_arguments",
            "/edges/1",
        ),
        (
            "draw_canvas",
            {
                "width": 200,
                "height": 200,
                "elements": [
                    {
                        "kind": "rect",
                        "x": 10,
                        "y": 10,
                        "width": 40,
                        "height": 20,
                        "fill": "#FF0000",
                        "radius": 15,
                    }
                ],
            },
            "invalid_arguments",
            "/elements/0/radius",
        ),
        (
            "draw_canvas",
            {
                "width": 200,
                "height": 200,
                "elements": [
                    {
                        "kind": "text",
                        "x": 10,
                        "y": 10,
                        "width": 30,
                        "height": 18,
                        "text": "很长很长的溢出文本测试",
                        "size": 24,
                    }
                ],
            },
            "layout_overflow",
            "/elements/0",
        ),
        (
            "draw_canvas",
            {
                "width": 200,
                "height": 200,
                "elements": [
                    {
                        "kind": "arrow",
                        "points": [{"x": 100, "y": 1}, {"x": 199, "y": 1}],
                        "color": "#000000",
                        "stroke": 4,
                    }
                ],
            },
            "layout_overflow",
            "/elements/0",
        ),
    ],
)
async def test_validation_and_bounds_errors_report_pointers(
    tool_name: str,
    arguments: dict[str, Any],
    expected_code: str,
    expected_path: str,
) -> None:
    runtime = _runtime("pillow")
    ctx = SimpleToolContext(session_id="val")
    res = await runtime.tools.invoke(tool_name, arguments, context=ctx)

    assert not res.ok
    payload = res.to_dict()
    assert payload["code"] == expected_code
    assert payload["path"] == expected_path
    assert payload["retryable"] is True
    assert ctx.attachments == []
