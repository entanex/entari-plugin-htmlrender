---
title: 示例与渲染结果
description: 查看五个示例的实际输出，按任务找到对应的 Python 入口、配置和原图
icon: lucide/images
---

# 示例与渲染结果

以下 15 份输出来自仓库中的 [5 个示例项目](https://github.com/entanex/entari-plugin-htmlrender/tree/main/examples)。点击图片可放大查看。每节的源码链接都指向对应的示例目录，里面包含配置、调用代码和原始输出。

## Jinja2 模板与纯文本

[template_render 源码](https://github.com/entanex/entari-plugin-htmlrender/tree/main/examples/template_render) · [模板与资源指南](templates-and-resources.md)

=== "个人资料卡"

    `render_profile(service, "Ada Lovelace")` 将用户名、等级和统计数据传入 Jinja2 模板。Takumi 在 440 像素宽的画布上按内容计算高度。

    ![Ada Lovelace 的等级和个人统计卡片](../assets/examples/template-profile.png)

=== "纯文本"

    `render_plain_text(service, "Hello, Entari!\nYour profile is ready.")` 保留换行。原图是透明背景的黑字，这里用白底展示。

    <div style="background:#fff;padding:12px;border-radius:8px">
      <img src="../assets/examples/text.png" alt="两行纯文本，Hello, Entari! 和 Your profile is ready.">
    </div>

## Takumi SVG 与本地公式 { #takumi }

[takumi_capability 源码](https://github.com/entanex/entari-plugin-htmlrender/tree/main/examples/takumi_capability) · [引擎专属能力](browser-and-capabilities.md)

`render_takumi_card(takumi, "Hello, Takumi!")` 在会话内调用 `render_svg_html()`。返回值是 SVG 字符串，可以直接保存为矢量文件。

![深色背景和紫色边框的 Takumi SVG 卡片](../assets/examples/card.svg)

[`render_equation()`](takumi.md#math) 用本地 MathJax 排版积分公式，在同一张位图上分别导出 [PNG](../assets/examples/equation.png) 和 [JPEG](../assets/examples/equation.jpg)。

![Takumi 本地公式渲染](../assets/examples/equation.png)

## 远程 Playwright

[remote_browser 源码](https://github.com/entanex/entari-plugin-htmlrender/tree/main/examples/remote_browser) · [远程浏览器配置](../configuration/playwright.md)

两张图通过 CDP 连接本机独立运行的无头 Chrome 生成。页面截图保留了生成时的文档版本。

=== "网页截图"

    `screenshot_url(playwright, url, full_page=False)` 只截取文档首页的首屏，视口为 1280 × 800。

    ![文档首页的浏览器截图](../assets/examples/homepage.png)

=== "Markdown 表格"

    `render_remote_markdown(renderer, markdown)` 使用通用渲染接口，在浏览器中排版中文、表格、行内代码和引用。

    ![带有调用入口和输出格式的中文表格](../assets/examples/markdown.png)

## Pillow 与 Skia 绘图

[graphics_render 源码](https://github.com/entanex/entari-plugin-htmlrender/tree/main/examples/graphics_render) · [Python 绘图指南](python-drawing.md)

七张图均为 640 × 360 的 PNG。固定场景共用一份绘制指令，其他示例通过配置名称调用 Python 函数。

=== "固定场景"

    | Pillow | Skia |
    | --- | --- |
    | ![Pillow 矩形场景](../assets/examples/scene-pillow.png) | ![Skia 矩形场景](../assets/examples/scene-skia.png) |

=== "单文件绘图"

    | `pillow-card` | `skia-profile` |
    | --- | --- |
    | ![Pillow 个人卡片](../assets/examples/pillow-card.png) | ![Skia 个人卡片](../assets/examples/skia-profile.png) |

=== "共享样式"

    | `profile` | `badge` |
    | --- | --- |
    | ![共享调色板的资料卡](../assets/examples/drawing-profile.png) | ![共享调色板的徽章](../assets/examples/badge.png) |

=== "包入口"

    `card` 直接从 `package_card/__init__.py` 加载绘图函数。

    ![Python 包入口绘制的问候语](../assets/examples/card.png)

## 自定义 Echo Provider

[echo-provider 源码](https://github.com/entanex/entari-plugin-htmlrender/tree/main/examples/echo-provider) · [开发自定义 Provider](../reference/custom-provider.md)

<img src="../assets/examples/echo.png" width="80" height="80" alt="紫色色块">

Echo 用一个像素验证插件是否成功加载自定义后端。将 `provider_config.color` 设为 `#663399` 后，任何 HTML 输入都会得到同一张 1 × 1 PNG。上方按 80 × 80 显示。
