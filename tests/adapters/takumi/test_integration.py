from __future__ import annotations

from io import BytesIO
from typing import Literal

import pytest

from entari_plugin_htmlrender import RasterOptions
from entari_plugin_htmlrender.adapters.takumi import TakumiConfig
from entari_plugin_htmlrender.adapters.takumi.api import TakumiSessionAdapter
from entari_plugin_htmlrender.adapters.takumi.runtime import create_runtime_state
from entari_plugin_htmlrender.composition import build_runtime_plan
from entari_plugin_htmlrender.config import HtmlRenderConfig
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
