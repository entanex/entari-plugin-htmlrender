"""Lean policy, security, budget, idempotency, and Entari DI tests."""

from __future__ import annotations

from io import BytesIO
import struct
from typing import TYPE_CHECKING
import zlib

import anyio
from PIL import Image
import pytest

from entari_plugin_htmlrender.composition import build_runtime_plan
from entari_plugin_htmlrender.config import (
    DrawingToolsSettings,
    GraphicsSettings,
    HtmlRenderConfig,
)
from entari_plugin_htmlrender.entari.providers import HtmlRenderContractProviderFactory
from entari_plugin_htmlrender.entari.service import HtmlRenderService
from entari_plugin_htmlrender.tools import DrawingToolSet, SimpleToolContext
from entari_plugin_htmlrender.tools.executor import DefaultDrawingToolSet
from entari_plugin_htmlrender.tools.policy import DrawingToolPolicy

if TYPE_CHECKING:
    from entari_plugin_htmlrender.rendering.artifacts import RenderedImage


def _make_png() -> bytes:
    buf = BytesIO()
    with Image.new("RGBA", (24, 24), (30, 64, 175, 255)) as img:
        img.save(buf, format="PNG")
    return buf.getvalue()


def _make_apng() -> bytes:
    raw = _make_png()
    actl_data = struct.pack(">II", 2, 0)
    actl_crc = zlib.crc32(b"acTL" + actl_data) & 0xFFFFFFFF
    actl = (
        struct.pack(">I", len(actl_data))
        + b"acTL"
        + actl_data
        + struct.pack(">I", actl_crc)
    )
    return raw[:33] + actl + raw[33:]


@pytest.mark.anyio
async def test_gating_disabled_no_backend_and_no_attachments() -> None:
    card = {"title": "T", "blocks": [{"kind": "text", "text": "hi"}]}
    ctx = SimpleToolContext(session_id="s1")

    default_rt = build_runtime_plan(HtmlRenderConfig()).build_runtime()
    assert default_rt.tools.describe() == ()
    assert (await default_rt.tools.invoke("draw_card", card, context=ctx)).to_dict()[
        "code"
    ] == "tool_unavailable"

    no_backend = DefaultDrawingToolSet(
        backends={}, policy=DrawingToolPolicy(enabled=True)
    )
    assert no_backend.describe(ctx) == ()
    assert (await no_backend.invoke("draw_card", card, context=ctx)).to_dict()[
        "code"
    ] == "tool_unavailable"

    enabled_rt = build_runtime_plan(
        HtmlRenderConfig(
            graphics=GraphicsSettings(backend="pillow"),
            tools=DrawingToolsSettings(enabled=True),
        )
    ).build_runtime()
    no_att = SimpleToolContext(session_id="s1", supports_attachments=False)
    assert enabled_rt.tools.describe(no_att) == ()
    assert (await enabled_rt.tools.invoke("draw_card", card, context=no_att)).to_dict()[
        "code"
    ] == "tool_unavailable"


@pytest.mark.anyio
async def test_idempotency_turn_quota_and_session_attachment_isolation() -> None:
    rt = build_runtime_plan(
        HtmlRenderConfig(
            graphics=GraphicsSettings(backend="pillow"),
            tools=DrawingToolsSettings(enabled=True, max_calls_per_turn=1),
        )
    ).build_runtime()
    args = {"title": "图", "blocks": [{"kind": "image", "asset_id": "asset_a_01"}]}

    ctx_a = SimpleToolContext(
        session_id="sess-a",
        call_id="call-1",
        turn_id="turn-1",
        input_images={"asset_a_01": _make_png()},
    )
    first = await rt.tools.invoke("draw_card", args, context=ctx_a)
    replay = await rt.tools.invoke("draw_card", args, context=ctx_a)
    assert first.ok and replay.to_dict() == first.to_dict()
    assert len(ctx_a.attachments) == 1

    # Different call_id in same turn hits per-turn quota
    ctx_a_next = SimpleToolContext(
        session_id="sess-a",
        call_id="call-2",
        turn_id="turn-1",
        input_images={"asset_a_01": _make_png()},
    )
    over = await rt.tools.invoke("draw_card", args, context=ctx_a_next)
    assert over.to_dict()["code"] == "budget_exceeded"
    assert over.to_dict()["retryable"] is False

    # Session B cannot access Session A's asset
    ctx_b = SimpleToolContext(session_id="sess-b", turn_id="turn-1")
    denied = await rt.tools.invoke("draw_card", args, context=ctx_b)
    assert denied.to_dict()["code"] == "asset_unavailable"
    assert denied.to_dict()["path"] == "/blocks/0/asset_id"


@pytest.mark.anyio
async def test_attachment_security_timeout_attach_failure_and_entari_lifecycle() -> (
    None
):
    config = HtmlRenderConfig(
        graphics=GraphicsSettings(backend="pillow"),
        tools=DrawingToolsSettings(
            enabled=True, timeout_seconds=0.05, max_text_chars=60
        ),
    )
    rt = build_runtime_plan(config).build_runtime()
    service = HtmlRenderService(rt, config)
    assert isinstance(service.tools, DrawingToolSet)
    assert DrawingToolSet in HtmlRenderContractProviderFactory.contracts

    # Rejects APNG and corrupt bytes
    ctx_bad = SimpleToolContext(
        session_id="att",
        input_images={"asset_apng_1": _make_apng(), "asset_corrupt_1": b"bad"},
    )
    for aid in ("asset_apng_1", "asset_corrupt_1"):
        res = await service.tools.invoke(
            "draw_card",
            {"title": "T", "blocks": [{"kind": "image", "asset_id": aid}]},
            context=ctx_bad,
        )
        assert res.to_dict()["code"] == "asset_unavailable"

    # Rejects text budget overflow
    over_text = await service.tools.invoke(
        "draw_card",
        {"title": "T", "blocks": [{"kind": "text", "text": "x" * 100}]},
        context=SimpleToolContext(session_id="txt"),
    )
    assert over_text.to_dict()["code"] == "budget_exceeded"

    # Attach failure returns safe render_failed without leaking secrets
    async def fail_attach(_img: RenderedImage, _alt: str) -> str:
        raise RuntimeError("upload error token=xyz")

    att_err = await service.tools.invoke(
        "draw_card",
        {"title": "T", "blocks": [{"kind": "text", "text": "ok"}]},
        context=SimpleToolContext(session_id="af", attach_handler=fail_attach),
    )
    assert att_err.to_dict()["code"] == "render_failed"
    assert "token=xyz" not in att_err.to_dict()["message"]

    # Timeout never invokes attach
    attached = False

    async def slow_resolve(_aid: str) -> bytes | None:
        await anyio.sleep(0.2)
        return _make_png()

    async def track_attach(_img: RenderedImage, _alt: str) -> str:
        nonlocal attached
        attached = True
        return "asset_late_1"

    timed_out = await service.tools.invoke(
        "draw_card",
        {"title": "T", "blocks": [{"kind": "image", "asset_id": "asset_slow_1"}]},
        context=SimpleToolContext(
            session_id="to",
            resolve_handler=slow_resolve,
            attach_handler=track_attach,
        ),
    )
    assert timed_out.to_dict()["code"] == "budget_exceeded"
    assert attached is False

    # Closed runtime rejects further tool calls
    await rt.aclose()
    closed = await service.tools.invoke(
        "draw_card",
        {"title": "T", "blocks": [{"kind": "text", "text": "ok"}]},
        context=SimpleToolContext(session_id="closed"),
    )
    assert closed.to_dict()["code"] == "tool_unavailable"
