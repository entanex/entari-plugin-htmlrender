00

01 · 舞台  02 · 管线  03 · 契约  04 · 安全  05 · 装配  06 · 接入

# 为 Entari 插件把内容与画布直接渲染成图。 为 Entari 插件把内容与画布直接渲染成图。

用进程内 Takumi 原生引擎直接排版 HTML、Markdown 与 Jinja2 模板；需要动态页面、数学公式或 Python 绘图时，按需切换 Playwright 与 Pillow / Skia。

`$ uv add "entari-plugin-htmlrender[takumi]>=0.2.1"`复制 [快速开始](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/start/quickstart/index.md>) [如何选择渲染方案](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/start/choosing-backend/index.md>)

**渲染通道** Takumi · Playwright · Jinja2 · Pillow · Skia

Markdown：文档卡片与代码高亮

\</\> 源码 [rasterize\_markdown()](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/rendering/index.md>)

\# Release 0.2.1

内置 GitHub 排版样式、GFM 表格与任务列表，代码块由 Pygments 静态着色 直接输出高清图。

*async def* **card**(r: HtmlRenderer):  *return await* r.rasterize\_markdown(src)

✓ GFM 表格 ✓ Pygments 高亮 PNG / JPEG

```
from entari_plugin_htmlrender import RasterOptions
image = await renderer.rasterize_markdown(
  "# Release 0.2.1\n\nRendered via **Takumi**.",
  raster=RasterOptions(width=720),
)
# image.media_type == "image/png"
```

统一的内容准备与光栅输出接口 720 × 420 · PNG

Jinja2 模板：多栏数据面板

\</\> 源码 [templates/status.html.j2](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/templates-and-resources/index.md>)

{{ service.name }} allowed\_paths ✓

平均耗时 **11.4 ms**

字体子集 **U+4E00–9FFF**

输出倍率 **2.0x DPR**

```
from entari_plugin_htmlrender import TemplateRef
image = await renderer.rasterize_template(
  TemplateRef(ROOT, "status.html.j2"),
  {"service": info},
)
# allowed_paths & symlink guard active
```

支持自定义 Jinja2 过滤器与本地资源白名单 1440 × 840 · 2x

Takumi：进程内原生排版与测量

\</\> 源码 [provider: takumi](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/configuration/takumi/index.md>)

**Entari · 渲染服务状态** takumi-py · 0.5.0

`/help`帮助面板

`/status`节点监控

`/rank`积分排行

**排版引擎实时吞吐**DPR 2.0 · PNG

P95 出图耗时 **11.8 ms**

字体子集命中 **99.4%**

1 主内容网格 · 348×124

```
async with service.capabilities.takumi.lease_api() as api:
  doc = await api.compile_html(html)
  box = await api.measure_compiled(doc)
  # box == (248, 118) without browser IPC
```

点击画布测量节点盒模型 · 零浏览器进程 measure (248, 118)

Playwright：动态页面与数学公式

\</\> 源码 [provider: playwright](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/configuration/playwright/index.md>)

ws://playwright:3000 filehost: active

∫<sub>−∞</sub><sup>+∞</sup> e<sup>−x²</sup> dx = √π

完整 Chromium 布局引擎，支持 Arithmatex + KaTeX 公式渲染、JavaScript 执行与精确 CSS 选择器截图。

```
async with service.capabilities.playwright.lease_page() as page:
  await page.goto(url, wait_until="networkidle")
  png = await page.locator(".card").screenshot()
  # remote ws://playwright:3000 + filehost
```

支持远程浏览器隔离部署与按跳鉴权 CDP / WebSocket

Python 绘图：Pillow / Skia 双后端

\</\> 源码 [drawings/rank\_card.py](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/python-drawing/index.md>)

```
image = await drawings.render(
  "rank_card",
  {"score": 84},
  width=800,
  height=360,
)
# hot-reloadable module generation #04
```

独立于 HTML 引擎运行，支持绘图模块热重载 Skia · Pillow

Markdown Jinja2 模板 Takumi 原生 Playwright Python 绘图

**Takumi ›** lease\_api().measure\_html() -\> (248, 118) · 主内容网格 · 348×124

TWO-STAGE PIPELINE

## 一次解析准备，多视口与多引擎按需出图。

全库唯一 HTML 解析入口 `parse_html()` 在准备阶段完成模板渲染、语法高亮、资源白名单校验与能力标记，生成不可变的 `PreparedHtml`，无需重复解析即可跨视口复用或做前置能力拦截。

Markdown + 代码块 Jinja2 + 本地字体 Markdown + LaTeX 公式

Takumi · 420px 卡片 Takumi · 960px 看板 Playwright · 远程浏览器

**1 · HtmlPreparer** prepare\_markdown()

release\_021.md · 输入源码 Markdown + Pygments

````
# v0.2.1 发布速览
设置 `html.markdown_theme` 为 dark，正文与代码同步切换到深色。

```python
await renderer.rasterize_prepared(ir)
```
````

html\_slices `base_tag @0..38 · body @42..1248`

local\_assets `0 external · Pygments inline CSS`

requirements

LOCAL\_RESOURCE JAVASCRIPT NETWORK

PreparedHtml(source="markdown", frozen=True, parse\_calls=1)

**2 · PreparedHtmlExecutor** Takumi · 420px @ 2x

rendered\_card.png · 840 × 560 2.0x PNG

\# v0.2.1 发布速览

设置 `html.markdown_theme` 为 dark，正文与代码同步切换到深色。

✓ GFM Table✓ Pygments

*await* renderer.rasterize\_prepared(ir) *\# 0 re-parse · 11.2 ms*

Takumi Rust**11.2 ms**

EN

**Entari Production**Noto Sans SC · U+4E00–9FFF

ONLINE

模板缓存命中**98.6%**

活跃插件**24**

并发预算**2 / 2**

资源白名单**3 dirs**

内存驻留**42 MiB**

高斯积分与频谱密度

∫<sub>−∞</sub><sup>+∞</sup> e<sup>−a x²</sup> dx = √(π / a)

离线注入 KaTeX 字体与样式，由远程 Chromium 精确排版截图。

RenderedImage(840×560, "image/png") · 0 次二次 HTML 解析

UnsupportedDocumentFeatureError

检测到 `PreparedHtml.requirements` 包含 `JAVASCRIPT`（KaTeX 公式脚本），Takumi 在进入排版前直接前置拦截，避免静默渲染残缺图片。

一键切换至 Playwright 渲染 →

01 `parse_html()` 单入口切片

02 符号链接与内网前置校验

03 `DocumentRequirement` 预检

04 `PreparedHtml` 多视口复用

CALLER-FIRST CONTRACTS

## 六大依赖注入契约，把通用接口与引擎特长彻底解耦。

业务插件按需声明最小协议接口，底层切换 Takumi 或 Playwright 无需改动调用代码；需要引擎独有能力时再通过 `async with` 租约安全借用。

HtmlRenderer Takumi 专属能力 Playwright 租约 Pillow / Skia 绘图 模板与资源发布 Provider 扩展与嵌入

4 类输入统一渲染输出展示 切换入口查看真实光栅产物

rasterize\_markdown rasterize\_template rasterize\_html rasterize\_text

**渲染耗时 · 示例数据** GFM + Pygments

*await* renderer.**rasterize\_markdown**(src)

| Provider | P50 耗时 | 运行形态 |
| --- | --- | --- |
| Takumi | 11.4 ms | 进程内 Rust |
| Playwright | 68.0 ms | Chromium CDP |

**TIP** 内置 GitHub 排版、GFM 表格与 Pygments 静态高亮。

TR

**{{ member.name }} · Tacrolimus** Guild \#0042 · Jinja2 Context

群聊活跃 · 中文混排

消息交互 **1,284**

连续签到 **19 天**

群内排行 **\#3**

Lv.42 · 经验进度 78%

ONLINE · Takumi **Render Worker \#01** 720 × 440 · PNG · 2.0x DPR

P50 渲染延迟 **9.8 ms**

Flex / Grid Inline CSS 2x DPR

runtime.log · rasterize\_text() Monospace

*01*\[INFO\] runtime.startup: provider=takumi

*02*\[INFO\] font.subset: NotoSansSC-CJK loaded

*03*\[WARN\] cache.compiled: miss -\> 4.2 ms

*04*\[ OK \] render.done: 1440x680 image/png

`RenderedImage · 1440 × 680 px · image/png`

Entari DI · HtmlRenderer 最小契约  `rasterize_html` `rasterize_markdown` `rasterize_text` `rasterize_template` `rasterize_prepared`

```
from entari_plugin_htmlrender import (
    HtmlRenderer,
    RasterOptions,
)

async def render_notes(
    renderer: HtmlRenderer,
) -> bytes:
    md = "# v0.2\n| Engine | P50 |\n| Takumi | 11ms |"
    opts = RasterOptions(
        width=720,
        device_pixel_ratio=2.0,
    )
    img = await renderer.rasterize_markdown(
        md,
        raster=opts,
    )
    return bytes(img)
```

返回不可变 `RenderedImage`，携带实际像素宽高与 MIME 类型。 [阅读渲染指南 →](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/rendering/index.md>)

Takumi 原生管线特性 Rust 进程内渲染 · 零浏览器开销

**Unicode-Range 字体子集** 统一家族自动分片匹配

`NotoSansSC-Latin.woff2` U+0000–00FF

`NotoSansSC-CJK.woff2` U+4E00–9FFF

同一 `"Noto Sans SC"` 家族名下按码位区间按需加载，减少字体驻留内存。

**矢量 SVG 与动图帧编码** 多格式帧率与抖动控制

render\_svg\_html() WebP / APNG 90 FPS GIF 50 FPS

支持直接导出矢量 SVG 节点树，动图编码内置 `ordered-bayer` 与 `floyd-steinberg` 抖动模式。

**三级缓存协同与 Panic 隔离** 高并发复用 · 故障自动隔离

**takumi\_compiled** Singleflight LRU

→

**Native Resource Cache** 64 MiB 默认上限

→

**Evictable Font Cache** Panic poisoning guard

Takumi Capability · 租约借用原生编译与测量 API  `compile_html` `measure_compiled` `render_svg_compiled` `render_animation`

```
takumi = service.capabilities.takumi
async with takumi.lease_api() as api:
    compiled = await api.compile_html(
        "<div class='badge'>Takumi</div>",
        width=720,
    )
    box = await api.measure_compiled(compiled)
    svg = await api.render_svg_compiled(
        compiled
    )
    anim = await api.render_animation(
        frames,
        format="webp",
        dithering="ordered-bayer",
    )
```

预编译结果可在批量测算、SVG 导出与高帧率动图间复用，避免重复解析。 [配置 Takumi 引擎 →](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/configuration/takumi/index.md>)

CSS 选择器截图检视器 .profile-card · 640 × 280

https://internal.local/dashboard

WS Version Gate: SAFE KaTeX Offline Assets

`.profile-card` · 640 × 280  AT   **Tacrolimus · Lv.42**  Maintainer Takumi  `#metrics-chart` · 640 × 220  μ = 14.2 ms · σ = 1.8 ms  `full_page` · 1280 × 1640   Full Scroll Document · 3 Sections · 2x Retina

Playwright Capability · 独占 Page 租约与选择器定位  `lease_page` `locator.screenshot`

```
pw = service.capabilities.playwright
async with pw.lease_page(
    viewport={"width": 1280, "height": 720}
) as page:
    await page.set_content(prepared.html)
    sel = ".profile-card"
    if sel == "full_page":
        raw = await page.screenshot(
            full_page=True
        )
    else:
        loc = page.locator(sel)
        raw = await loc.screenshot()
```

租约退出时自动回收上下文与页面句柄，远程 CDP 连接启用版本门禁校验。 [浏览能力租约指南 →](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/browser-and-capabilities/index.md>)

Pillow / Skia 双后端视觉输出 SHA-256 指纹热重载

**PillowCanvas** RGBA 位图合成 · 零系统库依赖

**Rank \#01 · Guild MVP** RGBA Composite · 4 Layers `PIL 800×360 · RGBA`

**SkiaCanvas** 矢量抗锯齿路径 · 线性渐变着色

**SHA-256 按需源码指纹热重载（`reload: true`）** 每次 `render()` 比对模块源码摘要并原子切换代数；语法或导入失败时保留上一有效版本，零中断服务。

**零外部依赖 `RasterScene`** 无需编写画布脚本即可用声明式矩形、圆角卡片与分割线组装轻量图像。

DrawingRenderer · 绘图模块定义与热重载调用  `SkiaCanvas` `PillowCanvas` `RasterScene`

```
from collections.abc import Mapping
from entari_plugin_htmlrender.adapters import (
    pillow,
)

def draw(
    canvas: pillow.PillowCanvas,
    data: Mapping[str, object],
) -> None:
    canvas.draw.rounded_rectangle(
        (16, 16, 624, 224),
        radius=16,
        fill=(17, 24, 39, 255),
    )
    canvas.draw.text(
        (40, 48),
        f"Rank #{data['rank']}",
        fill=(249, 250, 251, 255),
    )

img = await drawings.render(
    "rank_card", {"rank": 1}, width=640, height=240
)
```

语法错误或导入失败时自动保留上一有效代数，保证线上请求不中断。 [阅读 Python 绘图指南 →](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/python-drawing/index.md>)

模板准备与 Filehost 作用域发布 `provider: null` 下依然可用

01

**TemplateRef(root, name)**

在白名单模板根目录内渲染 Jinja2，隔离路径穿越与越权读取。

02

**ResourceAccess.resolve\_template\_vars()**

将上下文中的本地文件与受控外链解析为统一资源句柄。

03

**ResourceAccess.publish() · Scoped Filehost**

签发 `/_htmlrender/assets/...` 临时地址；强制校验 `X-HTMLRender-Filehost-Request` 精确无片段 URL 匹配、禁止跨重定向透传、租约钉扎 LRU 淘汰。

TemplateRenderer & ResourceAccess · 独立资源发布  `TemplateRef` `resolve_template_vars` `publish`

```
from pathlib import Path
from entari_plugin_htmlrender import (
    TemplateRef,
)
from entari_plugin_htmlrender.resources import (
    InlineResource,
)

vars_map = {"avatar": "assets/bot.png"}
res = await resources.resolve_template_vars(
    vars_map
)
html = await templates.render(
    TemplateRef(Path("tpl"), "profile.html.j2"),
    res.value,
)
asset = InlineResource(
    data=banner_bytes, media_type="image/png"
)
async with resources.publish(
    asset, suffix=".png"
) as pub:
    await notify_worker(pub.url)
```

即使配置 `provider: null`，`TemplateRenderer` 与 `ResourceAccess` 仍完整运行。 [阅读模板与资源指南 →](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/templates-and-resources/index.md>)

分层解耦与独立嵌入式运行 entari\_plugin\_htmlrender.providers.v2

Host Integrations `Entari Plugin (Launart + DI) · Standalone AnyIO / Asyncio Host`

Core Domain (Zero Framework Coupling)

preparation rendering resources graphics runtime

Provider Discovery · providers.v2 `takumi · playwright · custom third-party providers`

Standalone Runtime · 脱离 Entari 直接嵌入任意异步服务  `HtmlRenderConfig` `build_runtime_plan`

```
from entari_plugin_htmlrender.composition import (
    build_runtime_plan,
)
from entari_plugin_htmlrender.config import (
    HtmlRenderConfig,
)

plan = build_runtime_plan(
    HtmlRenderConfig(provider="takumi")
)
runtime = plan.build_runtime()
await runtime.startup()
try:
    r = runtime.renderer
    img = await r.rasterize_markdown(
        "# Standalone Render"
    )
    save_png("out.png", bytes(img))
finally:
    await runtime.aclose()
```

第三方渲染后端通过 `entari_plugin_htmlrender.providers.v2` 入口点注册即可接入。  [自定义 Provider →](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/reference/custom-provider/index.md>) [核心架构参考 →](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/reference/architecture/index.md>)

ZERO-TRUST & LIFECYCLE

## 默认最小权限的资源沙箱，与事务级生命周期治理。

从本地符号链接逃逸拦截、DNS 预解析套接字绑定，到 Launart 两阶段热重载与低基数指标导出，所有生产边界均在核心层强制执行。

01

### 真实路径白名单与敏感目录兜底

`allowed_paths` 默认全拒，每次读取均调用 `resolve()` 穿透符号链接，并内置 `.ssh`、`.aws`、`.env*`、`/etc`、`/proc` 跨平台黑名单兜底。

02

### 逐跳 DNS 绑定与私网 / CGNAT 拦截

默认拦截回环、RFC 1918 私网、`100.64.0.0/10` (CGNAT) 与 IPv6 ULA；预解析全部 IP 并绑定底层连接防 DNS 重绑定，最多 5 跳重定向逐跳复核。

03

### Launart 三阶段排空与两阶段重载

关闭时切入 `CLOSING` 拒收新请求并护盾排空在途租约；热重载先在暂存阶段校验配置与绘图模块，失败时线上旧实例零中断继续服务。

04

### 低基数可观测性与有界错误链

原生支持 Prometheus（含 Exemplar）与 Sentry 2.x 追踪，指标严格限定 `{op, backend, status}` 低基数标签；错误树清洗 ANSI 并裁剪至最多 3 层原因链。

**交互式资源策略演练台** 点击不同资源请求，观察核心层 4 道安全门禁的实时裁决结果

`templates/help_card.html.j2` 白名单本地模板  `assets/link_to_ssh/id_rsa` 符号链接逃逸  `http://100.64.0.12/internal` CGNAT SSRF  `https://cdn.example.com/img → 302 http://127.0.0.1:8080/` 重定向回环 + 鉴权剥离  `https://cdn.example.com/avatars/bot.png` 白名单公网资源

GATE 01 **1\. 真实路径 / 协议校验**

GATE 02 **2\. 域名白名单与黑名单**

GATE 03 **3\. DNS 解析与套接字绑定**

GATE 04 **4\. 重定向逐跳复检**

**PASS · 允许加载** `Resolved within allowed_paths/templates · symlink check clean` [安全配置详情 →](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/configuration/resources-and-security/index.md>)

MODULAR EXTRAS COMPOSER

## 零冗余基础包，按你的业务场景自由拼装。

基础包不捆绑任何重型渲染引擎。勾选你需要的 HTML 后端、Python 绘图引擎与生产扩展，即时生成安装命令与经过校验的 `entari.yml` 配置模板。

推荐 · 轻量静态卡片 远程浏览器集群 纯 Python 绘图 全量集成 \[all\]

HTML 渲染后端 · `provider`

**Takumi** `[takumi]` Rust 进程内原生排版，零浏览器开销  **Playwright** `[playwright]` 完整 Chromium / CDP、动态脚本与 KaTeX 公式  **不启用** `(provider: null)` 仅使用模板渲染或独立 Python 绘图

Markdown 主题 · `html.markdown_theme`

**浅色** `light`  **夜间** `dark`

Python 绘图通道 · `graphics`

**Pillow** `[pillow]` 零系统图形库依赖，适合常规拼图与合成  **Skia** `[skia]` 高质量 2D 矢量抗锯齿、渐变与复杂路径

生产环境扩展 · `extras`

**Filehost** `[filehost]` 独立 aiohttp 临时资源服务（远程浏览器大文件托管）  **Prometheus** `[prometheus]` 低基数计数器、耗时直方图与缓存指标  **Sentry** `[sentry]` Sentry 2.x 调用链 Span 与性能指标

`$ uv add "entari-plugin-htmlrender[takumi,pillow]>=0.2.1"` 复制命令

entari.yml 复制 YAML

```
plugins:
  htmlrender:
    provider: takumi
    startup: probe
    html:
      markdown_theme: light
    provider_config:
      font_families: ["Noto Sans SC"]
    graphics:
      backends: [pillow]
    resources:
      local_access:
        allowed_paths: [templates, assets, fonts]
```

进程内 Rust 排版 零浏览器开销 Pillow 拼图合成 startup: probe

[查看完整配置手册 →](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/configuration/overview/index.md>)

READY FOR ENTARI 0.19+ · PYTHON 3.11–3.14

## 五分钟接入你的第一个图片渲染指令。

从零浏览器开销的 Takumi 静态卡片开始，按业务演进无缝扩展模板、Python 绘图与远程浏览器集群。

[阅读快速开始 →](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/start/quickstart/index.md>) [查看示例与原图](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/examples/index.md>) [公开 API 速查](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/reference/api/index.md>)

**entari-plugin-htmlrender**

面向 Entari 生态的可插拔图片渲染基础设施：统一内容准备、原生与浏览器双引擎、独立 Python 绘图与默认零信任资源沙箱。

v0.2.1 · Python 3.11–3.14 · MIT License

### 快速入门

- [快速开始](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/start/quickstart/index.md>)
- [方案选型](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/start/choosing-backend/index.md>)
- [升级到 0.2](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/start/migration-v0.2/index.md>)
- [更新日志](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/changelog/index.md>)

### 使用指南

- [示例与渲染结果](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/examples/index.md>)
- [HTML 与 Markdown](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/rendering/index.md>)
- [Jinja2 与资源](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/templates-and-resources/index.md>)
- [Python 绘图](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/python-drawing/index.md>)
- [专属能力租约](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/browser-and-capabilities/index.md>)
- [生产最佳实践](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/best-practices/index.md>)

### 配置与部署

- [配置总览](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/configuration/overview/index.md>)
- [Takumi 与字体](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/configuration/takumi/index.md>)
- [Playwright 与远程](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/configuration/playwright/index.md>)
- [绘图后端配置](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/configuration/graphics/index.md>)
- [安全与 Filehost](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/configuration/resources-and-security/index.md>)
- [故障排查](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/configuration/troubleshooting/index.md>)

### API 与治理

- [公开 API 速查](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/reference/api/index.md>)
- [错误类型体系](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/reference/errors/index.md>)
- [架构与独立嵌入](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/reference/architecture/index.md>)
- [自定义 Provider](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/reference/custom-provider/index.md>)
- [术语表](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/reference/glossary/index.md>)
- [参与贡献](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/project/contributing/index.md>)
- [测试与 CI](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/project/testing-and-ci/index.md>)
- [发布与治理](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/project/release-and-governance/index.md>)

VIEWPORT · 1440 × 900 · DPR 2.0 HTMLRENDER · ARCLET ENTARI

© 2026 Tacrolimus · Released under the MIT License

[GitHub](<https://github.com/entanex/entari-plugin-htmlrender>) [PyPI](<https://pypi.org/project/entari-plugin-htmlrender/>) [Arclet Entari](<https://github.com/ArcletProject/Entari>)
