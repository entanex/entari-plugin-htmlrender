from __future__ import annotations

from io import BytesIO
from typing import Literal

import pytest

from entari_plugin_htmlrender import RasterOptions, RuntimeUnavailableError
from entari_plugin_htmlrender.adapters.takumi import TakumiConfig
from entari_plugin_htmlrender.adapters.takumi.api import TakumiSessionAdapter
from entari_plugin_htmlrender.adapters.takumi.runtime import create_runtime_state
from entari_plugin_htmlrender.composition import build_runtime_plan
from entari_plugin_htmlrender.config import HtmlRenderConfig
from entari_plugin_htmlrender.errors import ProviderExecutionError
from tests.adapters.takumi.helpers import resource_service


async def test_takumi_native_provider_emits_managed_png() -> None:
    pytest.importorskip("takumi_py")
    state = await create_runtime_state(TakumiConfig(), resources=resource_service())
    try:
        rendered = await TakumiSessionAdapter(state).render_html(
            '<div style="width:32px;height:16px;background:#00f"></div>',
            width=32,
            height=16,
        )
    finally:
        await state.aclose()

    assert rendered.startswith(b"\x89PNG\r\n\x1a\n")


@pytest.mark.parametrize(
    ("theme", "canvas"), [("light", (255, 255, 255)), ("dark", (13, 17, 23))]
)
@pytest.mark.parametrize(
    ("width", "height", "fmt"), [(800, None, "jpeg"), (1200, 600, "png")]
)
async def test_markdown_theme_covers_canvas(
    theme: str,
    canvas: tuple[int, int, int],
    width: int,
    height: int | None,
    fmt: Literal["jpeg", "png"],
) -> None:
    pytest.importorskip("takumi_py")
    image = pytest.importorskip("PIL.Image")
    config = HtmlRenderConfig.model_validate(
        {"provider": "takumi", "html": {"markdown_theme": theme}}
    )
    runtime = build_runtime_plan(config).build_runtime()
    try:
        rendered = await runtime.renderer.rasterize_markdown(
            "# Title\n\nHello\n\n```python\nprint(42)\n```",
            raster=RasterOptions(width=width, height=height, format=fmt),
        )
    finally:
        await runtime.aclose()

    with image.open(BytesIO(rendered.data)) as source:
        pixels = source.convert("RGBA")
    for x in (0, pixels.width // 2, pixels.width - 1):
        for y in (0, pixels.height - 1):
            assert pixels.getpixel((x, y)) == pytest.approx((*canvas, 255), abs=2)


async def test_document_raster_scale_encoding_and_lease() -> None:
    tk = pytest.importorskip("takumi_py")
    runtime = build_runtime_plan(
        HtmlRenderConfig.model_validate({"provider": "takumi"})
    ).build_runtime()
    try:
        async with runtime.capabilities.takumi.lease_api() as api:
            source = tk.Document.from_html(
                '<div style="width:32px;height:16px;background:red"></div>'
            )
            compiled = await api.compile_document(source)
            layout = tk.LayoutOptions(width=32, height=16)
            measured = await api.measure(compiled, layout=layout)
            assert (measured.width, measured.height) == (32, 16)
            assert "<svg" in await api.render_svg(source, layout=layout)
            bitmap = await api.rasterize(compiled, layout=layout, scale=2)
            assert bitmap.size == (64, 32)
            assert bitmap.stride == 256
            assert len(bitmap.tobytes()) == 64 * 32 * 4
            png = await api.encode(bitmap)
            assert png == await api.render(
                source, layout=layout, output=tk.RasterOptions(scale=2)
            )
            assert (await api.encode(bitmap, "jpeg", quality=85)).startswith(
                b"\xff\xd8"
            )
            assert {"memory", "images", "glyphs"} <= (await api.cache_stats()).keys()
        with pytest.raises(RuntimeUnavailableError):
            await api.cache_stats()
    finally:
        await runtime.aclose()


async def test_document_needs_and_font_fallback() -> None:
    tk = pytest.importorskip("takumi_py")
    runtime = build_runtime_plan(
        HtmlRenderConfig.model_validate({"provider": "takumi"})
    ).build_runtime()
    try:
        async with runtime.capabilities.takumi.lease_api() as api:
            doc = tk.Document.from_html(
                '<div style="font-family:Article">Hello<img src="logo"><img style="display:none" src="hidden"></div>',
                stylesheets=[
                    "@font-face {font-family:Article;src:url(first.woff2),url(second.woff2)}"
                ],
            )
            pending = await api.needs(doc)
            assert pending.images == ("logo",)
            assert pending.font_files == ("first.woff2",)
            fallback = await api.needs(
                doc, layout=tk.LayoutOptions(failed_font_files=pending.font_files)
            )
            assert fallback.font_files == ("second.woff2",)
            assert not await api.forget_font_file("first.woff2")
            with pytest.raises(ProviderExecutionError):
                await api.load_font_file("first.woff2", b"invalid font")
    finally:
        await runtime.aclose()


async def test_managed_color_scheme_and_grapheme_images() -> None:
    tk = pytest.importorskip("takumi_py")
    config = HtmlRenderConfig.model_validate(
        {"provider": "takumi", "provider_config": {"color_scheme": "dark"}}
    )
    runtime = build_runtime_plan(config).build_runtime()
    html = '<div class="box"></div>'
    css = ".box {width:10px;height:10px;background:red} @media (prefers-color-scheme:dark) {.box {background:blue}}"
    icon = b'<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><rect width="8" height="8" fill="red"/></svg>'
    emoji = "<div>👩‍💻</div>"
    replacements = {"👩‍💻": "icon"}
    red = bytes((255, 0, 0, 255))
    blue = bytes((0, 0, 255, 255))
    try:
        async with runtime.capabilities.takumi.lease_session() as session:
            dark = await session.render_html(
                html, stylesheets=(css,), width=10, height=10, format="raw"
            )
            light = await session.render_html(
                html,
                stylesheets=(css,),
                width=10,
                height=10,
                format="raw",
                color_scheme="light",
            )
            assert blue in dark and red in light
            result = await session.render_html(
                emoji,
                images=[("icon", icon)],
                grapheme_images=replacements,
                width=48,
                height=32,
                format="raw",
            )
            assert result.count(red) > 50
        async with runtime.capabilities.takumi.lease_api() as api:
            doc = tk.Document.from_html(html, stylesheets=[css])
            assert blue in (await api.rasterize(doc)).tobytes()
            compiled = await api.compile_html(emoji, images=[("icon", icon)])
            result = await api.render_compiled(
                compiled,
                grapheme_images=replacements,
                width=48,
                height=32,
                format="raw",
            )
            assert result.count(red) > 50
    finally:
        await runtime.aclose()


async def test_math_fragment_renders_without_a_browser() -> None:
    tk = pytest.importorskip("takumi_py")
    pytest.importorskip("py_mini_racer")
    runtime = build_runtime_plan(
        HtmlRenderConfig.model_validate({"provider": "takumi"})
    ).build_runtime()
    try:
        async with runtime.capabilities.takumi.lease_api() as api:
            formula = await api.typeset_math(r"E=mc^2")
            assert formula.data == (await api.typeset_math(r"E=mc^2")).data
            document = tk.Document.from_node(
                {"type": "container", "children": [formula.to_fragment()]}
            )
            bitmap = await api.rasterize(document, layout=tk.LayoutOptions(width=200))
            assert bitmap.height > 0 and any(bitmap.tobytes()[3::4])
    finally:
        await runtime.aclose()
