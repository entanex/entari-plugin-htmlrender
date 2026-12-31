"""Public, model-safe error types for LLM drawing tools."""

from __future__ import annotations

from typing import Literal, TypeAlias

ToolErrorCode: TypeAlias = Literal[
    "invalid_arguments",
    "layout_overflow",
    "budget_exceeded",
    "asset_unavailable",
    "tool_unavailable",
    "render_failed",
]

_MAX_PATH_LEN = 160
_MAX_MESSAGE_LEN = 240


def clamp_path(path: str) -> str:
    return path[:_MAX_PATH_LEN]


def clamp_message(message: str) -> str:
    clean = " ".join(message.split())
    if not clean:
        return "绘图工具调用失败。"
    if len(clean) <= _MAX_MESSAGE_LEN:
        return clean
    return clean[: _MAX_MESSAGE_LEN - 1].rstrip() + "…"


class DrawingToolError(Exception):
    """Structured error safe to return directly to an LLM caller."""

    def __init__(
        self,
        code: ToolErrorCode,
        message: str,
        *,
        path: str = "",
        retryable: bool = True,
    ) -> None:
        self.code: ToolErrorCode = code
        self.path: str = clamp_path(path)
        self.message: str = clamp_message(message)
        self.retryable: bool = retryable
        super().__init__(self.message)


def invalid_arguments(
    message: str, *, path: str = "", retryable: bool = True
) -> DrawingToolError:
    return DrawingToolError(
        "invalid_arguments", message, path=path, retryable=retryable
    )


def layout_overflow(
    message: str, *, path: str = "", retryable: bool = True
) -> DrawingToolError:
    return DrawingToolError("layout_overflow", message, path=path, retryable=retryable)


def budget_exceeded(
    message: str, *, path: str = "", retryable: bool = True
) -> DrawingToolError:
    return DrawingToolError("budget_exceeded", message, path=path, retryable=retryable)


def asset_unavailable(
    message: str, *, path: str = "", retryable: bool = False
) -> DrawingToolError:
    return DrawingToolError(
        "asset_unavailable", message, path=path, retryable=retryable
    )


def tool_unavailable(
    message: str, *, path: str = "", retryable: bool = False
) -> DrawingToolError:
    return DrawingToolError("tool_unavailable", message, path=path, retryable=retryable)


def render_failed(
    message: str = "渲染执行失败，请稍后重试或简化绘图内容。",
    *,
    path: str = "",
    retryable: bool = False,
) -> DrawingToolError:
    return DrawingToolError("render_failed", message, path=path, retryable=retryable)


__all__ = [
    "DrawingToolError",
    "ToolErrorCode",
    "asset_unavailable",
    "budget_exceeded",
    "clamp_message",
    "clamp_path",
    "invalid_arguments",
    "layout_overflow",
    "render_failed",
    "tool_unavailable",
]
