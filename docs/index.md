---
title: entari-plugin-htmlrender
description: 面向 Entari 的图片渲染插件：支持 Takumi 原生渲染、Playwright 浏览器渲染与 Pillow/Skia 绘图
icon: lucide/image
hide:
  - navigation
  - toc
  - footer
---

<div class="htmlrender-home">
<aside class="hr-vernier-rail" aria-label="章节刻度导航">
  <div class="hr-vernier-scale" aria-hidden="true"></div>
  <div class="hr-vernier-fill" data-hr-vernier-fill aria-hidden="true"></div>
  <div class="hr-vernier-needle" data-hr-vernier-needle aria-hidden="true"><span class="hr-vernier-readout" data-hr-vernier-readout>00</span></div>
  <div class="hr-vernier-marks">
    <button type="button" class="hr-vernier-mark is-active" data-hr-jump="#stage" aria-current="true">
      <span class="hr-vernier-dot" aria-hidden="true"></span>
      <span class="hr-vernier-tag">01 · 舞台</span>
    </button>
    <button type="button" class="hr-vernier-mark" data-hr-jump="#pipeline">
      <span class="hr-vernier-dot" aria-hidden="true"></span>
      <span class="hr-vernier-tag">02 · 管线</span>
    </button>
    <button type="button" class="hr-vernier-mark" data-hr-jump="#contracts">
      <span class="hr-vernier-dot" aria-hidden="true"></span>
      <span class="hr-vernier-tag">03 · 契约</span>
    </button>
    <button type="button" class="hr-vernier-mark" data-hr-jump="#guard">
      <span class="hr-vernier-dot" aria-hidden="true"></span>
      <span class="hr-vernier-tag">04 · 安全</span>
    </button>
    <button type="button" class="hr-vernier-mark" data-hr-jump="#config">
      <span class="hr-vernier-dot" aria-hidden="true"></span>
      <span class="hr-vernier-tag">05 · 装配</span>
    </button>
    <button type="button" class="hr-vernier-mark" data-hr-jump="#cta">
      <span class="hr-vernier-dot" aria-hidden="true"></span>
      <span class="hr-vernier-tag">06 · 接入</span>
    </button>
  </div>
</aside>

<section class="hr-hero-shell" id="stage" aria-labelledby="htmlrender-hero-title">
  <canvas class="hr-magnetic-canvas" data-hr-magnetic-canvas aria-hidden="true"></canvas>
  <div class="hr-ruler-ticks" aria-hidden="true"></div>

  <div class="hr-container hr-hero-center">
    <h1 class="hr-hero-h1" id="htmlrender-hero-title">
      <span class="hr-sr-only">为 Entari 插件把内容与画布直接渲染成图。</span>
      <span aria-hidden="true">为 Entari 插件<button class="hr-emblem-btn" type="button" aria-label="渲染快门徽标，当前动效：光栅扫描" title="点击切换光栅扫描、取景快门与脉冲对焦动效"><svg class="hr-emblem-svg" data-motion="raster" viewBox="0 0 48 48" width="36" height="36" fill="none" aria-hidden="true"><path class="hr-em-frame" d="M10 17V12a2 2 0 0 1 2-2h5M31 10h5a2 2 0 0 1 2 2v5M38 31v5a2 2 0 0 1-2 2h-5M17 38h-5a2 2 0 0 1-2-2v-5" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" opacity="0.48" /><circle class="hr-em-ring" cx="24" cy="24" r="9.5" stroke="currentColor" stroke-width="3.2" /><line class="hr-em-beam" x1="12" y1="24" x2="36" y2="24" stroke="var(--hr-emblem-accent)" stroke-width="2.6" stroke-linecap="round" /><circle class="hr-em-core" cx="24" cy="24" r="3.4" fill="var(--hr-emblem-accent)" /></svg></button>把内容与画布直接渲染成图。</span>
    </h1>

    <p class="hr-hero-sub">用进程内 Takumi 原生引擎直接排版 HTML、Markdown 与 Jinja2 模板；需要动态页面、数学公式或 Python 绘图时，按需切换 Playwright 与 Pillow / Skia。</p>

    <div class="hr-hero-bar">
      <span class="hr-cmd"><code><span class="hr-cmd-prompt" aria-hidden="true">$ </span><span data-hr-cmd-text>uv add "entari-plugin-htmlrender[takumi]>=0.2.1"</span></code><button class="hr-cmd-copy" type="button" data-copied="false" aria-label="复制安装命令"><svg class="hr-icon hr-icon--copy" viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect width="14" height="14" x="8" y="8" rx="2" ry="2" /><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" /></svg><svg class="hr-icon hr-icon--check" viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5" /></svg><span class="hr-cmd-copy__label">复制</span></button></span>

      <a class="hr-btn-primary" href="start/quickstart/">快速开始</a>

      <a class="hr-link-secondary" href="start/choosing-backend/"><span>如何选择渲染方案</span><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 7h10v10" /><path d="M7 17 17 7" /></svg></a>

      <p class="hr-hero-works"><b>渲染通道</b> Takumi · Playwright · Jinja2 · Pillow · Skia</p>
    </div>

    <div class="hr-fan-stage">
      <div class="hr-fan-cards" data-hr-fan-cards style="--drag: 0">
        <article class="hr-fan-card" data-card="markdown" data-slot="-2" data-peek="false" data-toast-agent="Takumi" data-toast-msg="rasterize_markdown(width=720) -> image/png · 12.8 ms" aria-hidden="true">
          <span class="hr-fc-glare" aria-hidden="true"></span>
          <div class="hr-fc-head">
            <span class="hr-fc-title">Markdown：文档卡片与代码高亮</span>
            <div class="hr-fc-actions">
              <button type="button" class="hr-fc-peek-btn" data-hr-peek-btn aria-pressed="false">&lt;/&gt; 源码</button>
              <a class="hr-fc-tag" href="guides/rendering/" tabindex="-1">rasterize_markdown()</a>
            </div>
          </div>
          <div class="hr-fc-canvas hr-fc-md">
            <div class="hr-md-title"># Release 0.2.1</div>
            <p class="hr-md-p">内置 GitHub 排版样式、GFM 表格与任务列表，代码块由 <span class="hr-md-mark">Pygments 静态着色</span> 直接输出高清图。</p>
            <div class="hr-md-code">
              <span><i>async def</i> <b>card</b>(r: HtmlRenderer):</span>
              <span>  <i>return await</i> r.rasterize_markdown(src)</span>
            </div>
            <div class="hr-md-checks">
              <span class="hr-md-chip is-done">✓ GFM 表格</span>
              <span class="hr-md-chip is-done">✓ Pygments 高亮</span>
              <span class="hr-md-chip">PNG / JPEG</span>
            </div>
            <pre class="hr-fc-source" aria-hidden="true"><code>from entari_plugin_htmlrender import RasterOptions
image = await renderer.rasterize_markdown(
  "# Release 0.2.1\n\nRendered via **Takumi**.",
  raster=RasterOptions(width=720),
)
# image.media_type == "image/png"</code></pre>
          </div>
          <div class="hr-fc-foot">
            <span>统一的内容准备与光栅输出接口</span>
            <span class="hr-fc-mono">720 × 420 · PNG</span>
          </div>
        </article>

        <article class="hr-fan-card" data-card="template" data-slot="-1" data-peek="false" data-toast-agent="Takumi" data-toast-msg="rasterize_template(&quot;status.html.j2&quot;) · allowed_paths verified" aria-hidden="true">
          <span class="hr-fc-glare" aria-hidden="true"></span>
          <div class="hr-fc-head">
            <span class="hr-fc-title">Jinja2 模板：多栏数据面板</span>
            <div class="hr-fc-actions">
              <button type="button" class="hr-fc-peek-btn" data-hr-peek-btn aria-pressed="false">&lt;/&gt; 源码</button>
              <a class="hr-fc-tag" href="guides/templates-and-resources/" tabindex="-1">templates/status.html.j2</a>
            </div>
          </div>
          <div class="hr-fc-canvas hr-fc-tpl">
            <div class="hr-tpl-top">
              <span class="hr-tpl-name">{{ service.name }}</span>
              <span class="hr-tpl-pill">allowed_paths ✓</span>
            </div>
            <div class="hr-tpl-metrics">
              <div class="hr-tpl-stat">
                <small>平均耗时</small>
                <strong>11.4 ms</strong>
              </div>
              <div class="hr-tpl-stat">
                <small>字体子集</small>
                <strong>U+4E00–9FFF</strong>
              </div>
              <div class="hr-tpl-stat">
                <small>输出倍率</small>
                <strong>2.0x DPR</strong>
              </div>
            </div>
            <div class="hr-tpl-bars">
              <span style="width: 86%"></span>
              <span class="is-muted" style="width: 64%"></span>
            </div>
            <pre class="hr-fc-source" aria-hidden="true"><code>from entari_plugin_htmlrender import TemplateRef
image = await renderer.rasterize_template(
  TemplateRef(ROOT, "status.html.j2"),
  {"service": info},
)
# allowed_paths &amp; symlink guard active</code></pre>
          </div>
          <div class="hr-fc-foot">
            <span>支持自定义 Jinja2 过滤器与本地资源白名单</span>
            <span class="hr-fc-mono">1440 × 840 · 2x</span>
          </div>
        </article>

        <article class="hr-fan-card" data-card="takumi" data-slot="0" data-peek="false" data-toast-agent="Takumi" data-toast-msg="lease_api().measure_html() -> (248, 118) · 主内容网格 · 348×124">
          <span class="hr-fc-glare" aria-hidden="true"></span>
          <div class="hr-fc-head">
            <span class="hr-fc-title">Takumi：进程内原生排版与测量</span>
            <div class="hr-fc-actions">
              <button type="button" class="hr-fc-peek-btn" data-hr-peek-btn aria-pressed="false">&lt;/&gt; 源码</button>
              <a class="hr-fc-tag" href="configuration/takumi/">provider: takumi</a>
            </div>
          </div>
          <div class="hr-fc-canvas hr-fc-takumi" data-hr-measure-canvas>
            <div class="hr-tk-layout">
              <div class="hr-tk-header">
                <span class="hr-tk-dot"></span>
                <strong class="hr-tk-app-title">Entari · 渲染服务状态</strong>
                <span class="hr-tk-badge">takumi-py · 0.5.0</span>
              </div>
              <div class="hr-tk-body">
                <div class="hr-tk-side">
                  <div class="hr-tk-cmd-item"><code class="hr-tk-cmd-key">/help</code><span>帮助面板</span></div>
                  <div class="hr-tk-cmd-item"><code class="hr-tk-cmd-key">/status</code><span>节点监控</span></div>
                  <div class="hr-tk-cmd-item"><code class="hr-tk-cmd-key">/rank</code><span>积分排行</span></div>
                </div>
                <div class="hr-tk-main">
                  <div class="hr-tk-main-head"><strong>排版引擎实时吞吐</strong><span>DPR 2.0 · PNG</span></div>
                  <div class="hr-tk-cells">
                    <div class="hr-tk-metric">
                      <small>P95 出图耗时</small>
                      <strong>11.8 ms</strong>
                      <span class="hr-tk-spark"><i style="width:78%"></i></span>
                    </div>
                    <div class="hr-tk-metric">
                      <small>字体子集命中</small>
                      <strong>99.4%</strong>
                      <span class="hr-tk-spark is-emerald"><i style="width:94%"></i></span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <div class="hr-measure-pin" data-hr-measure-pin data-flip="false" style="left: 46%; top: 82%">
              <span class="hr-measure-pin__dot">1</span>
              <span class="hr-measure-pin__note" data-hr-measure-note>主内容网格 · 348×124</span>
            </div>
            <pre class="hr-fc-source" aria-hidden="true"><code>async with service.capabilities.takumi.lease_api() as api:
  doc = await api.compile_html(html)
  box = await api.measure_compiled(doc)
  # box == (248, 118) without browser IPC</code></pre>
          </div>
          <div class="hr-fc-foot">
            <span>点击画布测量节点盒模型 · 零浏览器进程</span>
            <span class="hr-fc-mono" data-hr-measure-readout>measure (248, 118)</span>
          </div>
        </article>

        <article class="hr-fan-card" data-card="playwright" data-slot="1" data-peek="false" data-toast-agent="Playwright" data-toast-msg="rasterize_markdown() via remote WS · KaTeX ready" aria-hidden="true">
          <span class="hr-fc-glare" aria-hidden="true"></span>
          <div class="hr-fc-head">
            <span class="hr-fc-title">Playwright：动态页面与数学公式</span>
            <div class="hr-fc-actions">
              <button type="button" class="hr-fc-peek-btn" data-hr-peek-btn aria-pressed="false">&lt;/&gt; 源码</button>
              <a class="hr-fc-tag" href="configuration/playwright/" tabindex="-1">provider: playwright</a>
            </div>
          </div>
          <div class="hr-fc-canvas hr-fc-pw">
            <div class="hr-pw-meta">
              <span>ws://playwright:3000</span>
              <span>filehost: active</span>
            </div>
            <div class="hr-pw-formula">
              ∫<sub>−∞</sub><sup>+∞</sup> e<sup>−x²</sup> dx = √π
            </div>
            <div class="hr-pw-sub">完整 Chromium 布局引擎，支持 Arithmatex + KaTeX 公式渲染、JavaScript 执行与精确 CSS 选择器截图。</div>
            <pre class="hr-fc-source" aria-hidden="true"><code>async with service.capabilities.playwright.lease_page() as page:
  await page.goto(url, wait_until="networkidle")
  png = await page.locator(".card").screenshot()
  # remote ws://playwright:3000 + filehost</code></pre>
          </div>
          <div class="hr-fc-foot">
            <span>支持远程浏览器隔离部署与按跳鉴权</span>
            <span class="hr-fc-mono">CDP / WebSocket</span>
          </div>
        </article>

        <article class="hr-fan-card" data-card="drawing" data-slot="2" data-peek="false" data-toast-agent="DrawingRenderer" data-toast-msg="render(&quot;rank_card&quot;, width=800, height=360) · Skia 6.4 ms" aria-hidden="true">
          <span class="hr-fc-glare" aria-hidden="true"></span>
          <div class="hr-fc-head">
            <span class="hr-fc-title">Python 绘图：Pillow / Skia 双后端</span>
            <div class="hr-fc-actions">
              <button type="button" class="hr-fc-peek-btn" data-hr-peek-btn aria-pressed="false">&lt;/&gt; 源码</button>
              <a class="hr-fc-tag" href="guides/python-drawing/" tabindex="-1">drawings/rank_card.py</a>
            </div>
          </div>
          <div class="hr-fc-canvas hr-fc-draw">
            <svg class="hr-draw-svg" viewBox="0 0 520 176" fill="none" aria-hidden="true">
              <rect class="hr-draw-card" x="14" y="18" width="146" height="140" rx="12" />
              <circle class="hr-draw-ring-bg" cx="87" cy="80" r="36" stroke-width="8" />
              <circle class="hr-draw-ring-fg" cx="87" cy="80" r="36" stroke-width="8" stroke-dasharray="172 240" stroke-linecap="round" />
              <text class="hr-draw-val" x="87" y="85" text-anchor="middle">84%</text>
              <text class="hr-draw-cap" x="87" y="140" text-anchor="middle">Skia Vector</text>
              <rect class="hr-draw-card" x="178" y="18" width="328" height="140" rx="12" />
              <path class="hr-draw-wave" d="M202 122 C242 118, 258 66, 298 72 S364 112, 408 58 S458 46, 482 40" stroke-width="3" stroke-linecap="round" />
              <circle class="hr-draw-node" cx="298" cy="72" r="4.5" />
              <circle class="hr-draw-node" cx="408" cy="58" r="4.5" />
              <text class="hr-draw-cap" x="204" y="46">gen #04 · reload: true</text>
            </svg>
            <pre class="hr-fc-source" aria-hidden="true"><code>image = await drawings.render(
  "rank_card",
  {"score": 84},
  width=800,
  height=360,
)
# hot-reloadable module generation #04</code></pre>
          </div>
          <div class="hr-fc-foot">
            <span>独立于 HTML 引擎运行，支持绘图模块热重载</span>
            <span class="hr-fc-mono">Skia · Pillow</span>
          </div>
        </article>
      </div>

      <div class="hr-fan-controls">
        <div class="hr-seg" role="group" aria-label="切换渲染场景卡片">
          <span class="hr-seg-indicator" aria-hidden="true"></span>
          <button class="hr-seg-btn" type="button" aria-pressed="false">Markdown</button>
          <button class="hr-seg-btn" type="button" aria-pressed="false">Jinja2 模板</button>
          <button class="hr-seg-btn" type="button" aria-pressed="true" data-active="true">Takumi 原生</button>
          <button class="hr-seg-btn" type="button" aria-pressed="false">Playwright</button>
          <button class="hr-seg-btn" type="button" aria-pressed="false">Python 绘图</button>
        </div>

        <div class="hr-term-toast" role="status" aria-live="polite">
          <strong data-hr-toast-agent>Takumi ›</strong>
          <span data-hr-toast-msg>lease_api().measure_html() -> (248, 118) · 主内容网格 · 348×124</span>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="hr-rift-band" id="pipeline" aria-labelledby="hr-pipeline-title">
  <div class="hr-container">
    <div class="hr-rift-head">
      <div class="hr-rift-head-copy">
        <span class="hr-section-kicker">TWO-STAGE PIPELINE</span>
        <h2 id="hr-pipeline-title">一次解析准备，多视口与多引擎按需出图。</h2>
      </div>
      <p>全库唯一 HTML 解析入口 <code>parse_html()</code> 在准备阶段完成模板渲染、语法高亮、资源白名单校验与能力标记，生成不可变的 <code>PreparedHtml</code>，无需重复解析即可跨视口复用或做前置能力拦截。</p>
    </div>

    <div class="hr-pipe-controls">
      <div class="hr-pipe-group" role="group" aria-label="选择输入源" data-hr-pipe-input-group>
        <button type="button" class="hr-pipe-chip is-active" data-pipe-input="markdown" aria-pressed="true">Markdown + 代码块</button>
        <button type="button" class="hr-pipe-chip" data-pipe-input="template" aria-pressed="false">Jinja2 + 本地字体</button>
        <button type="button" class="hr-pipe-chip" data-pipe-input="math" aria-pressed="false">Markdown + LaTeX 公式</button>
      </div>
      <div class="hr-pipe-group" role="group" aria-label="选择目标执行器与视口" data-hr-pipe-exec-group>
        <button type="button" class="hr-pipe-chip is-active" data-pipe-exec="takumi-mobile" aria-pressed="true">Takumi · 420px 卡片</button>
        <button type="button" class="hr-pipe-chip" data-pipe-exec="takumi-wide" aria-pressed="false">Takumi · 960px 看板</button>
        <button type="button" class="hr-pipe-chip" data-pipe-exec="playwright" aria-pressed="false">Playwright · 远程浏览器</button>
      </div>
    </div>

    <div class="hr-bridge-grid" data-hr-pipe-grid data-pipe-state="ok">
      <div class="hr-rift-pane" data-spot-card>
        <div class="hr-pane-head">
          <strong>1 · HtmlPreparer</strong>
          <span class="hr-pane-badge" data-hr-pipe-method>prepare_markdown()</span>
        </div>
        <div class="hr-ir-inspector">
          <div class="hr-ir-source">
            <div class="hr-ir-source-bar">
              <span class="hr-ir-source-file" data-hr-ir-file>release_021.md · 输入源码</span>
              <span class="hr-ir-source-tag" data-hr-ir-stage>Markdown + Pygments</span>
            </div>
            <pre class="hr-ir-source-pre"><code data-hr-ir-source># v0.2.1 发布速览
设置 `html.markdown_theme` 为 dark，正文与代码同步切换到深色。

```python
await renderer.rasterize_prepared(ir)
```</code></pre>
          </div>
          <div class="hr-ir-row">
            <span class="hr-ir-label">html_slices</span>
            <code class="hr-ir-val" data-hr-ir-offsets>base_tag @0..38 · body @42..1248</code>
          </div>
          <div class="hr-ir-row">
            <span class="hr-ir-label">local_assets</span>
            <code class="hr-ir-val" data-hr-ir-assets>0 external · Pygments inline CSS</code>
          </div>
          <div class="hr-ir-row">
            <span class="hr-ir-label">requirements</span>
            <div class="hr-req-pills">
              <span class="hr-req-pill" data-req="local" data-active="false">LOCAL_RESOURCE</span>
              <span class="hr-req-pill" data-req="js" data-active="false">JAVASCRIPT</span>
              <span class="hr-req-pill" data-req="net" data-active="false">NETWORK</span>
            </div>
          </div>
          <div class="hr-ir-code" data-hr-ir-summary>PreparedHtml(source="markdown", frozen=True, parse_calls=1)</div>
        </div>
      </div>

      <div class="hr-signal-bridge" aria-hidden="true">
        <canvas class="hr-pipeline-canvas" data-hr-pipeline-canvas></canvas>
        <div class="hr-bridge-track">
          <span class="hr-bridge-pulse"></span>
        </div>
      </div>

      <div class="hr-rift-pane" data-spot-card>
        <div class="hr-pane-head">
          <strong>2 · PreparedHtmlExecutor</strong>
          <span class="hr-pane-badge" data-hr-pipe-target>Takumi · 420px @ 2x</span>
        </div>
        <div class="hr-exec-stage" data-hr-exec-stage>
          <div class="hr-exec-ok" data-hr-exec-ok>
            <div class="hr-exec-frame" data-hr-exec-frame data-pipe-view="markdown" data-pipe-layout="compact">
              <div class="hr-exec-frame-bar">
                <span class="hr-exec-dot"></span>
                <span class="hr-exec-frame-title" data-hr-exec-frame-title>rendered_card.png · 840 × 560</span>
                <span class="hr-exec-frame-pill" data-hr-exec-frame-pill>2.0x PNG</span>
              </div>
              <div class="hr-exec-frame-body">
                <div class="hr-exec-card" data-exec-card="markdown">
                  <div class="hr-ec-col">
                    <div class="hr-ec-h"># v0.2.1 发布速览</div>
                    <p class="hr-ec-p">设置 <code>html.markdown_theme</code> 为 dark，正文与代码同步切换到深色。</p>
                    <div class="hr-ec-badges"><span>✓ GFM Table</span><span>✓ Pygments</span></div>
                  </div>
                  <div class="hr-ec-col">
                    <div class="hr-ec-code">
                      <span><i>await</i> renderer.rasterize_prepared(ir)</span>
                      <span><i># 0 re-parse · 11.2 ms</i></span>
                    </div>
                    <div class="hr-ec-kv"><span>Takumi Rust</span><b>11.2 ms</b></div>
                  </div>
                </div>
                <div class="hr-exec-card" data-exec-card="template" hidden>
                  <div class="hr-ec-col">
                    <div class="hr-ec-user">
                      <span class="hr-ec-avatar">EN</span>
                      <div><strong>Entari Production</strong><small>Noto Sans SC · U+4E00–9FFF</small></div>
                      <span class="hr-ec-status">ONLINE</span>
                    </div>
                    <div class="hr-ec-bars">
                      <div><span>模板缓存命中</span><b>98.6%</b></div>
                      <i style="width:96%"></i>
                    </div>
                  </div>
                  <div class="hr-ec-col">
                    <div class="hr-ec-stat-grid">
                      <div><small>活跃插件</small><b>24</b></div>
                      <div><small>并发预算</small><b>2 / 2</b></div>
                      <div><small>资源白名单</small><b>3 dirs</b></div>
                      <div><small>内存驻留</small><b>42 MiB</b></div>
                    </div>
                  </div>
                </div>
                <div class="hr-exec-card" data-exec-card="math" hidden>
                  <div class="hr-ec-col">
                    <div class="hr-ec-h">高斯积分与频谱密度</div>
                    <div class="hr-ec-math">∫<sub>−∞</sub><sup>+∞</sup> e<sup>−a x²</sup> dx = √(π / a)</div>
                    <p class="hr-ec-p">离线注入 KaTeX 字体与样式，由远程 Chromium 精确排版截图。</p>
                  </div>
                  <div class="hr-ec-col">
                    <svg class="hr-ec-plot" viewBox="0 0 200 84" fill="none" aria-hidden="true">
                      <path d="M10 74 L190 74" stroke="currentColor" stroke-opacity="0.2" />
                      <path d="M12 72 C48 72, 68 14, 100 14 C132 14, 152 72, 188 72" stroke="#60a5fa" stroke-width="2.4" fill="rgba(96,165,250,0.14)" />
                      <circle cx="100" cy="14" r="3.5" fill="#6ee7b7" />
                    </svg>
                  </div>
                </div>
              </div>
            </div>
            <div class="hr-exec-meta" data-hr-exec-meta>RenderedImage(840×560, "image/png") · 0 次二次 HTML 解析</div>
          </div>
          <div class="hr-exec-guard" data-hr-exec-guard hidden>
            <span class="hr-guard-badge">UnsupportedDocumentFeatureError</span>
            <p class="hr-guard-desc">检测到 <code>PreparedHtml.requirements</code> 包含 <code>JAVASCRIPT</code>（KaTeX 公式脚本），Takumi 在进入排版前直接前置拦截，避免静默渲染残缺图片。</p>
            <button type="button" class="hr-guard-switch-btn" data-hr-switch-playwright>一键切换至 Playwright 渲染 →</button>
          </div>
        </div>
      </div>
    </div>

    <div class="hr-pipe-beats">
      <div class="hr-pipe-beat">
        <span class="hr-pipe-beat-num">01</span>
        <span class="hr-pipe-beat-text"><code>parse_html()</code> 单入口切片</span>
      </div>
      <div class="hr-pipe-beat">
        <span class="hr-pipe-beat-num">02</span>
        <span class="hr-pipe-beat-text">符号链接与内网前置校验</span>
      </div>
      <div class="hr-pipe-beat">
        <span class="hr-pipe-beat-num">03</span>
        <span class="hr-pipe-beat-text"><code>DocumentRequirement</code> 预检</span>
      </div>
      <div class="hr-pipe-beat">
        <span class="hr-pipe-beat-num">04</span>
        <span class="hr-pipe-beat-text"><code>PreparedHtml</code> 多视口复用</span>
      </div>
    </div>
  </div>
</section>

<section class="hr-section" id="contracts" aria-labelledby="hr-contracts-title">
  <div class="hr-container">
    <div class="hr-spec-head">
      <div>
        <span class="hr-section-kicker">CALLER-FIRST CONTRACTS</span>
        <h2 id="hr-contracts-title">六大依赖注入契约，把通用接口与引擎特长彻底解耦。</h2>
      </div>
      <p class="hr-section-note">业务插件按需声明最小协议接口，底层切换 Takumi 或 Playwright 无需改动调用代码；需要引擎独有能力时再通过 <code>async with</code> 租约安全借用。</p>
    </div>

    <div class="hr-studio-tabs" role="tablist" aria-label="核心契约与能力">
      <button type="button" role="tab" class="hr-studio-tab is-active" id="hr-tab-renderer" aria-controls="hr-panel-renderer" data-hr-studio-tab="renderer" aria-selected="true">HtmlRenderer</button>
      <button type="button" role="tab" class="hr-studio-tab" id="hr-tab-takumi" aria-controls="hr-panel-takumi" data-hr-studio-tab="takumi" aria-selected="false">Takumi 专属能力</button>
      <button type="button" role="tab" class="hr-studio-tab" id="hr-tab-playwright" aria-controls="hr-panel-playwright" data-hr-studio-tab="playwright" aria-selected="false">Playwright 租约</button>
      <button type="button" role="tab" class="hr-studio-tab" id="hr-tab-drawing" aria-controls="hr-panel-drawing" data-hr-studio-tab="drawing" aria-selected="false">Pillow / Skia 绘图</button>
      <button type="button" role="tab" class="hr-studio-tab" id="hr-tab-resources" aria-controls="hr-panel-resources" data-hr-studio-tab="resources" aria-selected="false">模板与资源发布</button>
      <button type="button" role="tab" class="hr-studio-tab" id="hr-tab-provider" aria-controls="hr-panel-provider" data-hr-studio-tab="provider" aria-selected="false">Provider 扩展与嵌入</button>
    </div>

    <div class="hr-studio-stage" data-spot-card>
      <div class="hr-studio-panel" id="hr-panel-renderer" role="tabpanel" aria-labelledby="hr-tab-renderer" data-hr-studio-panel="renderer">
        <div class="hr-st-pane">
          <div class="hr-st-pane-head">
            <span class="hr-st-badge">4 类输入统一渲染输出展示</span>
            <span class="hr-st-meta">切换入口查看真实光栅产物</span>
          </div>

          <div class="hr-rm-tabs" role="group" aria-label="切换 HtmlRenderer 输入入口">
            <button type="button" class="hr-rm-tab is-active" data-hr-rm-tab="markdown" aria-pressed="true">rasterize_markdown</button>
            <button type="button" class="hr-rm-tab" data-hr-rm-tab="template" aria-pressed="false">rasterize_template</button>
            <button type="button" class="hr-rm-tab" data-hr-rm-tab="html" aria-pressed="false">rasterize_html</button>
            <button type="button" class="hr-rm-tab" data-hr-rm-tab="text" aria-pressed="false">rasterize_text</button>
          </div>

          <div class="hr-st-preview-stage">
            <div class="hr-rm-view" data-hr-rm-view="markdown">
              <div class="hr-rm-card hr-rm-md">
                <div class="hr-rm-card-head">
                  <strong>渲染耗时 · 示例数据</strong>
                  <span class="hr-rm-pill">GFM + Pygments</span>
                </div>
                <div class="hr-rm-syn">
                  <span><i>await</i> renderer.<b>rasterize_markdown</b>(src)</span>
                </div>
                <table class="hr-rm-table">
                  <thead>
                    <tr>
                      <th>Provider</th>
                      <th>P50 耗时</th>
                      <th>运行形态</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>Takumi</td>
                      <td>11.4 ms</td>
                      <td>进程内 Rust</td>
                    </tr>
                    <tr>
                      <td>Playwright</td>
                      <td>68.0 ms</td>
                      <td>Chromium CDP</td>
                    </tr>
                  </tbody>
                </table>
                <div class="hr-rm-callout">
                  <b>TIP</b>
                  <span>内置 GitHub 排版、GFM 表格与 Pygments 静态高亮。</span>
                </div>
              </div>
            </div>

            <div class="hr-rm-view" data-hr-rm-view="template" hidden>
              <div class="hr-rm-card hr-rm-tpl">
                <div class="hr-rm-user">
                  <span class="hr-rm-avatar" aria-hidden="true">TR</span>
                  <div class="hr-rm-user-meta">
                    <strong>{{ member.name }} · Tacrolimus</strong>
                    <span>Guild #0042 · Jinja2 Context</span>
                  </div>
                  <span class="hr-rm-pill">群聊活跃 · 中文混排</span>
                </div>
                <div class="hr-rm-tiles">
                  <div class="hr-rm-tile">
                    <small>消息交互</small>
                    <strong>1,284</strong>
                  </div>
                  <div class="hr-rm-tile">
                    <small>连续签到</small>
                    <strong>19 天</strong>
                  </div>
                  <div class="hr-rm-tile">
                    <small>群内排行</small>
                    <strong>#3</strong>
                  </div>
                </div>
                <div class="hr-rm-progress">
                  <span>Lv.42 · 经验进度 78%</span>
                  <i><b style="width: 78%"></b></i>
                </div>
              </div>
            </div>

            <div class="hr-rm-view" data-hr-rm-view="html" hidden>
              <div class="hr-rm-card hr-rm-html">
                <div class="hr-rm-bento">
                  <div class="hr-rm-bento-cell is-primary">
                    <span class="hr-rm-dot-row"><i class="hr-rm-dot"></i>ONLINE · Takumi</span>
                    <strong>Render Worker #01</strong>
                    <small>720 × 440 · PNG · 2.0x DPR</small>
                  </div>
                  <div class="hr-rm-bento-cell">
                    <small>P50 渲染延迟</small>
                    <strong>9.8 ms</strong>
                    <svg class="hr-rm-spark" viewBox="0 0 110 24" fill="none" aria-hidden="true">
                      <path d="M2 18 L20 14 L38 16 L56 9 L74 12 L92 5 L108 7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
                    </svg>
                  </div>
                </div>
                <div class="hr-rm-tag-row">
                  <span class="hr-rm-pill">Flex / Grid</span>
                  <span class="hr-rm-pill">Inline CSS</span>
                  <span class="hr-rm-pill">2x DPR</span>
                </div>
              </div>
            </div>

            <div class="hr-rm-view" data-hr-rm-view="text" hidden>
              <div class="hr-rm-card hr-rm-text">
                <div class="hr-rm-log-head">
                  <span>runtime.log · rasterize_text()</span>
                  <span class="hr-rm-pill">Monospace</span>
                </div>
                <div class="hr-rm-log-lines">
                  <div><i>01</i><span>[INFO] runtime.startup: provider=takumi</span></div>
                  <div><i>02</i><span>[INFO] font.subset: NotoSansSC-CJK loaded</span></div>
                  <div><i>03</i><span>[WARN] cache.compiled: miss -&gt; 4.2 ms</span></div>
                  <div><i>04</i><span>[ OK ] render.done: 1440x680 image/png</span></div>
                </div>
              </div>
            </div>
          </div>

          <div class="hr-st-readout-bar">
            <code data-hr-raster-readout>RenderedImage · 1440 × 680 px · image/png</code>
          </div>
        </div>

        <div class="hr-st-code-col">
          <div class="hr-st-code-head">
            <span>Entari DI · HtmlRenderer 最小契约</span>
            <span class="hr-st-code-pills">
              <code>rasterize_html</code>
              <code>rasterize_markdown</code>
              <code>rasterize_text</code>
              <code>rasterize_template</code>
              <code>rasterize_prepared</code>
            </span>
          </div>
          <pre class="hr-st-code"><code data-hr-rm-code>from entari_plugin_htmlrender import (
    HtmlRenderer,
    RasterOptions,
)

async def render_notes(
    renderer: HtmlRenderer,
) -&gt; bytes:
    md = "# v0.2\n| Engine | P50 |\n| Takumi | 11ms |"
    opts = RasterOptions(
        width=720,
        device_pixel_ratio=2.0,
    )
    img = await renderer.rasterize_markdown(
        md,
        raster=opts,
    )
    return bytes(img)</code></pre>
          <div class="hr-st-code-foot">
            <span class="hr-st-note">返回不可变 <code>RenderedImage</code>，携带实际像素宽高与 MIME 类型。</span>
            <a class="hr-inline-link" href="guides/rendering/">阅读渲染指南 →</a>
          </div>
        </div>
      </div>

      <div class="hr-studio-panel" id="hr-panel-takumi" role="tabpanel" aria-labelledby="hr-tab-takumi" data-hr-studio-panel="takumi" hidden>
        <div class="hr-st-pane">
          <div class="hr-st-pane-head">
            <span class="hr-st-badge">Takumi 原生管线特性</span>
            <span class="hr-st-meta">Rust 进程内渲染 · 零浏览器开销</span>
          </div>

          <div class="hr-tk-cap-grid">
            <article class="hr-tk-cap-card">
              <div class="hr-tk-cap-top">
                <strong>Unicode-Range 字体子集</strong>
                <span>统一家族自动分片匹配</span>
              </div>
              <div class="hr-tk-subset-bar">
                <div class="hr-tk-subset-seg is-latin">
                  <code>NotoSansSC-Latin.woff2</code>
                  <span>U+0000–00FF</span>
                </div>
                <div class="hr-tk-subset-seg is-cjk">
                  <code>NotoSansSC-CJK.woff2</code>
                  <span>U+4E00–9FFF</span>
                </div>
              </div>
              <p class="hr-tk-cap-desc">同一 <code>"Noto Sans SC"</code> 家族名下按码位区间按需加载，减少字体驻留内存。</p>
            </article>

            <article class="hr-tk-cap-card">
              <div class="hr-tk-cap-top">
                <strong>矢量 SVG 与动图帧编码</strong>
                <span>多格式帧率与抖动控制</span>
              </div>
              <div class="hr-tk-badge-row">
                <span class="hr-tk-pill is-accent">render_svg_html()</span>
                <span class="hr-tk-pill">WebP / APNG 90 FPS</span>
                <span class="hr-tk-pill">GIF 50 FPS</span>
              </div>
              <p class="hr-tk-cap-desc">支持直接导出矢量 SVG 节点树，动图编码内置 <code>ordered-bayer</code> 与 <code>floyd-steinberg</code> 抖动模式。</p>
            </article>

            <article class="hr-tk-cap-card is-wide">
              <div class="hr-tk-cap-top">
                <strong>三级缓存协同与 Panic 隔离</strong>
                <span>高并发复用 · 故障自动隔离</span>
              </div>
              <div class="hr-tk-cache-row">
                <div class="hr-tk-cache-node">
                  <strong>takumi_compiled</strong>
                  <span>Singleflight LRU</span>
                </div>
                <span class="hr-tk-cache-arrow" aria-hidden="true">→</span>
                <div class="hr-tk-cache-node">
                  <strong>Native Resource Cache</strong>
                  <span>64 MiB 默认上限</span>
                </div>
                <span class="hr-tk-cache-arrow" aria-hidden="true">→</span>
                <div class="hr-tk-cache-node">
                  <strong>Evictable Font Cache</strong>
                  <span>Panic poisoning guard</span>
                </div>
              </div>
            </article>
          </div>
        </div>

        <div class="hr-st-code-col">
          <div class="hr-st-code-head">
            <span>Takumi Capability · 租约借用原生编译与测量 API</span>
            <span class="hr-st-code-pills">
              <code>compile_html</code>
              <code>measure_compiled</code>
              <code>render_svg_compiled</code>
              <code>render_animation</code>
            </span>
          </div>
          <pre class="hr-st-code"><code>takumi = service.capabilities.takumi
async with takumi.lease_api() as api:
    compiled = await api.compile_html(
        "&lt;div class='badge'&gt;Takumi&lt;/div&gt;",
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
    )</code></pre>
          <div class="hr-st-code-foot">
            <span class="hr-st-note">预编译结果可在批量测算、SVG 导出与高帧率动图间复用，避免重复解析。</span>
            <a class="hr-inline-link" href="configuration/takumi/">配置 Takumi 引擎 →</a>
          </div>
        </div>
      </div>

      <div class="hr-studio-panel" id="hr-panel-playwright" role="tabpanel" aria-labelledby="hr-tab-playwright" data-hr-studio-panel="playwright" hidden>
        <div class="hr-st-pane">
          <div class="hr-st-pane-head">
            <span class="hr-st-badge">CSS 选择器截图检视器</span>
            <span class="hr-st-meta" data-hr-dom-readout>.profile-card · 640 × 280</span>
          </div>

          <div class="hr-pw-mockup">
            <div class="hr-pw-chrome">
              <span>https://internal.local/dashboard</span>
              <div class="hr-pw-gates">
                <span class="hr-pw-gate-badge">WS Version Gate: SAFE</span>
                <span class="hr-pw-gate-badge">KaTeX Offline Assets</span>
              </div>
            </div>

            <div class="hr-pw-dom-canvas">
              <button type="button" class="hr-dom-target is-active" data-dom-sel=".profile-card" data-dom-size="640 × 280" aria-pressed="true">
                <span class="hr-dom-label"><code>.profile-card</code> · 640 × 280</span>
                <span class="hr-dom-profile">
                  <span class="hr-dom-avatar" aria-hidden="true">AT</span>
                  <span class="hr-dom-profile-body">
                    <span class="hr-dom-profile-head">
                      <strong>Tacrolimus · Lv.42</strong>
                      <span class="hr-dom-tags">
                        <span>Maintainer</span>
                        <span>Takumi</span>
                      </span>
                    </span>
                    <span class="hr-dom-xp" aria-hidden="true"><b style="width: 78%"></b></span>
                  </span>
                </span>
              </button>

              <button type="button" class="hr-dom-target" data-dom-sel="#metrics-chart" data-dom-size="640 × 220" aria-pressed="false">
                <span class="hr-dom-label"><code>#metrics-chart</code> · 640 × 220</span>
                <span class="hr-dom-chart">
                  <svg class="hr-dom-bars" viewBox="0 0 120 34" width="120" height="34" fill="none" aria-hidden="true">
                    <rect x="4" y="18" width="12" height="14" rx="2.5" fill="currentColor" opacity="0.34" />
                    <rect x="23" y="10" width="12" height="22" rx="2.5" fill="currentColor" opacity="0.54" />
                    <rect x="42" y="4" width="12" height="28" rx="2.5" fill="currentColor" opacity="0.92" />
                    <rect x="61" y="8" width="12" height="24" rx="2.5" fill="currentColor" opacity="0.72" />
                    <rect x="80" y="14" width="12" height="18" rx="2.5" fill="currentColor" opacity="0.48" />
                    <rect x="99" y="21" width="12" height="11" rx="2.5" fill="currentColor" opacity="0.32" />
                  </svg>
                  <span class="hr-dom-math">μ = 14.2 ms · σ = 1.8 ms</span>
                </span>
              </button>

              <button type="button" class="hr-dom-target is-full" data-dom-sel="full_page" data-dom-size="1280 × 1640" aria-pressed="false">
                <span class="hr-dom-label"><code>full_page</code> · 1280 × 1640</span>
                <span class="hr-dom-ruler">
                  <span class="hr-dom-ruler-track" aria-hidden="true">
                    <span></span>
                    <span></span>
                    <span></span>
                  </span>
                  <span class="hr-dom-sub">Full Scroll Document · 3 Sections · 2x Retina</span>
                </span>
              </button>
            </div>
          </div>
        </div>

        <div class="hr-st-code-col">
          <div class="hr-st-code-head">
            <span>Playwright Capability · 独占 Page 租约与选择器定位</span>
            <span class="hr-st-code-pills">
              <code>lease_page</code>
              <code>locator.screenshot</code>
            </span>
          </div>
          <pre class="hr-st-code"><code>pw = service.capabilities.playwright
async with pw.lease_page(
    viewport={"width": 1280, "height": 720}
) as page:
    await page.set_content(prepared.html)
    sel = "<span data-hr-pw-selector>.profile-card</span>"
    if sel == "full_page":
        raw = await page.screenshot(
            full_page=True
        )
    else:
        loc = page.locator(sel)
        raw = await loc.screenshot()</code></pre>
          <div class="hr-st-code-foot">
            <span class="hr-st-note">租约退出时自动回收上下文与页面句柄，远程 CDP 连接启用版本门禁校验。</span>
            <a class="hr-inline-link" href="guides/browser-and-capabilities/">浏览能力租约指南 →</a>
          </div>
        </div>
      </div>

      <div class="hr-studio-panel" id="hr-panel-drawing" role="tabpanel" aria-labelledby="hr-tab-drawing" data-hr-studio-panel="drawing" hidden>
        <div class="hr-st-pane">
          <div class="hr-st-pane-head">
            <span class="hr-st-badge">Pillow / Skia 双后端视觉输出</span>
            <span class="hr-st-meta">SHA-256 指纹热重载</span>
          </div>

          <div class="hr-draw-compare" data-hr-draw-stage data-palette="0">
            <div class="hr-draw-col">
              <strong>PillowCanvas</strong>
              <span>RGBA 位图合成 · 零系统库依赖</span>
              <div class="hr-pil-demo" aria-hidden="true">
                <div class="hr-pil-mosaic">
                  <span style="background: #f97316"></span>
                  <span style="background: #38bdf8"></span>
                  <span style="background: #10b981"></span>
                  <span style="background: #a855f7"></span>
                </div>
                <div class="hr-pil-meta">
                  <strong>Rank #01 · Guild MVP</strong>
                  <span>RGBA Composite · 4 Layers</span>
                  <code>PIL 800×360 · RGBA</code>
                </div>
              </div>
            </div>
            <div class="hr-draw-col is-skia">
              <strong>SkiaCanvas</strong>
              <span>矢量抗锯齿路径 · 线性渐变着色</span>
              <svg class="hr-skia-demo" viewBox="0 0 220 76" fill="none" aria-hidden="true">
                <defs>
                  <linearGradient id="hr-skia-grad" x1="0" y1="0" x2="220" y2="76" gradientUnits="userSpaceOnUse">
                    <stop class="hr-skia-stop-a" offset="0%" stop-color="var(--hr-skia-a, #38bdf8)" />
                    <stop class="hr-skia-stop-b" offset="100%" stop-color="var(--hr-skia-b, #818cf8)" />
                  </linearGradient>
                  <linearGradient id="hr-skia-fill" x1="78" y1="18" x2="78" y2="62" gradientUnits="userSpaceOnUse">
                    <stop offset="0%" stop-color="var(--hr-skia-a, #38bdf8)" stop-opacity="0.24" />
                    <stop offset="100%" stop-color="var(--hr-skia-b, #818cf8)" stop-opacity="0.02" />
                  </linearGradient>
                </defs>
                <circle class="hr-skia-ring-bg" cx="38" cy="38" r="22" stroke="currentColor" stroke-opacity="0.16" stroke-width="5.5" />
                <circle class="hr-skia-ring-fg" cx="38" cy="38" r="22" stroke="url(#hr-skia-grad)" stroke-width="5.5" stroke-dasharray="116 140" stroke-linecap="round" transform="rotate(-90 38 38)" />
                <text class="hr-skia-score" x="38" y="42" text-anchor="middle" fill="currentColor" font-size="11.5" font-weight="700" data-hr-skia-score>84%</text>
                <path class="hr-skia-area" d="M78 58 L78 50 C96 48, 110 22, 134 26 C158 30, 174 44, 206 18 L206 58 Z" fill="url(#hr-skia-fill)" />
                <path class="hr-skia-curve" d="M78 50 C96 48, 110 22, 134 26 C158 30, 174 44, 206 18" stroke="url(#hr-skia-grad)" stroke-width="2.6" stroke-linecap="round" />
                <circle class="hr-skia-node" cx="134" cy="26" r="3.2" fill="var(--hr-skia-a, #38bdf8)" />
                <circle class="hr-skia-node" cx="206" cy="18" r="3.2" fill="var(--hr-skia-b, #818cf8)" />
                <rect x="134" y="50" width="76" height="17" rx="8.5" fill="currentColor" fill-opacity="0.08" />
                <text x="172" y="61.5" text-anchor="middle" fill="currentColor" font-size="8.5" font-weight="600" opacity="0.82">Skia GPU/CPU</text>
              </svg>
            </div>
          </div>

          <div class="hr-draw-summary">
            <div class="hr-draw-summary-item">
              <strong>SHA-256 按需源码指纹热重载（<code>reload: true</code>）</strong>
              <span>每次 <code>render()</code> 比对模块源码摘要并原子切换代数；语法或导入失败时保留上一有效版本，零中断服务。</span>
            </div>
            <div class="hr-draw-summary-item">
              <strong>零外部依赖 <code>RasterScene</code></strong>
              <span>无需编写画布脚本即可用声明式矩形、圆角卡片与分割线组装轻量图像。</span>
            </div>
          </div>
        </div>

        <div class="hr-st-code-col">
          <div class="hr-st-code-head">
            <span>DrawingRenderer · 绘图模块定义与热重载调用</span>
            <span class="hr-st-code-pills">
              <code>SkiaCanvas</code>
              <code>PillowCanvas</code>
              <code>RasterScene</code>
            </span>
          </div>
          <pre class="hr-st-code"><code>from collections.abc import Mapping
from entari_plugin_htmlrender.adapters import (
    pillow,
)

def draw(
    canvas: pillow.PillowCanvas,
    data: Mapping[str, object],
) -&gt; None:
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
)</code></pre>
          <div class="hr-st-code-foot">
            <span class="hr-st-note">语法错误或导入失败时自动保留上一有效代数，保证线上请求不中断。</span>
            <a class="hr-inline-link" href="guides/python-drawing/">阅读 Python 绘图指南 →</a>
          </div>
        </div>
      </div>

      <div class="hr-studio-panel" id="hr-panel-resources" role="tabpanel" aria-labelledby="hr-tab-resources" data-hr-studio-panel="resources" hidden>
        <div class="hr-st-pane">
          <div class="hr-st-pane-head">
            <span class="hr-st-badge">模板准备与 Filehost 作用域发布</span>
            <span class="hr-st-meta"><code>provider: null</code> 下依然可用</span>
          </div>

          <div class="hr-res-flow">
            <div class="hr-res-step">
              <span class="hr-res-num">01</span>
              <div>
                <strong>TemplateRef(root, name)</strong>
                <p>在白名单模板根目录内渲染 Jinja2，隔离路径穿越与越权读取。</p>
              </div>
            </div>
            <div class="hr-res-step">
              <span class="hr-res-num">02</span>
              <div>
                <strong>ResourceAccess.resolve_template_vars()</strong>
                <p>将上下文中的本地文件与受控外链解析为统一资源句柄。</p>
              </div>
            </div>
            <div class="hr-res-step">
              <span class="hr-res-num">03</span>
              <div>
                <strong>ResourceAccess.publish() · Scoped Filehost</strong>
                <p>签发 <code>/_htmlrender/assets/...</code> 临时地址；强制校验 <code>X-HTMLRender-Filehost-Request</code> 精确无片段 URL 匹配、禁止跨重定向透传、租约钉扎 LRU 淘汰。</p>
              </div>
            </div>
          </div>
        </div>

        <div class="hr-st-code-col">
          <div class="hr-st-code-head">
            <span>TemplateRenderer &amp; ResourceAccess · 独立资源发布</span>
            <span class="hr-st-code-pills">
              <code>TemplateRef</code>
              <code>resolve_template_vars</code>
              <code>publish</code>
            </span>
          </div>
          <pre class="hr-st-code"><code>from pathlib import Path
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
    await notify_worker(pub.url)</code></pre>
          <div class="hr-st-code-foot">
            <span class="hr-st-note">即使配置 <code>provider: null</code>，<code>TemplateRenderer</code> 与 <code>ResourceAccess</code> 仍完整运行。</span>
            <a class="hr-inline-link" href="guides/templates-and-resources/">阅读模板与资源指南 →</a>
          </div>
        </div>
      </div>

      <div class="hr-studio-panel" id="hr-panel-provider" role="tabpanel" aria-labelledby="hr-tab-provider" data-hr-studio-panel="provider" hidden>
        <div class="hr-st-pane">
          <div class="hr-st-pane-head">
            <span class="hr-st-badge">分层解耦与独立嵌入式运行</span>
            <span class="hr-st-meta">entari_plugin_htmlrender.providers.v2</span>
          </div>

          <div class="hr-arch-stack">
            <div class="hr-arch-layer is-adapters">
              <span class="hr-arch-tag">Host Integrations</span>
              <code>Entari Plugin (Launart + DI) · Standalone AnyIO / Asyncio Host</code>
            </div>
            <div class="hr-arch-layer is-core">
              <span class="hr-arch-tag">Core Domain (Zero Framework Coupling)</span>
              <div class="hr-arch-modules">
                <span>preparation</span>
                <span>rendering</span>
                <span>resources</span>
                <span>graphics</span>
                <span>runtime</span>
              </div>
            </div>
            <div class="hr-arch-layer is-providers">
              <span class="hr-arch-tag">Provider Discovery · providers.v2</span>
              <code>takumi · playwright · custom third-party providers</code>
            </div>
          </div>
        </div>

        <div class="hr-st-code-col">
          <div class="hr-st-code-head">
            <span>Standalone Runtime · 脱离 Entari 直接嵌入任意异步服务</span>
            <span class="hr-st-code-pills">
              <code>HtmlRenderConfig</code>
              <code>build_runtime_plan</code>
            </span>
          </div>
          <pre class="hr-st-code"><code>from entari_plugin_htmlrender.composition import (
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
    await runtime.aclose()</code></pre>
          <div class="hr-st-code-foot">
            <span class="hr-st-note">第三方渲染后端通过 <code>entari_plugin_htmlrender.providers.v2</code> 入口点注册即可接入。</span>
            <span class="hr-st-links">
              <a class="hr-inline-link" href="reference/custom-provider/">自定义 Provider →</a>
              <a class="hr-inline-link" href="reference/architecture/">核心架构参考 →</a>
            </span>
          </div>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="hr-section" id="guard" aria-labelledby="hr-guard-title">
  <div class="hr-container">
    <div class="hr-spec-head">
      <div>
        <span class="hr-section-kicker">ZERO-TRUST &amp; LIFECYCLE</span>
        <h2 id="hr-guard-title">默认最小权限的资源沙箱，与事务级生命周期治理。</h2>
      </div>
      <p class="hr-section-note">从本地符号链接逃逸拦截、DNS 预解析套接字绑定，到 Launart 两阶段热重载与低基数指标导出，所有生产边界均在核心层强制执行。</p>
    </div>

    <div class="hr-pillars">
      <article class="hr-pillar" data-spot-card>
        <span class="hr-pillar-num">01</span>
        <h3>真实路径白名单与敏感目录兜底</h3>
        <p><code>allowed_paths</code> 默认全拒，每次读取均调用 <code>resolve()</code> 穿透符号链接，并内置 <code>.ssh</code>、<code>.aws</code>、<code>.env*</code>、<code>/etc</code>、<code>/proc</code> 跨平台黑名单兜底。</p>
      </article>

      <article class="hr-pillar" data-spot-card>
        <span class="hr-pillar-num">02</span>
        <h3>逐跳 DNS 绑定与私网 / CGNAT 拦截</h3>
        <p>默认拦截回环、RFC 1918 私网、<code>100.64.0.0/10</code> (CGNAT) 与 IPv6 ULA；预解析全部 IP 并绑定底层连接防 DNS 重绑定，最多 5 跳重定向逐跳复核。</p>
      </article>

      <article class="hr-pillar" data-spot-card>
        <span class="hr-pillar-num">03</span>
        <h3>Launart 三阶段排空与两阶段重载</h3>
        <p>关闭时切入 <code>CLOSING</code> 拒收新请求并护盾排空在途租约；热重载先在暂存阶段校验配置与绘图模块，失败时线上旧实例零中断继续服务。</p>
      </article>

      <article class="hr-pillar" data-spot-card>
        <span class="hr-pillar-num">04</span>
        <h3>低基数可观测性与有界错误链</h3>
        <p>原生支持 Prometheus（含 Exemplar）与 Sentry 2.x 追踪，指标严格限定 <code>{op, backend, status}</code> 低基数标签；错误树清洗 ANSI 并裁剪至最多 3 层原因链。</p>
      </article>
    </div>

    <div class="hr-guard-workbench" data-spot-card>
      <div class="hr-guard-head">
        <strong>交互式资源策略演练台</strong>
        <span>点击不同资源请求，观察核心层 4 道安全门禁的实时裁决结果</span>
      </div>

      <div class="hr-vector-list" role="group" aria-label="预设资源安全测试向量">
        <button type="button" class="hr-vector-btn is-active" data-vector="allow-local" aria-pressed="true">
          <code>templates/help_card.html.j2</code>
          <span>白名单本地模板</span>
        </button>
        <button type="button" class="hr-vector-btn" data-vector="symlink-escape" aria-pressed="false">
          <code>assets/link_to_ssh/id_rsa</code>
          <span>符号链接逃逸</span>
        </button>
        <button type="button" class="hr-vector-btn" data-vector="cgnat-ssrf" aria-pressed="false">
          <code>http://100.64.0.12/internal</code>
          <span>CGNAT SSRF</span>
        </button>
        <button type="button" class="hr-vector-btn" data-vector="redirect-ssrf" aria-pressed="false">
          <code>https://cdn.example.com/img → 302 http://127.0.0.1:8080/</code>
          <span>重定向回环 + 鉴权剥离</span>
        </button>
        <button type="button" class="hr-vector-btn" data-vector="allow-remote" aria-pressed="false">
          <code>https://cdn.example.com/avatars/bot.png</code>
          <span>白名单公网资源</span>
        </button>
      </div>

      <div class="hr-gate-steps">
        <div class="hr-gate-box" data-gate="path" data-state="pass">
          <span class="hr-gate-idx">GATE 01</span>
          <strong>1. 真实路径 / 协议校验</strong>
        </div>
        <div class="hr-gate-box" data-gate="host" data-state="skip">
          <span class="hr-gate-idx">GATE 02</span>
          <strong>2. 域名白名单与黑名单</strong>
        </div>
        <div class="hr-gate-box" data-gate="dns" data-state="skip">
          <span class="hr-gate-idx">GATE 03</span>
          <strong>3. DNS 解析与套接字绑定</strong>
        </div>
        <div class="hr-gate-box" data-gate="hop" data-state="skip">
          <span class="hr-gate-idx">GATE 04</span>
          <strong>4. 重定向逐跳复检</strong>
        </div>
      </div>

      <div class="hr-guard-verdict" data-hr-guard-verdict data-verdict="pass" role="status" aria-live="polite">
        <strong data-hr-verdict-badge>PASS · 允许加载</strong>
        <code data-hr-verdict-detail>Resolved within allowed_paths/templates · symlink check clean</code>
        <a class="hr-inline-link" href="configuration/resources-and-security/">安全配置详情 →</a>
      </div>
    </div>
  </div>
</section>
<section class="hr-section" id="config" aria-labelledby="hr-config-title">
  <div class="hr-container">
    <div class="hr-config-head">
      <div>
        <span class="hr-section-kicker">MODULAR EXTRAS COMPOSER</span>
        <h2 id="hr-config-title">零冗余基础包，按你的业务场景自由拼装。</h2>
        <p class="hr-section-note">基础包不捆绑任何重型渲染引擎。勾选你需要的 HTML 后端、Python 绘图引擎与生产扩展，即时生成安装命令与经过校验的 <code>entari.yml</code> 配置模板。</p>
      </div>
      <div class="hr-preset-group" role="group" aria-label="推荐预设组合">
        <button type="button" class="hr-preset-btn is-active" data-hr-preset="recommended" aria-pressed="true">推荐 · 轻量静态卡片</button>
        <button type="button" class="hr-preset-btn" data-hr-preset="cluster" aria-pressed="false">远程浏览器集群</button>
        <button type="button" class="hr-preset-btn" data-hr-preset="drawing-only" aria-pressed="false">纯 Python 绘图</button>
        <button type="button" class="hr-preset-btn" data-hr-preset="full" aria-pressed="false">全量集成 [all]</button>
      </div>
    </div>
    <div class="hr-composer-grid">
      <div class="hr-composer-controls" data-spot-card>
        <div class="hr-cfg-group">
          <div class="hr-cfg-label" id="hr-cfg-provider-label">HTML 渲染后端 · <code>provider</code></div>
          <div class="hr-cfg-options" role="radiogroup" aria-labelledby="hr-cfg-provider-label">
            <button type="button" class="hr-cfg-option is-active" data-hr-cfg-provider="takumi" role="radio" aria-checked="true">
              <span class="hr-cfg-option__title"><strong>Takumi</strong> <code>[takumi]</code></span>
              <span class="hr-cfg-option__desc">Rust 进程内原生排版，零浏览器开销</span>
            </button>
            <button type="button" class="hr-cfg-option" data-hr-cfg-provider="playwright" role="radio" aria-checked="false">
              <span class="hr-cfg-option__title"><strong>Playwright</strong> <code>[playwright]</code></span>
              <span class="hr-cfg-option__desc">完整 Chromium / CDP、动态脚本与 KaTeX 公式</span>
            </button>
            <button type="button" class="hr-cfg-option" data-hr-cfg-provider="none" role="radio" aria-checked="false">
              <span class="hr-cfg-option__title"><strong>不启用</strong> <code>(provider: null)</code></span>
              <span class="hr-cfg-option__desc">仅使用模板渲染或独立 Python 绘图</span>
            </button>
          </div>
        </div>
        <div class="hr-cfg-group" data-hr-theme-group>
          <div class="hr-cfg-label" id="hr-cfg-theme-label">Markdown 主题 · <code>html.markdown_theme</code></div>
          <div class="hr-cfg-options" role="group" aria-labelledby="hr-cfg-theme-label">
            <button type="button" class="hr-cfg-option is-active" data-hr-cfg-theme="light" aria-pressed="true">
              <span class="hr-cfg-option__title"><strong>浅色</strong> <code>light</code></span>
            </button>
            <button type="button" class="hr-cfg-option" data-hr-cfg-theme="dark" aria-pressed="false">
              <span class="hr-cfg-option__title"><strong>夜间</strong> <code>dark</code></span>
            </button>
          </div>
        </div>
        <div class="hr-cfg-group">
          <div class="hr-cfg-label" id="hr-cfg-gfx-label">Python 绘图通道 · <code>graphics</code></div>
          <div class="hr-cfg-options" role="group" aria-labelledby="hr-cfg-gfx-label">
            <button type="button" class="hr-cfg-option is-active" data-hr-cfg-gfx="pillow" aria-pressed="true">
              <span class="hr-cfg-option__title"><strong>Pillow</strong> <code>[pillow]</code></span>
              <span class="hr-cfg-option__desc">零系统图形库依赖，适合常规拼图与合成</span>
            </button>
            <button type="button" class="hr-cfg-option" data-hr-cfg-gfx="skia" aria-pressed="false">
              <span class="hr-cfg-option__title"><strong>Skia</strong> <code>[skia]</code></span>
              <span class="hr-cfg-option__desc">高质量 2D 矢量抗锯齿、渐变与复杂路径</span>
            </button>
          </div>
        </div>
        <div class="hr-cfg-group">
          <div class="hr-cfg-label" id="hr-cfg-extras-label">生产环境扩展 · <code>extras</code></div>
          <div class="hr-cfg-options" role="group" aria-labelledby="hr-cfg-extras-label">
            <button type="button" class="hr-cfg-option" data-hr-cfg-extra="filehost" aria-pressed="false">
              <span class="hr-cfg-option__title"><strong>Filehost</strong> <code>[filehost]</code></span>
              <span class="hr-cfg-option__desc">独立 aiohttp 临时资源服务（远程浏览器大文件托管）</span>
            </button>
            <button type="button" class="hr-cfg-option" data-hr-cfg-extra="prometheus" aria-pressed="false">
              <span class="hr-cfg-option__title"><strong>Prometheus</strong> <code>[prometheus]</code></span>
              <span class="hr-cfg-option__desc">低基数计数器、耗时直方图与缓存指标</span>
            </button>
            <button type="button" class="hr-cfg-option" data-hr-cfg-extra="sentry" aria-pressed="false">
              <span class="hr-cfg-option__title"><strong>Sentry</strong> <code>[sentry]</code></span>
              <span class="hr-cfg-option__desc">Sentry 2.x 调用链 Span 与性能指标</span>
            </button>
          </div>
        </div>
      </div>
      <div class="hr-composer-output" data-spot-card>
        <div class="hr-composer-cmd-bar">
          <code><span class="hr-cmd-prompt">$ </span><span data-hr-composed-uv>uv add "entari-plugin-htmlrender[takumi,pillow]>=0.2.1"</span></code>
          <button type="button" class="hr-cmd-copy" data-hr-copy-target="uv" data-copied="false"><span class="hr-cmd-copy__label">复制命令</span></button>
        </div>
        <div class="hr-composer-yaml-head">
          <span class="hr-composer-yaml-file">entari.yml</span>
          <button type="button" class="hr-yaml-copy-btn" data-hr-copy-target="yaml" data-copied="false"><span class="hr-yaml-copy__label">复制 YAML</span></button>
        </div>
        <pre class="hr-composer-yaml"><code data-hr-composed-yaml>plugins:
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
        allowed_paths: [templates, assets, fonts]</code></pre>
        <div class="hr-composer-output-foot">
          <div class="hr-composer-tags" data-hr-composed-notes>
            <span class="hr-composer-tag">进程内 Rust 排版</span>
            <span class="hr-composer-tag">零浏览器开销</span>
            <span class="hr-composer-tag">Pillow 拼图合成</span>
            <span class="hr-composer-tag">startup: probe</span>
          </div>
          <a class="hr-inline-link" href="configuration/overview/">查看完整配置手册 →</a>
        </div>
      </div>
    </div>
  </div>
</section>
<section class="hr-section hr-cta-wrap" id="cta" aria-labelledby="hr-cta-title">
  <div class="hr-container">
    <div class="hr-cta">
      <canvas class="hr-cta-canvas" data-hr-cta-canvas aria-hidden="true"></canvas>
      <div class="hr-cta-copy">
        <span class="hr-cta-eyebrow">READY FOR ENTARI 0.19+ · PYTHON 3.11–3.14</span>
        <h2 id="hr-cta-title">五分钟接入你的第一个图片渲染指令。</h2>
        <p>从零浏览器开销的 Takumi 静态卡片开始，按业务演进无缝扩展模板、Python 绘图与远程浏览器集群。</p>
      </div>
      <div class="hr-cta-actions">
        <a class="hr-cta-primary" href="start/quickstart/">阅读快速开始 →</a>
        <a class="hr-cta-secondary" href="guides/examples/">查看示例与原图</a>
        <a class="hr-cta-secondary" href="reference/api/">公开 API 速查</a>
      </div>
    </div>
  </div>
</section>
<footer class="hr-footer" id="footer">
  <div class="hr-container hr-footer-top">
    <div class="hr-footer-identity">
      <div class="hr-footer-brand"><span class="hr-footer-logo" aria-hidden="true"></span><strong>entari-plugin-htmlrender</strong></div>
      <p class="hr-footer-tagline">面向 Entari 生态的可插拔图片渲染基础设施：统一内容准备、原生与浏览器双引擎、独立 Python 绘图与默认零信任资源沙箱。</p>
      <div class="hr-footer-status"><span class="hr-status-dot" aria-hidden="true"></span><span>v0.2.1 · Python 3.11–3.14 · MIT License</span></div>
    </div>
    <div class="hr-footer-cols">
      <div class="hr-footer-col">
        <h3>快速入门</h3>
        <ul>
          <li><a href="start/quickstart/">快速开始</a></li>
          <li><a href="start/choosing-backend/">方案选型</a></li>
          <li><a href="start/migration-v0.2/">升级到 0.2</a></li>
          <li><a href="changelog/">更新日志</a></li>
        </ul>
      </div>
      <div class="hr-footer-col">
        <h3>使用指南</h3>
        <ul>
          <li><a href="guides/examples/">示例与渲染结果</a></li>
          <li><a href="guides/rendering/">HTML 与 Markdown</a></li>
          <li><a href="guides/templates-and-resources/">Jinja2 与资源</a></li>
          <li><a href="guides/python-drawing/">Python 绘图</a></li>
          <li><a href="guides/browser-and-capabilities/">专属能力租约</a></li>
          <li><a href="guides/best-practices/">生产最佳实践</a></li>
        </ul>
      </div>
      <div class="hr-footer-col">
        <h3>配置与部署</h3>
        <ul>
          <li><a href="configuration/overview/">配置总览</a></li>
          <li><a href="configuration/takumi/">Takumi 与字体</a></li>
          <li><a href="configuration/playwright/">Playwright 与远程</a></li>
          <li><a href="configuration/graphics/">绘图后端配置</a></li>
          <li><a href="configuration/resources-and-security/">安全与 Filehost</a></li>
          <li><a href="configuration/troubleshooting/">故障排查</a></li>
        </ul>
      </div>
      <div class="hr-footer-col">
        <h3>API 与治理</h3>
        <ul>
          <li><a href="reference/api/">公开 API 速查</a></li>
          <li><a href="reference/errors/">错误类型体系</a></li>
          <li><a href="reference/architecture/">架构与独立嵌入</a></li>
          <li><a href="reference/custom-provider/">自定义 Provider</a></li>
          <li><a href="reference/glossary/">术语表</a></li>
          <li><a href="project/contributing/">参与贡献</a></li>
          <li><a href="project/testing-and-ci/">测试与 CI</a></li>
          <li><a href="project/release-and-governance/">发布与治理</a></li>
        </ul>
      </div>
    </div>
  </div>
  <div class="hr-footer-horizon" data-hr-footer-horizon style="--fx: 520px; --fy: 90px; --fnx: 0; --fny: 0">
    <div class="hr-container hr-footer-wm-meta">
      <span data-hr-footer-coord>VIEWPORT · 1440 × 900 · DPR 2.0</span>
      <span>HTMLRENDER · ARCLET ENTARI</span>
    </div>
    <div class="hr-footer-wm-stage" aria-hidden="true">
      <svg class="hr-footer-wm-layer is-depth" viewBox="0 0 1200 180" preserveAspectRatio="xMidYMid meet" role="presentation">
        <text x="50%" y="76%" text-anchor="middle">HTMLRENDER</text>
      </svg>
      <svg class="hr-footer-wm-layer is-base" viewBox="0 0 1200 180" preserveAspectRatio="xMidYMid meet" role="presentation">
        <text x="50%" y="76%" text-anchor="middle">HTMLRENDER</text>
      </svg>
      <svg class="hr-footer-wm-layer is-glow" viewBox="0 0 1200 180" preserveAspectRatio="xMidYMid meet" role="presentation">
        <text x="50%" y="76%" text-anchor="middle">HTMLRENDER</text>
      </svg>
    </div>
  </div>
  <div class="hr-container hr-footer-bottom">
    <span>&copy; 2026 Tacrolimus · Released under the MIT License</span>
    <div class="hr-footer-ext">
      <a href="https://github.com/entanex/entari-plugin-htmlrender">GitHub</a>
      <a href="https://pypi.org/project/entari-plugin-htmlrender/">PyPI</a>
      <a href="https://github.com/ArcletProject/Entari">Arclet Entari</a>
    </div>
  </div>
</footer>
</div>
