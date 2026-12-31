---
name: htmlrender-drawing-tools
description: Use when calling or integrating entari-plugin-htmlrender's built-in LLM drawing tools (draw_card, draw_chart, draw_diagram, draw_canvas) to generate PNG cards, charts, DAG diagrams, or freeform canvases, or when wiring DrawingToolSet into Entari plugins, OpenAI Function Calling agents, or MCP servers.
---

# HTMLRender LLM Drawing Tools

Use `entari-plugin-htmlrender` built-in drawing tools to render deterministic PNG images from structured JSON arguments via Pillow or Skia. The model supplies content and structure; HTMLRender handles typography, CJK wrapping, layout, bounds checking, and PNG encoding; the host handles attachment delivery.

## 1. Tool Selection Rules (For Tool-Calling Agents)

Always pick the highest-level semantic tool first. Use `draw_canvas` only when exact pixel coordinates or z-order layering are part of the requirement.

| User intent | Tool | What you provide | What HTMLRender handles |
| --- | --- | --- | --- |
| Notices, summaries, checklists, KPI cards, code snippets | `draw_card` | `title`, optional `subtitle`/`footer`, 1–8 `blocks` (`text`, `list`, `metrics`, `code`, `image`) | 800px width, auto height, CJK wrapping, metric grid wrapping, aspect-fit images |
| Trends, rankings, comparisons, proportions | `draw_chart` | `title`, `kind` (`bar`, `line`, `donut`), `labels`, `series`, optional `unit` | 960×540 canvas, axes, nice ticks, gridlines, legend, markers, negative bars, percentages |
| Flowcharts, architecture, dependencies, org trees | `draw_diagram` | `nodes` (1–32), `edges` (0–64), optional `title`, `direction` (`TB` or `LR`) | DAG topological layering, node sizing (`process`/`decision`/`terminal`), edge routing, arrows |
| Diagrams with explicit coordinates, annotations, layered panels | `draw_canvas` | `width` (64–2048), `height` (64–2048), `elements` (1–128) | Z-order drawing (`rect`, `ellipse`, `line`, `arrow`, `text`, `image`), exact bounds checking |

### Hard Rules When Calling Tools

- **Never fabricate missing data**: If a chart series is missing values, ask the user. Do not fill missing values with `0`, `null`, or guesses.
- **No unknown fields**: Every tool schema sets `additionalProperties: false`. Do not send extra keys (no `version`, `backend`, `session_id`, file paths, or URLs).
- **Theme**: Optional `theme` is `"auto"` (default, inherits host theme), `"light"`, or `"dark"`.
- **Attachments**: Only pass `asset_id` values explicitly provided by the host in the current session (`^asset_[A-Za-z0-9_-]{1,64}$`). Never invent IDs or pass local paths / HTTP URLs.
- **After success**: The host receives the PNG bytes and returns `{ok: true, asset_id, mime_type, width, height, alt}`. Reference the image naturally; never output Base64 or repeat the raw JSON parameters.

## 2. Per-Tool Constraints & Minimal Examples

### `draw_card`

- Required: `title` (1–80 chars), `blocks` (1–8 items). Optional: `subtitle` (≤140), `footer` (≤100), `theme`.
- Block kinds:
  - `{"kind": "text", "text": "..."}` (≤500 chars)
  - `{"kind": "list", "items": ["..."]}` (1–10 items, each ≤120 chars)
  - `{"kind": "metrics", "items": [{"label": "...", "value": "...", "tone": "normal|accent|positive|warning|negative"}]}` (1–4 items)
  - `{"kind": "code", "text": "..."}` (≤500 chars, monospace, preserves indentation)
  - `{"kind": "image", "asset_id": "asset_...", "caption": "..."}` (only when host enables input images)

```json
{
  "title": "周末读书会",
  "subtitle": "周六 14:00 · 一楼阅览室",
  "blocks": [
    {
      "kind": "metrics",
      "items": [
        {"label": "已报名", "value": "18 人"},
        {"label": "剩余名额", "value": "6 人", "tone": "accent"}
      ]
    },
    {"kind": "list", "items": ["自带一本想交换的书", "准备三分钟分享"]}
  ],
  "theme": "light"
}
```

### `draw_chart`

- Required: `title` (≤80), `kind` (`bar` | `line` | `donut`), `labels` (1–32 unique strings, each ≤32 chars), `series` (1–6 items with unique `name` and finite numeric `values`). Optional: `unit` (≤16), `theme`.
- Cross-field rules:
  - Every `series[i].values` length MUST equal `len(labels)`.
  - `line` requires at least 2 labels.
  - `donut` requires exactly 1 series, all values `>= 0`, and `sum(values) > 0` (recommended ≤8 labels).

```json
{
  "title": "本周访问量",
  "kind": "line",
  "unit": "次",
  "labels": ["周一", "周二", "周三", "周四", "周五"],
  "series": [{"name": "访问量", "values": [120, 168, 151, 202, 248]}]
}
```

### `draw_diagram`

- Required: `nodes` (1–32), `edges` (0–64). Optional: `title` (≤80), `direction` (`TB` default | `LR`), `theme`.
- Node: `id` (`^[a-zA-Z][a-zA-Z0-9_-]{0,31}$`, unique), `label` (≤56), optional `shape` (`process` | `decision` | `terminal`), optional `tone`.
- Edge: `from`, `to` (both must exist in `nodes`), optional `label` (≤24).
- Must be a DAG: self-loops and directed cycles are rejected.

```json
{
  "title": "选择渲染后端",
  "direction": "TB",
  "nodes": [
    {"id": "js", "label": "需要执行页面脚本吗？", "shape": "decision"},
    {"id": "browser", "label": "Playwright"},
    {"id": "static", "label": "Takumi"}
  ],
  "edges": [
    {"from": "js", "to": "browser", "label": "是"},
    {"from": "js", "to": "static", "label": "否"}
  ]
}
```

### `draw_canvas`

- Required: `width` (64–2048), `height` (64–2048), `elements` (1–128). Optional: `background` (`#RRGGBB`), `theme`.
- Origin `(0, 0)` is top-left; later elements paint over earlier ones.
- Element kinds: `rect` (`radius <= min(width, height) // 2`), `ellipse`, `line` (2–64 points, `stroke` 1–48), `arrow` (2–64 points, `stroke` 1–48), `text` (`size` 10–180, optional `color`/`align`/`bold`), `image` (`asset_id`, `fit`: `contain` | `cover`).
- All elements — including line stroke half-widths, arrowhead wings, and wrapped text — must stay strictly within `[0, width] × [0, height]`.

## 3. Recovering From Errors

Error responses have the shape `{ok: false, code, path, message, retryable}`. Never blindly retry identical arguments.

| `code` | How to respond |
| --- | --- |
| `invalid_arguments` | Inspect JSON Pointer `path` (e.g. `/series/1/values`, `/edges/2`). Fix the field or ask the user if data is missing. |
| `layout_overflow` | Shorten text, reduce font size, widen text box, switch diagram `direction`, or split into smaller visuals. Keep original numbers intact. |
| `budget_exceeded` | Reduce canvas size, element count, or text length. If `retryable` is `false` (e.g. turn limit reached), stop retrying. |
| `asset_unavailable` | Ask the user to re-upload the image. Never guess another `asset_id`. |
| `tool_unavailable` | Tell the user drawing tools are not enabled or lack a graphics backend in this host. Do not retry. |
| `render_failed` | Report a brief safe failure summary to the user. Do not retry automatically. |

## 4. Host Integration Guide (For Coding Agents)

### Configuration (`HtmlRenderConfig`)

Built-in drawing tools are **disabled by default**. Enable them explicitly and ensure `[pillow]` or `[skia]` is installed:

```yaml
plugins:
  htmlrender:
    graphics:
      backend: pillow # or skia
    tools:
      enabled: true
      allowed_tools: [draw_card, draw_chart, draw_diagram, draw_canvas]
      allow_input_images: true
```

### Entari DI & Tool Execution

Inject `DrawingToolSet` directly (or access `service.tools` on `HtmlRenderService`). Do not cache the service in module globals across hot reloads.

```python
from entari_plugin_htmlrender.entari.tools import (
    export_mcp_tools,
    export_openai_tools,
)
from entari_plugin_htmlrender.tools import DrawingToolSet, SimpleToolContext


async def handle_tool_call(
    tools: DrawingToolSet,
    *,
    session_id: str,
    turn_id: str,
    call_id: str,
    name: str,
    arguments: dict[str, object],
) -> dict[str, object]:
    context = SimpleToolContext(
        session_id=session_id,
        turn_id=turn_id,
        call_id=call_id,
        theme="light",
        supports_attachments=True,
        supports_input_images=True,
    )
    # Register definitions with your LLM or MCP host:
    _openai_defs = export_openai_tools(tools, context)
    _mcp_defs = export_mcp_tools(tools, context)

    result = await tools.invoke(name, arguments, context=context)
    # result.image holds RenderedImage bytes for host chat delivery;
    # result.to_dict() is the compact JSON receipt to send back to the LLM.
    return result.to_dict()
```

### Security & Default Budgets

- Always construct `DrawingToolContext` on the host side; never let the model supply `session_id`, `turn_id`, `call_id`, or `allowed_tools`.
- Pass `call_id` to guarantee idempotent replay (duplicate delivery attaches once) and `turn_id` to enforce the per-turn quota.
- Default limits: 32 KiB UTF-8 JSON args, 4096 text chars, 4,194,304 output pixels (max 2048×4096), 8 MiB PNG, 128 canvas elements, 4 single-frame PNG/JPEG input attachments (8 MiB / 8M decoded pixels total), 10s timeout, 3 calls/turn, 1 concurrent draw/session.
- Full machine-readable schemas and examples live in `docs/assets/llm-tools/tools.json`, `docs/assets/llm-tools/result.json`, and `docs/assets/llm-tools/draw_*.example.json`.
