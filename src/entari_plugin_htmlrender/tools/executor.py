"""Execution engine and router for built-in LLM drawing tools."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, final

import anyio

from entari_plugin_htmlrender._logging import logger
from entari_plugin_htmlrender.errors import RuntimeUnavailableError
from entari_plugin_htmlrender.graphics.layout import LayoutOverflow
from entari_plugin_htmlrender.graphics.models import RasterEncodeOptions
from entari_plugin_htmlrender.rendering.observers import (
    NoopOperationObserver,
    observe_operation,
)

from .budget import DrawingToolBudget, SessionBudgetTracker
from .context import ASSET_ID_PATTERN
from .contracts import (
    ALL_BUILTIN_TOOL_NAMES,
    DrawingToolContext,
    ToolDefinition,
    ToolInvocationResult,
    ToolResultError,
    ToolResultSuccess,
)
from .errors import (
    DrawingToolError,
    budget_exceeded,
    invalid_arguments,
    layout_overflow,
    render_failed,
    tool_unavailable,
)
from .registry import BUILTIN_TOOLS

if TYPE_CHECKING:
    from collections.abc import Mapping

    from entari_plugin_htmlrender.graphics.models import GraphicsBackendName
    from entari_plugin_htmlrender.graphics.primitives import VectorSceneBackend
    from entari_plugin_htmlrender.rendering.admission import OperationAdmissionGate
    from entari_plugin_htmlrender.rendering.ports import OperationObserver

    from .policy import DrawingToolPolicy


class _RedactedToolFailure(Exception):
    """Internal sentinel carrying only a low-cardinality error code for telemetry."""

    def __init__(self, code: str) -> None:
        self.telemetry_error_code = code
        super().__init__(code)


def _error_result(err: DrawingToolError) -> ToolInvocationResult:
    return ToolInvocationResult(
        payload=ToolResultError(
            code=err.code,
            path=err.path,
            message=err.message,
            retryable=err.retryable,
        ),
        image=None,
        alt=None,
    )


def _select_backend(
    backends: Mapping[GraphicsBackendName, VectorSceneBackend],
    preferred: GraphicsBackendName | None,
) -> VectorSceneBackend | None:
    if preferred is not None:
        return backends.get(preferred)
    if "pillow" in backends:
        return backends["pillow"]
    if "skia" in backends:
        return backends["skia"]
    for backend in backends.values():
        return backend
    return None


@final
class DefaultDrawingToolSet:
    """Policy- and budget-enforced executor for built-in LLM drawing tools."""

    def __init__(
        self,
        *,
        backends: Mapping[GraphicsBackendName, VectorSceneBackend],
        policy: DrawingToolPolicy,
        budget: DrawingToolBudget | None = None,
        operation_admission: OperationAdmissionGate | None = None,
        observer: OperationObserver | None = None,
    ) -> None:
        self._backends = dict(backends)
        self._policy = policy
        self._budget = budget or DrawingToolBudget()
        self._operation_admission = operation_admission
        self._observer: OperationObserver = observer or NoopOperationObserver()
        self._tracker = SessionBudgetTracker(
            max_calls_per_turn=self._budget.max_calls_per_turn,
            max_concurrency_per_session=self._budget.max_concurrency_per_session,
        )

    @property
    def policy(self) -> DrawingToolPolicy:
        return self._policy

    @property
    def budget(self) -> DrawingToolBudget:
        return self._budget

    def _active_backend(self) -> VectorSceneBackend | None:
        return _select_backend(self._backends, self._policy.preferred_backend)

    def describe(
        self, context: DrawingToolContext | None = None
    ) -> tuple[ToolDefinition, ...]:
        """Return model-callable tool definitions filtered by policy, backend, and host."""
        if not self._policy.enabled:
            return ()
        if self._active_backend() is None:
            return ()
        if context is not None and not context.supports_attachments:
            return ()

        allow_images = self._policy.allow_input_images and (
            context.supports_input_images if context is not None else True
        )
        host_allowed = (
            set(context.allowed_tools)
            if (context is not None and context.allowed_tools is not None)
            else None
        )
        definitions: list[ToolDefinition] = []
        for name in ALL_BUILTIN_TOOL_NAMES:
            if name not in self._policy.allowed_tools:
                continue
            if host_allowed is not None and name not in host_allowed:
                continue
            definitions.append(
                BUILTIN_TOOLS[name].definition(allow_images=allow_images)
            )
        return tuple(definitions)

    async def invoke(
        self,
        name: str,
        arguments: Mapping[str, object],
        *,
        context: DrawingToolContext,
    ) -> ToolInvocationResult:
        """Validate, lay out, render, and attach one drawing tool invocation."""
        started = time.monotonic()
        pixels = 0
        error_code = "ok"
        safe_tool_name = name if name in BUILTIN_TOOLS else "unknown"
        active_backend = self._active_backend()
        backend_label = (
            active_backend.backend_name if active_backend is not None else "none"
        )
        result: ToolInvocationResult | None = None

        try:
            with observe_operation(
                self._observer,
                f"tools.{safe_tool_name}",
                {
                    "render.backend": backend_label,
                    "tool.name": safe_tool_name,
                },
            ):
                try:
                    result, pixels = await self._invoke_inner(
                        name, arguments, context=context
                    )
                    if isinstance(result.payload, ToolResultError):
                        error_code = result.payload.code
                        raise _RedactedToolFailure(error_code)
                    return result
                except _RedactedToolFailure:
                    raise
                except DrawingToolError as err:
                    error_code = err.code
                    result = _error_result(err)
                    raise _RedactedToolFailure(error_code) from None
                except TimeoutError:
                    error_code = "budget_exceeded"
                    result = _error_result(
                        budget_exceeded(
                            f"绘图执行超时（超过 {self._budget.timeout_seconds:.0f} 秒），请简化图形后重试。",
                            path="",
                            retryable=True,
                        )
                    )
                    raise _RedactedToolFailure(error_code) from None
                except RuntimeUnavailableError:
                    error_code = "tool_unavailable"
                    result = _error_result(
                        tool_unavailable(
                            "绘图服务当前不可用或正在重载，请稍后重试。",
                            path="",
                            retryable=False,
                        )
                    )
                    raise _RedactedToolFailure(error_code) from None
                except Exception:
                    error_code = "render_failed"
                    result = _error_result(render_failed())
                    raise _RedactedToolFailure(error_code) from None
        except _RedactedToolFailure:
            assert result is not None
            return result
        finally:
            elapsed_ms = (time.monotonic() - started) * 1000.0
            logger.info(
                "drawing_tool tool=%s backend=%s elapsed_ms=%.1f pixels=%d status=%s",
                safe_tool_name,
                backend_label,
                elapsed_ms,
                pixels,
                error_code,
            )

    async def _invoke_inner(
        self,
        name: str,
        arguments: Mapping[str, object],
        *,
        context: DrawingToolContext,
    ) -> tuple[ToolInvocationResult, int]:
        if not self._policy.enabled:
            raise tool_unavailable("当前宿主未启用内置绘图工具。")
        if not context.supports_attachments:
            raise tool_unavailable("当前会话不支持图片附件交付，无法使用绘图工具。")
        backend = self._active_backend()
        if backend is None:
            raise tool_unavailable("当前环境缺少可用的图形渲染后端（Pillow 或 Skia）。")

        tool = BUILTIN_TOOLS.get(name)
        if tool is None or not self._policy.allows_tool(name):
            raise tool_unavailable(f"工具 {name!r} 未启用或不受支持。")
        if context.allowed_tools is not None and name not in context.allowed_tools:
            raise tool_unavailable(f"当前会话未授权调用工具 {name!r}。")

        if not isinstance(arguments, dict) and not hasattr(arguments, "items"):
            raise invalid_arguments("工具参数必须为 JSON 对象。", path="")

        # Idempotent replay check before consuming turn quota or attaching again.
        cached = self._tracker.get_cached_call(context.session_id, context.call_id)
        if cached is not None:
            cached_pixels = (
                cached.image.width * cached.image.height
                if cached.image is not None
                else 0
            )
            return cached, cached_pixels

        self._tracker.consume_turn_quota(context.session_id, context.turn_id)

        allow_images = self._policy.allow_input_images and context.supports_input_images

        async def _execute() -> tuple[ToolInvocationResult, int]:
            with anyio.fail_after(self._budget.timeout_seconds):
                async with self._tracker.session_slot(context.session_id):
                    self._budget.check_arguments_size(arguments)
                    try:
                        scene, alt = await tool.builder(
                            arguments,
                            context=context,
                            budget=self._budget,
                            default_theme=self._policy.default_theme,
                            allow_input_images=allow_images,
                            measurer=backend.text_measurer,
                        )
                    except LayoutOverflow as err:
                        raise layout_overflow(err.message, path=err.path) from err

                    self._budget.check_scene_bounds(
                        width=scene.width,
                        height=scene.height,
                        command_count=len(scene.commands),
                    )
                    image = await backend.render_vector_scene(
                        scene,
                        output=RasterEncodeOptions(format="png"),
                    )
                    self._budget.check_output_bytes(image)

                    try:
                        asset_id = await context.attach(image, alt)
                    except Exception as err:
                        raise render_failed(
                            "宿主未能接收生成的图片附件。",
                            retryable=False,
                        ) from err

                    if not isinstance(asset_id, str) or not ASSET_ID_PATTERN.fullmatch(
                        asset_id
                    ):
                        raise render_failed(
                            "宿主返回了无效的附件标识。",
                            retryable=False,
                        )

                    safe_alt = alt[:256] if len(alt) > 256 else alt
                    result = ToolInvocationResult(
                        payload=ToolResultSuccess(
                            asset_id=asset_id,
                            mime_type="image/png",
                            width=image.width,
                            height=image.height,
                            alt=safe_alt,
                        ),
                        image=image,
                        alt=safe_alt,
                    )
                    return result, image.width * image.height

        if self._operation_admission is not None:
            async with self._operation_admission.operation(f"tools.{name}"):
                result, px = await _execute()
        else:
            result, px = await _execute()

        self._tracker.record_call_result(context.session_id, context.call_id, result)
        return result, px


@final
class _UnavailableDrawingToolSet:
    """Fallback toolset when no tools composition was provided."""

    def describe(
        self, context: DrawingToolContext | None = None
    ) -> tuple[ToolDefinition, ...]:
        del context
        return ()

    async def invoke(
        self,
        name: str,
        arguments: Mapping[str, object],
        *,
        context: DrawingToolContext,
    ) -> ToolInvocationResult:
        del name, arguments, context
        return _error_result(tool_unavailable("当前运行时未启用内置绘图工具。"))


__all__ = [
    "DefaultDrawingToolSet",
    "_UnavailableDrawingToolSet",
]
