"""Theme palettes, color helpers, and layout overflow errors."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, TypeAlias

from entari_plugin_htmlrender.graphics.models import RGBAColor

ResolvedTheme: TypeAlias = Literal["light", "dark"]
SemanticTone: TypeAlias = Literal["normal", "accent", "positive", "warning", "negative"]


class LayoutOverflow(Exception):
    """Raised when content cannot be laid out within canvas or budget bounds."""

    def __init__(self, message: str, *, path: str = "") -> None:
        super().__init__(message)
        self.message = message
        self.path = path


def parse_hex_color(value: str) -> RGBAColor:
    """Parse a ``#RRGGBB`` hex color string into an opaque RGBAColor."""
    raw = value.lstrip("#")
    return RGBAColor(
        int(raw[0:2], 16),
        int(raw[2:4], 16),
        int(raw[4:6], 16),
        255,
    )


@dataclass(frozen=True, slots=True)
class ThemePalette:
    """Color tokens for light and dark drawing themes."""

    name: ResolvedTheme
    background: RGBAColor
    surface: RGBAColor
    surface_alt: RGBAColor
    border: RGBAColor
    grid: RGBAColor
    text_primary: RGBAColor
    text_secondary: RGBAColor
    text_muted: RGBAColor
    code_bg: RGBAColor
    code_text: RGBAColor
    bullet: RGBAColor
    edge: RGBAColor
    edge_label_bg: RGBAColor
    tones: dict[SemanticTone, RGBAColor]
    tone_surfaces: dict[SemanticTone, RGBAColor]
    series_colors: tuple[RGBAColor, ...]

    def tone_color(self, tone: SemanticTone) -> RGBAColor:
        return self.tones.get(tone, self.text_primary)

    def tone_surface(self, tone: SemanticTone) -> RGBAColor:
        return self.tone_surfaces.get(tone, self.surface_alt)


LIGHT_PALETTE = ThemePalette(
    name="light",
    background=RGBAColor(248, 250, 252),  # #F8FAFC
    surface=RGBAColor(255, 255, 255),  # #FFFFFF
    surface_alt=RGBAColor(241, 245, 249),  # #F1F5F9
    border=RGBAColor(203, 213, 225),  # #CBD5E1
    grid=RGBAColor(226, 232, 240),  # #E2E8F0
    text_primary=RGBAColor(15, 23, 42),  # #0F172A
    text_secondary=RGBAColor(71, 85, 105),  # #475569
    text_muted=RGBAColor(100, 116, 139),  # #64748B
    code_bg=RGBAColor(241, 245, 249),  # #F1F5F9
    code_text=RGBAColor(30, 41, 59),  # #1E293B
    bullet=RGBAColor(37, 99, 235),  # #2563EB
    edge=RGBAColor(100, 116, 139),  # #64748B
    edge_label_bg=RGBAColor(248, 250, 252),  # #F8FAFC
    tones={
        "normal": RGBAColor(15, 23, 42),
        "accent": RGBAColor(37, 99, 235),
        "positive": RGBAColor(22, 163, 74),
        "warning": RGBAColor(217, 119, 6),
        "negative": RGBAColor(220, 38, 38),
    },
    tone_surfaces={
        "normal": RGBAColor(241, 245, 249),
        "accent": RGBAColor(239, 246, 255),
        "positive": RGBAColor(240, 253, 244),
        "warning": RGBAColor(255, 251, 235),
        "negative": RGBAColor(254, 242, 242),
    },
    series_colors=(
        RGBAColor(37, 99, 235),  # Blue
        RGBAColor(16, 185, 129),  # Emerald
        RGBAColor(245, 158, 11),  # Amber
        RGBAColor(239, 68, 68),  # Red
        RGBAColor(139, 92, 246),  # Violet
        RGBAColor(6, 182, 212),  # Cyan
        RGBAColor(236, 72, 153),  # Pink
        RGBAColor(132, 204, 22),  # Lime
    ),
)

DARK_PALETTE = ThemePalette(
    name="dark",
    background=RGBAColor(15, 23, 42),  # #0F172A
    surface=RGBAColor(30, 41, 59),  # #1E293B
    surface_alt=RGBAColor(51, 65, 85),  # #334155
    border=RGBAColor(71, 85, 105),  # #475569
    grid=RGBAColor(51, 65, 85),  # #334155
    text_primary=RGBAColor(248, 250, 252),  # #F8FAFC
    text_secondary=RGBAColor(203, 213, 225),  # #CBD5E1
    text_muted=RGBAColor(148, 163, 184),  # #94A3B8
    code_bg=RGBAColor(15, 23, 42),  # #0F172A
    code_text=RGBAColor(226, 232, 240),  # #E2E8F0
    bullet=RGBAColor(56, 189, 248),  # #38BDF8
    edge=RGBAColor(148, 163, 184),  # #94A3B8
    edge_label_bg=RGBAColor(30, 41, 59),  # #1E293B
    tones={
        "normal": RGBAColor(248, 250, 252),
        "accent": RGBAColor(56, 189, 248),
        "positive": RGBAColor(74, 222, 128),
        "warning": RGBAColor(251, 191, 36),
        "negative": RGBAColor(248, 113, 113),
    },
    tone_surfaces={
        "normal": RGBAColor(51, 65, 85),
        "accent": RGBAColor(12, 74, 110),
        "positive": RGBAColor(20, 83, 45),
        "warning": RGBAColor(120, 53, 15),
        "negative": RGBAColor(127, 29, 29),
    },
    series_colors=(
        RGBAColor(56, 189, 248),  # Sky
        RGBAColor(52, 211, 153),  # Emerald
        RGBAColor(251, 191, 36),  # Amber
        RGBAColor(248, 113, 113),  # Red
        RGBAColor(167, 139, 250),  # Violet
        RGBAColor(45, 212, 191),  # Teal
        RGBAColor(244, 114, 182),  # Pink
        RGBAColor(163, 230, 53),  # Lime
    ),
)


def palette_for(theme: ResolvedTheme) -> ThemePalette:
    return DARK_PALETTE if theme == "dark" else LIGHT_PALETTE


__all__ = [
    "DARK_PALETTE",
    "LIGHT_PALETTE",
    "LayoutOverflow",
    "ResolvedTheme",
    "SemanticTone",
    "ThemePalette",
    "palette_for",
    "parse_hex_color",
]
