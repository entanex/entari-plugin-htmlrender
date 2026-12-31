"""Bounded input image attachment resolution for built-in drawing tools."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from entari_plugin_htmlrender.tools.budget import inspect_input_attachment
from entari_plugin_htmlrender.tools.errors import asset_unavailable, budget_exceeded

if TYPE_CHECKING:
    from entari_plugin_htmlrender.tools.budget import DrawingToolBudget
    from entari_plugin_htmlrender.tools.contracts import DrawingToolContext


@dataclass(frozen=True, slots=True)
class ResolvedAttachment:
    asset_id: str
    data: bytes
    width: int
    height: int


async def resolve_attachments(
    requests: list[tuple[str, str]],
    *,
    context: DrawingToolContext,
    budget: DrawingToolBudget,
    allow_input_images: bool,
) -> dict[str, ResolvedAttachment]:
    """Resolve and validate all referenced ``(asset_id, json_pointer_path)`` pairs."""
    if not requests:
        return {}
    if not allow_input_images or not context.supports_input_images:
        raise asset_unavailable(
            "当前会话未开放图片附件引用能力，请移除图片区块或图元后重试。",
            path=requests[0][1],
        )
    if len(requests) > budget.max_input_attachments:
        raise budget_exceeded(
            f"单次调用最多引用 {budget.max_input_attachments} 份图片附件（当前 {len(requests)} 份）。",
            path=requests[budget.max_input_attachments][1],
        )

    resolved: dict[str, ResolvedAttachment] = {}
    total_bytes = 0
    total_pixels = 0

    for asset_id, path in requests:
        if asset_id in resolved:
            continue
        try:
            raw = await context.resolve_image(asset_id)
        except Exception as error:
            raise asset_unavailable(
                f"无法读取附件 {asset_id!r}，请让用户重新提供图片。",
                path=path,
            ) from error
        if not isinstance(raw, bytes) or not raw:
            raise asset_unavailable(
                f"附件 {asset_id!r} 不存在、已过期或无权在当前会话访问，请让用户重新提供。",
                path=path,
            )
        total_bytes += len(raw)
        if total_bytes > budget.max_input_attachment_bytes:
            raise budget_exceeded(
                f"输入图片附件总大小超出上限 ({budget.max_input_attachment_bytes} 字节)。",
                path=path,
            )
        width, height = inspect_input_attachment(raw, path=path)
        total_pixels += width * height
        if total_pixels > budget.max_input_attachment_pixels:
            raise budget_exceeded(
                f"输入图片附件解码总像素数超出上限 ({budget.max_input_attachment_pixels})。",
                path=path,
            )
        resolved[asset_id] = ResolvedAttachment(
            asset_id=asset_id,
            data=raw,
            width=width,
            height=height,
        )

    return resolved


__all__ = ["ResolvedAttachment", "resolve_attachments"]
