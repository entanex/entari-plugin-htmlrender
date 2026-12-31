# Takumi 文档、位图与公式

从插件 0.2.1 开始，`lease_api()` 提供 `takumi-py 0.5` 的文档接口。若只需从 HTML、Markdown 或模板生成一张图片，可继续使用 [HtmlRenderer](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/rendering/index.md>)。当同一份内容要输出多个格式，或想先检查排版需要的资源时，可以使用以下接口。

## 一次绘制，导出两种格式

```python
from takumi_py import Document, LayoutOptions
from entari_plugin_htmlrender.capabilities import TakumiCapability

async def export_card(takumi: TakumiCapability) -> tuple[bytes, bytes]:
    source = Document.from_html(
        '<div class="card">Hello, Entari!</div>',
        stylesheets=[".card { width:100%; height:100%; padding:24px; " "background:#111827; color:white; font-size:32px }"],
    )
    layout = LayoutOptions(width=480, height=160)
    async with takumi.lease_api() as api:
        doc = await api.compile_document(source)
        image = await api.rasterize(doc, layout=layout, scale=2)
        png = await api.encode(image)
        jpeg = await api.encode(image, "jpeg", quality=90)
        return png, jpeg
```

`layout` 使用 CSS 像素。上例的 `image.size` 为 `(960, 320)`，两次编码复用同一位图。自动高度时也能直接读取 `image.height`。需要原始像素时，`image.tobytes()` 返回直通 Alpha 的 RGBA8 字节，`image.stride` 为每行字节数。

| 任务 | 调用方式 | 返回值 |
| --- | --- | --- |
| 布局测量 | `await api.measure(doc, layout=layout)` | CSS 像素尺寸与布局树 |
| 直接输出 | `await api.render(doc, layout=layout, output=output)` | 编码后的字节 |
| 保留位图 | `await api.rasterize(doc, layout=layout, scale=2)` | `RasterImage` |
| 矢量输出 | `await api.render_svg(doc, layout=layout)` | SVG 字符串 |
| 资源探测 | `await api.needs(doc, layout=layout, scale=2)` | `RenderNeeds` |

`output` 使用 `takumi_py.RasterOptions(format="png", scale=2)`。插件通用的 `entari_plugin_htmlrender.RasterOptions` 则使用 `device_pixel_ratio`。测量和 SVG 不乘以光栅输出倍率。

> [!NOTE]
>
> **两种编译结果**
>
> `api.compile_document()` 返回上游 `CompiledDocument`，可跨渲染器复用。上表接口也可以直接接收未编译的 `Document`。旧接口 `api.compile_html()` 返回插件的 `TakumiCompiledDocument`，仍需在原租约中交给 `render_compiled()` 等方法。不要混用两者，也不要在租约结束后继续调用 `api`。

## 深色 CSS 和自定义表情

可以在 `provider_config.color_scheme` 设置默认的 `light` 或 `dark`。该选项影响 CSS 的 `prefers-color-scheme` 媒体查询。内置 Markdown 配色单独由 [html.markdown\_theme](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/rendering/index.md#markdown-theme>) 控制。

```python
from entari_plugin_htmlrender.capabilities import TakumiCapability

async def render_icon(takumi: TakumiCapability, icon: bytes) -> bytes:
    css = """
    .card { padding:24px; background:white; color:#111827 }
    @media (prefers-color-scheme: dark) {
        .card { background:#111827; color:white }
    }
    """
    async with takumi.lease_session() as session:
        return await session.render_html(
            '<div class="card">👩‍💻 Developer</div>',
            stylesheets=[css],
            color_scheme="dark",
            images=[("developer", icon)],
            grapheme_images={"👩‍💻": "developer"},
            width=400,
            height=None,
        )
```

表情映射的键可以是多个码点组成的完整字素簇，值必须与图片源标识一致。新文档接口可用 `Document.from_html(..., resources=[("developer", icon)])` 携带资源，在 `LayoutOptions` 中传入相同的映射和颜色偏好。省略 `layout` 时，插件使用配置中的默认语言、字体族和 CSS 配色。显式传入时以该对象为准。

## 图片、字体与缓存

`Document.from_html()`、`Document.from_node()` 和上游模板转换函数 `render_template_to_document()` 生成的文档可以带有 `ResourceSet` 和 `Fragment`。资源由调用方提供。Takumi 不会自动访问网络或读取文件。外部资源请通过 [ResourceAccess](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/configuration/resources-and-security/index.md>) 按项目策略获取。

1. 调用 `await api.needs(doc, layout=layout)`。结果会考虑媒体查询和隐藏元素。`images` 包括已提供的图片，`font_files` 列出待加载的 CSS 字体源。
2. 对于原生文档的 `@font-face`，用 `await api.load_font_file(url, data)` 提供字体字节。若某个源不可用，可通过 `LayoutOptions(failed_font_files=(url,))` 在本次布局尝试后续来源。
3. 已加载的字体属于共享渲染器。确认其他调用不再使用时，用 `await api.forget_font_file(url)` 释放。

`await api.cache_stats()` 返回原生缓存的 `memory`、`images` 和 `glyphs` 统计。插件层 HTML 与 CSS 编译缓存单独通过 `api.compiled_cache_stats` 查看。

## 无浏览器的 TeX 公式

```bash
uv add "entari-plugin-htmlrender[takumi-math]>=0.2.1"
```

`takumi-math` 包含 Takumi 和本地 MathJax 所需的 MiniRacer。基础的 `[takumi]` 无需安装公式运行时。公式引擎在第一次调用时启动，随插件运行时关闭。

```python
from takumi_py import Document, LayoutOptions
from takumi_py.math import MathOptions
from entari_plugin_htmlrender.capabilities import TakumiCapability

async def render_formula(takumi: TakumiCapability) -> bytes:
    async with takumi.lease_api() as api:
        formula = await api.typeset_math(
            r"\int_0^1 x^2\,dx = \frac{1}{3}",
            options=MathOptions(display=True, font_size_px=36),
        )
        doc = Document.from_node(
            {
                "type": "container",
                "style": {
                    "width": "100%",
                    "height": "100%",
                    "display": "flex",
                    "alignItems": "center",
                    "justifyContent": "center",
                    "backgroundColor": "#111827",
                    "color": "#f9fafb",
                },
                "children": [formula.to_fragment()],
            }
        )
        bitmap = await api.rasterize(doc, layout=LayoutOptions(width=480, height=160), scale=2)
        return await api.encode(bitmap)
```

[![在深色画布上渲染的积分公式](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/equation.png>)](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/assets/examples/equation.png>)

传入不含美元符号的 TeX 源码。`formula.to_fragment()` 让公式继承周围的颜色。也可以用 `formula.to_html()` 配合 `formula.to_image_resource()` 嵌入 HTML。

此入口只排版显式传入的公式。普通 `rasterize_markdown()` 中的数学表达式仍由 KaTeX 脚本处理，需要 Playwright。参见[完整示例和两种输出](<https://entanex.github.io/entari-plugin-htmlrender/pr-preview/pr-9/guides/examples/index.md#takumi>)。
