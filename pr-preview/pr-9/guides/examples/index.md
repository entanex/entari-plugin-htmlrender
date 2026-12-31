# 示例与渲染结果

以下 15 份输出来自仓库中的 [5 个示例项目](<https://github.com/entanex/entari-plugin-htmlrender/tree/main/examples>)。点击图片可放大查看。每节的源码链接都指向对应的示例目录，里面包含配置、调用代码和原始输出。

## Jinja2 模板与纯文本

[template\_render 源码](<https://github.com/entanex/entari-plugin-htmlrender/tree/main/examples/template_render>) · [模板与资源指南](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/templates-and-resources/index.md>)

`render_profile(service, "Ada Lovelace")` 将用户名、等级和统计数据传入 Jinja2 模板。Takumi 在 440 像素宽的画布上按内容计算高度。

[![Ada Lovelace 的等级和个人统计卡片](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/template-profile.png>)](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/template-profile.png>)

`render_plain_text(service, "Hello, Entari!\nYour profile is ready.")` 保留换行。原图是透明背景的黑字，这里用白底展示。

[![两行纯文本，Hello, Entari! 和 Your profile is ready.](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/text.png>)](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/text.png>)

## Takumi SVG 与本地公式

[takumi\_capability 源码](<https://github.com/entanex/entari-plugin-htmlrender/tree/main/examples/takumi_capability>) · [引擎专属能力](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/browser-and-capabilities/index.md>)

`render_takumi_card(takumi, "Hello, Takumi!")` 在会话内调用 `render_svg_html()`。返回值是 SVG 字符串，可以直接保存为矢量文件。

[![深色背景和紫色边框的 Takumi SVG 卡片](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/card.svg>)](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/card.svg>)

[`render_equation()`](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/takumi/index.md#math>) 用本地 MathJax 排版积分公式，在同一张位图上分别导出 [PNG](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/equation.png>) 和 [JPEG](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/equation.jpg>)。

[![Takumi 本地公式渲染](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/equation.png>)](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/equation.png>)

## 远程 Playwright

[remote\_browser 源码](<https://github.com/entanex/entari-plugin-htmlrender/tree/main/examples/remote_browser>) · [远程浏览器配置](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/configuration/playwright/index.md>)

两张图通过 CDP 连接本机独立运行的无头 Chrome 生成。页面截图保留了生成时的文档版本。

`screenshot_url(playwright, url, full_page=False)` 只截取文档首页的首屏，视口为 1280 × 800。

[![文档首页的浏览器截图](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/homepage.png>)](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/homepage.png>)

`render_remote_markdown(renderer, markdown)` 使用通用渲染接口，在浏览器中排版中文、表格、行内代码和引用。

[![带有调用入口和输出格式的中文表格](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/markdown.png>)](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/markdown.png>)

## Pillow 与 Skia 绘图

[graphics\_render 源码](<https://github.com/entanex/entari-plugin-htmlrender/tree/main/examples/graphics_render>) · [Python 绘图指南](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/python-drawing/index.md>)

七张图均为 640 × 360 的 PNG。固定场景共用一份绘制指令，其他示例通过配置名称调用 Python 函数。

| Pillow | Skia |
| --- | --- |
| [![Pillow 矩形场景](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/scene-pillow.png>)](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/scene-pillow.png>) | [![Skia 矩形场景](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/scene-skia.png>)](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/scene-skia.png>) |

| `pillow-card` | `skia-profile` |
| --- | --- |
| [![Pillow 个人卡片](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/pillow-card.png>)](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/pillow-card.png>) | [![Skia 个人卡片](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/skia-profile.png>)](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/skia-profile.png>) |

| `profile` | `badge` |
| --- | --- |
| [![共享调色板的资料卡](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/drawing-profile.png>)](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/drawing-profile.png>) | [![共享调色板的徽章](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/badge.png>)](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/badge.png>) |

`card` 直接从 `package_card/__init__.py` 加载绘图函数。

[![Python 包入口绘制的问候语](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/card.png>)](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/card.png>)

## 自定义 Echo Provider

[echo-provider 源码](<https://github.com/entanex/entari-plugin-htmlrender/tree/main/examples/echo-provider>) · [开发自定义 Provider](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/reference/custom-provider/index.md>)

[![紫色色块](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/echo.png>)](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/echo.png>)

Echo 用一个像素验证插件是否成功加载自定义后端。将 `provider_config.color` 设为 `#663399` 后，任何 HTML 输入都会得到同一张 1 × 1 PNG。上方按 80 × 80 显示。
