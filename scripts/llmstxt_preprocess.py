"""Export-only HTML preprocessor for Zensical's built-in ``llmstxt`` plugin.

Strips decorative SVG icons, inline scripts/styles, and heading permalink
anchors so generated ``llms.txt`` / ``llms-full.txt`` files stay concise and
high-signal for LLM consumption.
"""

from __future__ import annotations

import re

_STRIP_BLOCKS: tuple[re.Pattern[str], ...] = (
    re.compile(r"<script\b[^>]*>.*?</script>", re.IGNORECASE | re.DOTALL),
    re.compile(r"<style\b[^>]*>.*?</style>", re.IGNORECASE | re.DOTALL),
    re.compile(r"<svg\b[^>]*>.*?</svg>", re.IGNORECASE | re.DOTALL),
    re.compile(
        r'<a\b[^>]*class="[^"]*\bheaderlink\b[^"]*"[^>]*>.*?</a>',
        re.IGNORECASE | re.DOTALL,
    ),
)


def preprocess(html: str, output: str) -> str:
    """Clean rendered HTML before Zensical exports ``llms.txt`` Markdown."""
    del output
    cleaned = html
    for pattern in _STRIP_BLOCKS:
        cleaned = pattern.sub("", cleaned)
    return cleaned
