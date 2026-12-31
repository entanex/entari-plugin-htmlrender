"""Lease the managed Takumi API for provider-specific rendering."""

from __future__ import annotations

from html import escape
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from entari_plugin_htmlrender.capabilities import TakumiCapability

CARD_STYLE = """
html, body { margin: 0; height: 100%; background: #111827; }
body { display: flex; flex-direction: column; justify-content: center; color: #f9fafb; }
.card { margin: 24px; padding: 28px; border: 2px solid #8b5cf6; }
.title { font-size: 32px; font-weight: 700; }
.subtitle { margin-top: 12px; color: #c4b5fd; font-size: 18px; }
"""


async def render_takumi_card(takumi: TakumiCapability, title: str) -> str:
    html = (
        '<html><body><div class="card">'
        f'<div class="title">{escape(title)}</div>'
        '<div class="subtitle">Rendered through a managed capability lease</div>'
        "</div></body></html>"
    )
    async with takumi.lease_session() as session:
        return await session.render_svg_html(
            html,
            stylesheets=(CARD_STYLE,),
            width=640,
            height=240,
        )


async def render_equation(takumi: TakumiCapability) -> tuple[bytes, bytes]:
    """Typeset TeX locally and encode one painted bitmap twice (takumi-math)."""
    from takumi_py import Document, LayoutOptions  # noqa: PLC0415
    from takumi_py.math import MathOptions  # noqa: PLC0415

    async with takumi.lease_api() as api:
        equation = await api.typeset_math(
            r"\int_0^1 x^2\,dx = \frac{1}{3}",
            options=MathOptions(display=True, font_size_px=36),
        )
        document = Document.from_node(
            {
                "type": "container",
                "style": {
                    "width": "100%",
                    "height": "100%",
                    "backgroundColor": "#111827",
                    "color": "#f9fafb",
                    "display": "flex",
                    "alignItems": "center",
                    "justifyContent": "center",
                },
                "children": [equation.to_fragment()],
            }
        )
        bitmap = await api.rasterize(
            document, layout=LayoutOptions(width=480, height=160), scale=2
        )
        return await api.encode(bitmap), await api.encode(bitmap, "jpeg", quality=90)
