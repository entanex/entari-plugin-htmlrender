# LLM 内置绘图工具

`entari-plugin-htmlrender` 在 `0.2.1` 中内置了一组与模型供应商无关的结构化绘图工具（**默认关闭**），让大模型通过受控 JSON 参数直接生成可直接发送到聊天的 PNG 图片，适用于 Entari AI 插件、聊天机器人、自定义 Agent 以及 MCP Server。

核心职责划分非常清晰：

- **LLM** 负责理解用户意图、组织已有数据，并选择合适的绘图工具；
- **HTMLRender** 负责严格校验参数、中英文排版与自动布局、安全预算控制及 Pillow / Skia 渲染编码；
- **宿主（Host）** 负责注入会话上下文、鉴权图片附件，以及将生成的 `RenderedImage` 交付到聊天平台或作为多模态输入回传给模型。

> [!NOTE]
>
> **离线契约与 AI Skill**
>
> - 机器可读契约：[工具定义 `tools.json`](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/llm-tools/tools.json>) · [返回值 Schema `result.json`](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/llm-tools/result.json>)
> - 面向 AI / Agent 的调用与接入指南：`skills/htmlrender-drawing-tools/SKILL.md`

---

## 快速启用与宿主接入

### 1\. 启用配置

内置绘图工具\*\*默认关闭\*\*，需在配置中显式开启 `tools.enabled: true`，并确保环境已安装 `[pillow]` 或 `[skia]` 可选依赖：

```yaml
plugins:
  htmlrender:
    graphics:
      backend: pillow          # 或 skia；也可在 graphics.backends 中同时启用
    tools:
      enabled: true
      allowed_tools: [draw_card, draw_chart, draw_diagram, draw_canvas]
      allow_input_images: true
    observability:
      sentry: false            # 可选开启，默认开启敏感信息脱敏
      redact_sensitive_data: true
```

若未安装任何可用绘图后端，或宿主上下文声明 `supports_attachments=False`，`tools.describe(context)` 会自动返回空元组，不会向模型暴露不可执行的工具。

### 2\. 在宿主中注册与调用

核心层不依赖任何特定模型 SDK，通过 Entari 依赖注入获取 `DrawingToolSet`（或从 `HtmlRenderService.tools` 获取），再按宿主协议导出定义并调用 `invoke()`：

```python
from entari_plugin_htmlrender.tools import DrawingToolSet, SimpleToolContext


async def run_drawing_tool(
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
    result = await tools.invoke(name, arguments, context=context)
    # result.image 为宿主待发送的 RenderedImage（失败时为 None）
    # result.to_dict() 为返回给大模型的结构化回执
    return result.to_dict()
```

```python
from entari_plugin_htmlrender.entari.tools import export_openai_tools
from entari_plugin_htmlrender.tools import DrawingToolSet, SimpleToolContext


def build_openai_tools(
    tools: DrawingToolSet,
    context: SimpleToolContext,
) -> list[dict[str, object]]:
    return export_openai_tools(tools, context)
```

```python
from entari_plugin_htmlrender.entari.tools import export_mcp_tools
from entari_plugin_htmlrender.tools import DrawingToolSet, SimpleToolContext


def build_mcp_tools(
    tools: DrawingToolSet,
    context: SimpleToolContext,
) -> list[dict[str, object]]:
    return export_mcp_tools(tools, context)
```

> [!TIP]
>
> **宿主上下文最佳实践**
>
> - `DrawingToolContext` 必须完全由宿主构造并注入，\*\*绝不要\*\*让模型在参数中传入 `session_id`、`call_id`、`turn_id` 或目标频道。
> - 传入宿主生成的 `call_id` 可自动开启幂等去重：同一调用重放时直接返回缓存结果，不会重复触发 `context.attach()`。
> - 每次请求通过依赖注入获取当前 `DrawingToolSet`，不要将旧实例缓存在模块级全局变量中，以确保插件热重载后旧调用自动失效。

---

## 四个内置工具

给模型的选型原则是\*\*优先使用语义明确的工具\*\*；只有当元素坐标与叠放顺序本身属于需求时，才使用自由画布 `draw_canvas`。

| 工具 | 适用场景 | 模型提供 | 插件自动完成 |
| --- | --- | --- | --- |
| `draw_card` | 活动通知、摘要、清单、KPI 卡片、代码展示 | 标题、副标题、最多 8 个区块、页脚 | 800px 自动高度、中英文与长 URL 换行、指标自动排布、图片等比缩放 |
| `draw_chart` | 趋势、对比、排名与占比分析 | 图表类型（`bar`/`line`/`donut`）、标签、序列、单位 | 960×540 坐标轴、刻度、网格线、零基准线、负值柱状、图例与占比 |
| `draw_diagram` | 流程图、架构图、依赖关系图 | 节点（≤32）、连线（≤64）、方向（`TB`/`LR`） | DAG 拓扑分层、节点测量、跨层绕线、箭头与边标签 |
| `draw_canvas` | 几何示意图、状态面板、图片标注 | 画布宽高（64–2048）、图元列表（≤128） | 按数组顺序层叠绘制、文字测量与精确边界溢出检查 |

所有工具均接受可选参数 `theme`（`auto` / `light` / `dark`，默认 `auto`）。`auto` 会按顺序回退：宿主 `context.theme` → 配置项 `html.markdown_theme`，每次调用独立解析，不修改共享配置。

适合通知、摘要与指标展示，支持 `text`、`list`、`metrics`、`code`、`image` 五种区块。内容超出最大高度（默认 4096px）时返回指向具体区块（如 `/blocks/5`）的 `layout_overflow`，不做静默截断。

[下载样例 JSON](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/llm-tools/draw_card.example.json>)

```json
{
  "title": "周末读书会",
  "subtitle": "周六 14:00 · 一楼阅览室",
  "blocks": [
    {
      "kind": "metrics",
      "items": [
        {
          "label": "已报名",
          "value": "18 人"
        },
        {
          "label": "剩余名额",
          "value": "6 人",
          "tone": "accent"
        }
      ]
    },
    {
      "kind": "list",
      "items": [
        "自带一本想交换的书",
        "准备三分钟分享"
      ]
    }
  ],
  "theme": "light"
}
```

默认输出 960×540 PNG。严格保障数据正确性：拒绝长度不匹配、重复标签/系列名、`NaN`/无穷大/缺失值；`line` 至少 2 个点；`donut` 仅接受 1 组非负数据且总和大于 0。

[下载样例 JSON](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/llm-tools/draw_chart.example.json>)

```json
{
  "title": "本周访问量",
  "kind": "line",
  "unit": "次",
  "labels": [
    "周一",
    "周二",
    "周三",
    "周四",
    "周五"
  ],
  "series": [
    {
      "name": "访问量",
      "values": [
        120,
        168,
        151,
        202,
        248
      ]
    }
  ]
}
```

支持 `process`（圆角矩形）、`decision`（菱形）与 `terminal`（胶囊形）三种节点形状及五种语义色（`normal` / `accent` / `positive` / `warning` / `negative`）。支持分支、汇合与孤立节点；自环与有向环会定位到具体 `/edges/{i}` 返回错误。

[下载样例 JSON](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/llm-tools/draw_diagram.example.json>)

```json
{
  "title": "选择渲染后端",
  "direction": "TB",
  "nodes": [
    {
      "id": "js",
      "label": "需要执行页面脚本吗？",
      "shape": "decision"
    },
    {
      "id": "browser",
      "label": "Playwright"
    },
    {
      "id": "static",
      "label": "Takumi"
    }
  ],
  "edges": [
    {
      "from": "js",
      "to": "browser",
      "label": "是"
    },
    {
      "from": "js",
      "to": "static",
      "label": "否"
    }
  ]
}
```

左上角 `(0, 0)` 为原点，向右和向下为正；数组靠后的图元覆盖先前的图元。支持 `rect`、`ellipse`、`line`、`arrow`、`text`、`image`（`contain` / `cover`）。描边半宽、箭头尖端与折行文本均参与真实边界检查，越界时精准报告 `/elements/{i}`。

[下载样例 JSON](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/llm-tools/draw_canvas.example.json>)

```json
{
  "width": 720,
  "height": 280,
  "background": "#101827",
  "elements": [
    {
      "kind": "rect",
      "x": 40,
      "y": 40,
      "width": 640,
      "height": 200,
      "radius": 20,
      "fill": "#1E293B"
    },
    {
      "kind": "ellipse",
      "x": 84,
      "y": 116,
      "width": 48,
      "height": 48,
      "fill": "#2DD4BF"
    },
    {
      "kind": "text",
      "x": 164,
      "y": 108,
      "width": 440,
      "height": 64,
      "text": "服务运行正常",
      "size": 42,
      "bold": true,
      "color": "#F8FAFC"
    }
  ]
}
```

---

## 返回协议与可修正错误

调用结果将\*\*模型回执\*\*与\*\*二进制图片\*\*解耦，避免把大段 Base64 塞进模型上下文：

```text
User -> LLM -> tools.invoke(name, arguments, context)
                   |
         policy + budget + validate
                   |
         layout -> Pillow / Skia -> RenderedImage
                                        |
                               context.attach(image, alt)
                                  /                \
                        ToolResultSuccess      PNG Attachment
                               |                     |
                              LLM                  Chat
```

只有 `context.attach()` 成功返回合法的 `asset_id` 后，`invoke()` 才会返回 `ok: true`：

```json
{
  "ok": true,
  "asset_id": "asset_draw_01",
  "mime_type": "image/png",
  "width": 960,
  "height": 540,
  "alt": "本周访问量折线图（周一至周五，共 5 项），访问量范围 120次 至 248次。"
}
```

参数错误、布局溢出或预算拦截不会向模型暴露 Python 堆栈、文件路径或密钥，而是返回可定位的 JSON Pointer 错误：

```json
{
  "ok": false,
  "code": "invalid_arguments",
  "path": "/series/1/values",
  "message": "分类有 5 项，但这个序列只有 4 项。请核对缺失的分类和数值。",
  "retryable": true
}
```

| 错误码 | 含义 | 模型推荐动作 |
| --- | --- | --- |
| `invalid_arguments` | 结构校验、类型或跨字段约束未通过 | 按 `path` 修正字段；若原始数据缺失则询问用户，禁止编造 |
| `layout_overflow` | 卡片超高、流程图超限或画布图元越界 | 精简文案、调小字号、调整坐标、切换 `direction` 或拆图 |
| `budget_exceeded` | 超过体积、字数、像素、超时或轮次上限 | 缩减规模后重试；当 `retryable` 为 `false` 时立即停止 |
| `asset_unavailable` | 附件不存在、跨会话、损坏或为 APNG 动图 | 请用户重新上传静态 PNG/JPEG，不猜测其他 `asset_id` |
| `tool_unavailable` | 未启用工具、缺少后端或宿主不支持附件 | 告知用户当前环境不可用，不再重试 |
| `render_failed` | 底层渲染或宿主接收附件失败 | 向用户展示安全摘要，由宿主排查内部日志 |

---

## 安全边界、默认预算与可观测性

### 权限边界

- **允许**：结构化卡片、图表、有向无环流程图、基础几何画布，以及当前会话经 `context.resolve_image()` 授权的单帧静态 PNG/JPEG 附件。
- **禁止**：任意本地文件路径、任意远程 URL、自定义字体文件、原始 HTML / SVG / JavaScript、模型提交 Python 代码，以及直接暴露 `drawings.names` 或热重载接口。

### 默认资源预算（`tools.*`）

所有上限均可经 `HtmlRenderConfig.tools` 调整，并与 `graphics.max_pixels` 取更严格值：

| 配置项 | 默认值 | 说明 |
| --- | ---: | --- |
| `max_argument_bytes` | `32768` (32 KiB) | 单次调用 UTF-8 JSON 参数上限 |
| `max_text_chars` | `4096` | 单次调用累计文本字符上限 |
| `max_output_pixels` | `4194304` | 输出 PNG 最大总像素（与 `graphics.max_pixels` 取较小值） |
| `max_output_bytes` | `8388608` (8 MiB) | 输出 PNG 最大文件体积 |
| `max_output_width` / `max_output_height` | `2048` / `4096` | 输出最大物理宽高 |
| `max_elements` / `max_expanded_commands` | `128` / `4096` | 画布图元数与布局展开后的底层绘制指令上限 |
| `max_input_attachments` | `4` | 单次最多引用的输入图片附件数 |
| `max_input_attachment_bytes` / `pixels` | `8 MiB` / `8000000` | 输入附件累计字节与解码前头部像素上限 |
| `timeout_seconds` | `10.0` | 排队到交付总截止时间（超时后不触发延迟 `attach`） |
| `max_calls_per_turn` | `3` | 单轮对话（按 `turn_id` 计数，含修正重试）最多调用次数 |
| `max_concurrency_per_session` | `1` | 同一 `session_id` 同时绘制的最大并发数 |

### 可观测性与默认脱敏

启用 `observability.sentry` 或 `observability.prometheus` 后，`DefaultDrawingToolSet.invoke()` 会自动通过 `OperationObserver` 上报工具级 Span 与指标（`op="tools.<name>"`）以及底层向量渲染 Span（`graphics.pillow.vector` / `graphics.skia.vector`），覆盖成功、幂等重放与全部 6 类错误码。

`observability.redact_sensitive_data` **默认开启（`true`）**：

- 未知工具名统一归并为 `tools.unknown`，防止高基数或提示词注入污染指标；
- Span 属性与结构化日志仅包含工具名、后端、耗时、像素数和 `error.code`，绝不记录原始参数、`session_id`、`call_id`、`asset_id` 或附件内容；
- 异常消息中的 Token、密钥、邮箱、URL 查询串及本地路径在导出前自动替换为 `[REDACTED]`。
