"""Reference host-side implementation of ``DrawingToolContext``."""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Collection, Mapping

    from entari_plugin_htmlrender.rendering.artifacts import RenderedImage

ASSET_ID_PATTERN = re.compile(r"^asset_[A-Za-z0-9_-]{1,64}$")


@dataclass(slots=True)
class SimpleToolContext:
    """In-memory ``DrawingToolContext`` for host adapters and tests.

    Hosts in production can either subclass/wrap this or implement the
    ``DrawingToolContext`` protocol directly.
    """

    session_id: str
    call_id: str | None = None
    turn_id: str | None = None
    theme: Literal["light", "dark"] | None = None
    allowed_tools: Collection[str] | None = None
    supports_attachments: bool = True
    supports_input_images: bool = True
    input_images: Mapping[str, bytes] = field(default_factory=dict)
    attach_handler: Callable[[RenderedImage, str], Awaitable[str]] | None = None
    resolve_handler: Callable[[str], Awaitable[bytes | None]] | None = None
    attachments: list[tuple[str, RenderedImage, str]] = field(default_factory=list)
    _counter: int = field(default=0, init=False, repr=False)

    async def resolve_image(self, asset_id: str) -> bytes | None:
        if not self.supports_input_images:
            return None
        if self.resolve_handler is not None:
            return await self.resolve_handler(asset_id)
        return self.input_images.get(asset_id)

    async def attach(self, image: RenderedImage, alt: str) -> str:
        if not self.supports_attachments:
            raise RuntimeError("Host context does not support attachments.")
        if self.attach_handler is not None:
            asset_id = await self.attach_handler(image, alt)
            self.attachments.append((asset_id, image, alt))
            return asset_id
        self._counter += 1
        asset_id = f"asset_draw_{self._counter:02d}"
        self.attachments.append((asset_id, image, alt))
        return asset_id


__all__ = ["ASSET_ID_PATTERN", "SimpleToolContext"]
