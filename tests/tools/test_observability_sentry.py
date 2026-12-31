"""Sentry & Prometheus observability and default-on redaction tests for drawing tools."""

from __future__ import annotations

from contextlib import nullcontext
from typing import TYPE_CHECKING, Any

import anyio
import pytest

from entari_plugin_htmlrender.adapters import observability as telemetry
from entari_plugin_htmlrender.adapters.observability import redact_sensitive_text
from entari_plugin_htmlrender.composition import build_runtime_plan
from entari_plugin_htmlrender.config import (
    DrawingToolsSettings,
    GraphicsSettings,
    HtmlRenderConfig,
    ObservabilitySettings,
)
from entari_plugin_htmlrender.errors import ProviderExecutionError
from entari_plugin_htmlrender.tools import SimpleToolContext

if TYPE_CHECKING:
    from pytest_mock import MockerFixture

    from entari_plugin_htmlrender.rendering.artifacts import RenderedImage


class _FakeSpan:
    def __init__(self) -> None:
        self.attributes: dict[str, object] = {}
        self.statuses: list[str] = []

    def set_attribute(self, key: str, value: object) -> None:
        self.attributes[key] = value

    def set_status(self, status: str) -> None:
        self.statuses.append(status)


def _install_fake_sentry(
    mocker: MockerFixture,
) -> tuple[list[tuple[str, str, dict[str, str], _FakeSpan]], list[tuple[Any, ...]]]:
    traces: list[tuple[str, str, dict[str, str], _FakeSpan]] = []
    metrics: list[tuple[Any, ...]] = []

    def fake_start_trace(op: str, name: str, attrs: dict[str, str] | None) -> object:
        span = _FakeSpan()
        traces.append((op, name, dict(attrs or {}), span))
        return nullcontext(span)

    def fake_record_metrics(
        op: str, backend: str, status: str, duration: float
    ) -> None:
        metrics.append((op, backend, status, duration))

    mocker.patch.object(telemetry, "start_trace", side_effect=fake_start_trace)
    mocker.patch.object(
        telemetry, "record_sentry_metrics", side_effect=fake_record_metrics
    )
    return traces, metrics


def _build_sentry_runtime(
    *,
    tools_enabled: bool = True,
    timeout_seconds: float = 10.0,
    max_text_chars: int = 4096,
):
    config = HtmlRenderConfig(
        graphics=GraphicsSettings(backend="pillow"),
        tools=DrawingToolsSettings(
            enabled=tools_enabled,
            backend="pillow",
            timeout_seconds=timeout_seconds,
            max_text_chars=max_text_chars,
        ),
        observability=ObservabilitySettings(sentry=True),
    )
    return build_runtime_plan(config).build_runtime()


def test_observability_redaction_is_enabled_by_default() -> None:
    settings = ObservabilitySettings()
    assert settings.redact_sensitive_data is True

    raw = (
        "Failed for alice@example.com with Bearer sk-secret-12345 "
        "token=abc999 at https://user:pass@api.example.com/img?sig=xyz "
        "and /Users/alice/private/key.pem"
    )
    redacted = redact_sensitive_text(raw)
    assert "alice@example.com" not in redacted
    assert "sk-secret-12345" not in redacted
    assert "abc999" not in redacted
    assert "user:pass" not in redacted
    assert "sig=xyz" not in redacted
    assert "/Users/alice/private/key.pem" not in redacted
    assert "[REDACTED" in redacted


@pytest.mark.anyio
async def test_sentry_records_redacted_error_message_by_default(
    mocker: MockerFixture,
) -> None:
    traces, _ = _install_fake_sentry(mocker)
    observer = telemetry.TelemetryOperationObserver(sentry=True, prometheus=False)

    with (
        pytest.raises(ProviderExecutionError),
        observer.observe("render.html", {"render.backend": "takumi"}),
    ):
        raise ProviderExecutionError(
            "Failed loading /Users/alice/secret.html?token=supersecret for bob@corp.com",
            provider_id="takumi",
            operation="html_to_image",
        )

    assert len(traces) == 1
    span = traces[0][3]
    err_msg = str(span.attributes["error.message"])
    assert "/Users/alice/secret.html" not in err_msg
    assert "supersecret" not in err_msg
    assert "bob@corp.com" not in err_msg


@pytest.mark.anyio
async def test_drawing_tool_success_and_replay_emit_sentry_spans_and_metrics(
    mocker: MockerFixture,
) -> None:
    traces, metrics = _install_fake_sentry(mocker)
    runtime = _build_sentry_runtime()
    ctx = SimpleToolContext(
        session_id="secret-session-user-999",
        call_id="call-secret-01",
    )
    args = {
        "title": "机密标题 alice@example.com",
        "blocks": [{"kind": "text", "text": "内部数据 token=topsecret"}],
    }

    first = await runtime.tools.invoke("draw_card", args, context=ctx)
    second = await runtime.tools.invoke("draw_card", args, context=ctx)
    assert first.ok and second.ok

    # First call emits tools.draw_card + graphics.pillow.vector; replay emits tools.draw_card only.
    tool_traces = [t for t in traces if t[0] == "tools.draw_card"]
    vector_traces = [t for t in traces if t[0] == "graphics.pillow.vector"]
    assert len(tool_traces) == 2
    assert len(vector_traces) == 1

    # Verify zero PII/arguments/session leakage in any span attribute or metric tag.
    for op, _name, attrs, span in traces:
        blob = f"{op} {attrs} {span.attributes}"
        assert "alice@example.com" not in blob
        assert "topsecret" not in blob
        assert "secret-session-user-999" not in blob
        assert "call-secret-01" not in blob
        assert "机密标题" not in blob

    tool_metrics = [m for m in metrics if m[0] == "tools.draw_card"]
    assert [(m[0], m[1], m[2]) for m in tool_metrics] == [
        ("tools.draw_card", "pillow", "ok"),
        ("tools.draw_card", "pillow", "ok"),
    ]


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("scenario", "tool_name", "arguments", "expected_code", "expected_op"),
    [
        (
            "invalid_arguments",
            "draw_chart",
            {
                "title": "机密销量",
                "kind": "line",
                "labels": ["A", "B", "C"],
                "series": [{"name": "S", "values": [1, 2]}],
            },
            "invalid_arguments",
            "tools.draw_chart",
        ),
        (
            "layout_overflow",
            "draw_canvas",
            {
                "width": 100,
                "height": 100,
                "elements": [
                    {
                        "kind": "rect",
                        "x": 90,
                        "y": 10,
                        "width": 50,
                        "height": 50,
                        "fill": "#FF0000",
                    }
                ],
            },
            "layout_overflow",
            "tools.draw_canvas",
        ),
        (
            "budget_exceeded",
            "draw_card",
            {"title": "超长", "blocks": [{"kind": "text", "text": "x" * 200}]},
            "budget_exceeded",
            "tools.draw_card",
        ),
        (
            "asset_unavailable",
            "draw_card",
            {
                "title": "附件缺失",
                "blocks": [{"kind": "image", "asset_id": "asset_private_12345"}],
            },
            "asset_unavailable",
            "tools.draw_card",
        ),
        (
            "unknown_tool_with_pii",
            "draw_alice@example.com_token=xyz",
            {"title": "x"},
            "tool_unavailable",
            "tools.unknown",
        ),
    ],
)
async def test_drawing_tool_failure_scenarios_emit_redacted_sentry_telemetry(
    mocker: MockerFixture,
    scenario: str,
    tool_name: str,
    arguments: dict[str, Any],
    expected_code: str,
    expected_op: str,
) -> None:
    del scenario
    traces, metrics = _install_fake_sentry(mocker)
    runtime = _build_sentry_runtime(max_text_chars=50)
    ctx = SimpleToolContext(session_id="sess-pii-001")

    res = await runtime.tools.invoke(tool_name, arguments, context=ctx)
    assert not res.ok
    assert res.to_dict()["code"] == expected_code

    tool_traces = [t for t in traces if t[0] == expected_op]
    assert len(tool_traces) == 1
    span = tool_traces[0][3]
    assert span.attributes["render.status"] == "error"
    assert span.attributes["error.code"] == expected_code
    assert "error.message" not in span.attributes

    blob = f"{tool_traces[0][0]} {tool_traces[0][2]} {span.attributes}"
    assert "alice@example.com" not in blob
    assert "token=xyz" not in blob
    assert "asset_private_12345" not in blob
    assert "机密销量" not in blob
    assert "sess-pii-001" not in blob

    tool_metrics = [m for m in metrics if m[0] == expected_op]
    assert len(tool_metrics) == 1
    assert tool_metrics[0][:3] == (expected_op, "pillow", "error")


@pytest.mark.anyio
async def test_attach_failure_and_timeout_emit_redacted_sentry_errors(
    mocker: MockerFixture,
) -> None:
    traces, metrics = _install_fake_sentry(mocker)
    runtime = _build_sentry_runtime(timeout_seconds=0.05)

    async def failing_attach(_image: RenderedImage, _alt: str) -> str:
        raise RuntimeError("upload failed Bearer secret-jwt-999 /Users/bob/file.png")

    ctx_fail = SimpleToolContext(session_id="s-fail", attach_handler=failing_attach)
    res_fail = await runtime.tools.invoke(
        "draw_card",
        {"title": "T", "blocks": [{"kind": "text", "text": "hello"}]},
        context=ctx_fail,
    )
    assert res_fail.to_dict()["code"] == "render_failed"

    async def slow_resolve(_asset_id: str) -> bytes | None:
        await anyio.sleep(0.2)
        return None

    ctx_timeout = SimpleToolContext(
        session_id="s-timeout", resolve_handler=slow_resolve
    )
    res_timeout = await runtime.tools.invoke(
        "draw_card",
        {"title": "T", "blocks": [{"kind": "image", "asset_id": "asset_slow_01"}]},
        context=ctx_timeout,
    )
    assert res_timeout.to_dict()["code"] == "budget_exceeded"

    tool_traces = [t for t in traces if t[0] == "tools.draw_card"]
    assert len(tool_traces) == 2
    assert tool_traces[0][3].attributes["error.code"] == "render_failed"
    assert tool_traces[1][3].attributes["error.code"] == "budget_exceeded"
    for _, _, attrs, span in traces:
        blob = f"{attrs} {span.attributes}"
        assert "secret-jwt-999" not in blob
        assert "/Users/bob/file.png" not in blob
        assert "asset_slow_01" not in blob

    tool_metrics = [m for m in metrics if m[0] == "tools.draw_card"]
    assert [(m[0], m[1], m[2]) for m in tool_metrics] == [
        ("tools.draw_card", "pillow", "error"),
        ("tools.draw_card", "pillow", "error"),
    ]
