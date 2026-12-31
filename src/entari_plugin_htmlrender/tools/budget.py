"""Resource budgets, attachment validation, concurrency, and idempotency."""

from __future__ import annotations

from collections import OrderedDict
from contextlib import asynccontextmanager
from dataclasses import dataclass
import json
from typing import TYPE_CHECKING, final

import anyio

from entari_plugin_htmlrender.rendering.artifacts import RenderedImage

from .errors import asset_unavailable, budget_exceeded, invalid_arguments

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Mapping

    from .contracts import ToolInvocationResult


@dataclass(frozen=True, slots=True)
class DrawingToolBudget:
    """Resource and safety limits for LLM drawing tool invocations."""

    max_argument_bytes: int = 32 * 1024
    max_text_chars: int = 4096
    max_output_pixels: int = 4_194_304
    max_output_bytes: int = 8 * 1024 * 1024
    max_output_width: int = 2048
    max_output_height: int = 4096
    max_elements: int = 128
    max_expanded_commands: int = 4096
    max_input_attachments: int = 4
    max_input_attachment_bytes: int = 8 * 1024 * 1024
    max_input_attachment_pixels: int = 8_000_000
    timeout_seconds: float = 10.0
    max_calls_per_turn: int = 3
    max_concurrency_per_session: int = 1

    def check_arguments_size(self, arguments: Mapping[str, object]) -> None:
        """Ensure serialized JSON arguments fit within byte and text budgets."""
        try:
            encoded = json.dumps(arguments, ensure_ascii=False, allow_nan=False).encode(
                "utf-8"
            )
        except (TypeError, ValueError) as error:
            raise invalid_arguments(
                "参数包含无法序列化为合法 JSON 的值（例如 NaN 或无穷大）。",
                path="",
            ) from error
        if len(encoded) > self.max_argument_bytes:
            raise budget_exceeded(
                f"参数 JSON 大小超出上限 ({self.max_argument_bytes} 字节)，请精简输入内容。",
                path="",
            )
        total_chars = _count_text_chars(arguments)
        if total_chars > self.max_text_chars:
            raise budget_exceeded(
                f"文本总字数 ({total_chars}) 超出上限 ({self.max_text_chars} 字符)，请缩短说明文字。",
                path="",
            )

    def check_scene_bounds(
        self, *, width: int, height: int, command_count: int
    ) -> None:
        if width > self.max_output_width or height > self.max_output_height:
            raise budget_exceeded(
                f"输出尺寸 ({width}×{height}) 超出上限 ({self.max_output_width}×{self.max_output_height})。",
                path="",
            )
        pixels = width * height
        if pixels > self.max_output_pixels:
            raise budget_exceeded(
                f"输出像素数 ({pixels}) 超出上限 ({self.max_output_pixels})，请缩小画布或精简内容。",
                path="",
            )
        if command_count > self.max_expanded_commands:
            raise budget_exceeded(
                f"展开后的绘制图元数 ({command_count}) 超出上限 ({self.max_expanded_commands})，请简化图形。",
                path="",
            )

    def check_output_bytes(self, image: RenderedImage) -> None:
        if len(image.data) > self.max_output_bytes:
            raise budget_exceeded(
                f"输出 PNG 大小 ({len(image.data)} 字节) 超出上限 ({self.max_output_bytes} 字节)。",
                path="",
            )


def _count_text_chars(value: object) -> int:
    if isinstance(value, str):
        return len(value)
    if isinstance(value, dict):
        return sum(_count_text_chars(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return sum(_count_text_chars(v) for v in value)
    return 0


def _is_animated_png(data: bytes) -> bool:
    """Detect APNG by scanning PNG chunks prior to IDAT for an ``acTL`` chunk."""
    offset = 8
    length = len(data)
    while offset + 8 <= length:
        chunk_len = int.from_bytes(data[offset : offset + 4], "big")
        chunk_type = data[offset + 4 : offset + 8]
        if chunk_type == b"acTL":
            return True
        if chunk_type in {b"IDAT", b"IEND"}:
            return False
        offset += 12 + chunk_len
    return False


def inspect_input_attachment(
    data: bytes,
    *,
    path: str,
) -> tuple[int, int]:
    """Validate a single-frame static PNG/JPEG header before allocating pixels."""
    try:
        meta = RenderedImage.from_bytes(data)
    except (TypeError, ValueError) as error:
        raise asset_unavailable(
            "附件不是有效的静态 PNG 或 JPEG 图片，请让用户重新提供。",
            path=path,
        ) from error
    if meta.format == "png" and _is_animated_png(data):
        raise asset_unavailable(
            "不支持动图 PNG (APNG)，请提供单帧静态 PNG 或 JPEG 图片。",
            path=path,
        )
    return meta.width, meta.height


@final
class SessionBudgetTracker:
    """Per-session concurrency guard, per-turn call counter, and call deduplicator."""

    def __init__(
        self,
        *,
        max_calls_per_turn: int = 3,
        max_concurrency_per_session: int = 1,
        max_cached_calls: int = 256,
        max_tracked_turns: int = 512,
    ) -> None:
        self._max_calls_per_turn = max_calls_per_turn
        self._max_concurrency_per_session = max_concurrency_per_session
        self._max_cached_calls = max_cached_calls
        self._max_tracked_turns = max_tracked_turns
        self._semaphores: dict[str, anyio.Semaphore] = {}
        self._turn_counts: OrderedDict[tuple[str, str], int] = OrderedDict()
        self._call_results: OrderedDict[tuple[str, str], ToolInvocationResult] = (
            OrderedDict()
        )
        self._in_flight: dict[tuple[str, str], anyio.Event] = {}

    def _semaphore_for(self, session_id: str) -> anyio.Semaphore:
        sem = self._semaphores.get(session_id)
        if sem is None:
            sem = anyio.Semaphore(self._max_concurrency_per_session)
            self._semaphores[session_id] = sem
        return sem

    def get_cached_call(
        self, session_id: str, call_id: str | None
    ) -> ToolInvocationResult | None:
        if not call_id:
            return None
        key = (session_id, call_id)
        result = self._call_results.get(key)
        if result is not None:
            self._call_results.move_to_end(key)
        return result

    def record_call_result(
        self,
        session_id: str,
        call_id: str | None,
        result: ToolInvocationResult,
    ) -> None:
        if not call_id:
            return
        key = (session_id, call_id)
        self._call_results[key] = result
        self._call_results.move_to_end(key)
        while len(self._call_results) > self._max_cached_calls:
            self._call_results.popitem(last=False)

    def consume_turn_quota(self, session_id: str, turn_id: str | None) -> None:
        if not turn_id:
            return
        key = (session_id, turn_id)
        current = self._turn_counts.get(key, 0)
        if current >= self._max_calls_per_turn:
            raise budget_exceeded(
                f"本轮绘图调用次数已达上限 ({self._max_calls_per_turn} 次)，请停止重试。",
                path="",
                retryable=False,
            )
        self._turn_counts[key] = current + 1
        self._turn_counts.move_to_end(key)
        while len(self._turn_counts) > self._max_tracked_turns:
            self._turn_counts.popitem(last=False)

    @asynccontextmanager
    async def session_slot(self, session_id: str) -> AsyncIterator[None]:
        async with self._semaphore_for(session_id):
            yield


__all__ = [
    "DrawingToolBudget",
    "SessionBudgetTracker",
    "inspect_input_attachment",
]
