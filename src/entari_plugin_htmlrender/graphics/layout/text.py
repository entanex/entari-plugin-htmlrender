"""CJK- and whitespace-aware text wrapping and measurement helpers."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from entari_plugin_htmlrender.graphics.primitives import TextMeasurer


def _is_cjk_or_wide(ch: str) -> bool:
    code = ord(ch)
    return (
        0x2E80 <= code <= 0x9FFF
        or 0xF900 <= code <= 0xFAFF
        or 0xFE30 <= code <= 0xFE4F
        or 0xFF00 <= code <= 0xFFEF
        or 0x20000 <= code <= 0x2FA1F
    )


def _tokenize(line: str) -> list[str]:
    """Split a paragraph into wrappable tokens preserving spaces and CJK breaks."""
    tokens: list[str] = []
    buf: list[str] = []

    def flush() -> None:
        if buf:
            tokens.append("".join(buf))
            buf.clear()

    for ch in line:
        if ch == " ":
            flush()
            tokens.append(" ")
        elif _is_cjk_or_wide(ch):
            flush()
            tokens.append(ch)
        else:
            buf.append(ch)
    flush()
    return tokens


def wrap_text(
    text: str,
    max_width: float,
    measurer: TextMeasurer,
    *,
    size: int,
    bold: bool = False,
    monospace: bool = False,
    preserve_indent: bool = False,
) -> tuple[str, ...]:
    """Wrap text into lines that fit within ``max_width`` physical pixels."""
    if max_width <= 0:
        return (text,) if text else ("",)

    paragraphs = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    result: list[str] = []

    def width_of(s: str) -> float:
        w, _ = measurer.measure_text(s, size=size, bold=bold, monospace=monospace)
        return w

    for para in paragraphs:
        if not para:
            result.append("")
            continue
        if width_of(para) <= max_width:
            result.append(para)
            continue

        tokens = _tokenize(para)
        current = ""
        for token in tokens:
            if not current and token == " " and not preserve_indent:
                continue
            candidate = current + token
            if width_of(candidate) <= max_width:
                current = candidate
                continue

            if current:
                result.append(current.rstrip(" ") if not preserve_indent else current)
                current = ""
                if token == " " and not preserve_indent:
                    continue

            # Token itself exceeds max_width: break by character.
            if width_of(token) <= max_width:
                current = token
            else:
                piece = ""
                for ch in token:
                    if piece and width_of(piece + ch) > max_width:
                        result.append(piece)
                        piece = ch
                    else:
                        piece += ch
                current = piece
        if current:
            result.append(current.rstrip(" ") if not preserve_indent else current)

    return tuple(result) if result else ("",)


def measure_lines(
    lines: tuple[str, ...],
    measurer: TextMeasurer,
    *,
    size: int,
    bold: bool = False,
    monospace: bool = False,
    line_height: float | None = None,
) -> tuple[float, float]:
    """Return ``(max_line_width, total_height)`` for wrapped lines."""
    lh = (
        line_height
        if line_height is not None
        else measurer.line_height(size, bold=bold, monospace=monospace)
    )
    max_w = 0.0
    for line in lines:
        if line:
            w, _ = measurer.measure_text(
                line, size=size, bold=bold, monospace=monospace
            )
            max_w = max(max_w, w)
    total_h = max(lh, len(lines) * lh)
    return max_w, total_h


__all__ = ["measure_lines", "wrap_text"]
