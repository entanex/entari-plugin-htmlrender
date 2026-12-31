"""Managed implementation of Takumi's complete advanced API."""

from __future__ import annotations

from collections.abc import Mapping, Sequence  # noqa: TC003 -- public hints
from dataclasses import dataclass, field
from functools import wraps
from pathlib import Path  # noqa: TC003 -- public hints
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Concatenate,
    ParamSpec,
    TypeVar,
)
from typing_extensions import Unpack

from entari_plugin_htmlrender.capabilities.takumi import (
    DitheringAlgorithm,
    FileCachePolicy,
    GenericFontFamily,
    ImageInput,
    NativeAnimationScene,
    NativeCacheStats,
    NativeCompiledDocument,
    NativeCompiledNode,
    NativeCompiledStyleSheet,
    NativeDocument,
    NativeFontResourceInput,
    NativeLayoutOptions,
    NativeMathOptions,
    NativeMathSvg,
    NativeMeasuredNode,
    NativeNodeInput,
    NativeRasterImage,
    NativeRasterOptions,
    NativeRawAnimationFrame,
    NativeRenderNeeds,
    StaticImageFormat,
    TakumiAnimationOptions,
    TakumiCacheStats,
    TakumiCompiledDocument,
    TakumiFrameEncodeOptions,
    TakumiMeasureOptions,
    TakumiRasterOptions,
    TakumiSequenceOptions,
    TakumiSvgOptions,
    UnicodeRange,
    _compile_keyframes_signature,
    _compile_node_signature,
    _TakumiLeaseGuard,
)
from entari_plugin_htmlrender.preparation import PreparedHtml, parse_html
from entari_plugin_htmlrender.rendering.observers import (
    NoopOperationObserver,
    observe_operation,
)

from .api import _translate_managed_error
from .errors import TakumiRuntimeError
from .operations import (
    device_dimension,
    render_prepared_html,
    validate_device_pixel_ratio,
)
from .runtime import TakumiRuntimeState, render_defaults
from .source import image_resource_keys, materialize_takumi_document
from .types import TakumiImageResource

if TYPE_CHECKING:
    from types import CoroutineType

    from entari_plugin_htmlrender.rendering.ports import OperationObserver

P = ParamSpec("P")
R = TypeVar("R")


def _tracked(
    operation: str,
) -> Callable[
    [Callable[Concatenate[TakumiAPIAdapter, P], CoroutineType[Any, Any, R]]],
    Callable[Concatenate[TakumiAPIAdapter, P], CoroutineType[Any, Any, R]],
]:
    """Observe and translate every managed advanced operation."""

    def _decorate(
        func: Callable[
            Concatenate[TakumiAPIAdapter, P],
            CoroutineType[Any, Any, R],
        ],
    ) -> Callable[
        Concatenate[TakumiAPIAdapter, P],
        CoroutineType[Any, Any, R],
    ]:
        @wraps(func)
        async def _wrapped(
            api: TakumiAPIAdapter,
            /,
            *args: P.args,
            **kwargs: P.kwargs,
        ) -> R:
            with (
                observe_operation(
                    api._observer,
                    operation,
                    {"render.backend": "takumi"},
                ),
                _translate_managed_error(operation),
            ):
                api._ensure_open(operation)
                return await func(api, *args, **kwargs)

        return _wrapped

    return _decorate


def _apply_present(
    native: dict[str, object],
    options: Mapping[str, object],
    keys: tuple[str, ...],
) -> None:
    for key in keys:
        value = options.get(key)
        if value is not None:
            native[key] = value


def _apply_font_families(
    native: dict[str, object],
    families: Sequence[str] | None,
) -> None:
    if families is not None:
        native["font_families"] = tuple(families)


def _static_raster_kwargs(
    state: TakumiRuntimeState,
    options: TakumiRasterOptions | TakumiSequenceOptions,
    *,
    default_height: int | None,
    images: Sequence[ImageInput] | None,
    time_ms: int | None,
) -> dict[str, object]:
    ratio = validate_device_pixel_ratio(options.get("device_pixel_ratio", 1.0))
    native = render_defaults(state, images=images)
    native.update(
        width=device_dimension(options.get("width", 1200), ratio, field="width"),
        height=device_dimension(
            options.get("height", default_height),
            ratio,
            field="height",
        ),
        format=options.get("format", "png"),
        font_size=options.get("font_size", 16.0),
        device_pixel_ratio=ratio,
        draw_debug_border=options.get("draw_debug_border", False),
        dithering=options.get("dithering", "none"),
    )
    if time_ms is not None:
        native["time_ms"] = time_ms
    _apply_present(
        native,
        options,
        ("quality", "lossless", "keyframes", "lang", "color_scheme", "grapheme_images"),
    )
    _apply_font_families(native, options.get("font_families"))
    return native


def _measure_kwargs(
    state: TakumiRuntimeState,
    options: TakumiMeasureOptions,
    *,
    default_height: int | None,
    images: Sequence[ImageInput] | None,
) -> dict[str, object]:
    ratio = validate_device_pixel_ratio(options.get("device_pixel_ratio", 1.0))
    native = render_defaults(state, images=images)
    native.update(
        width=device_dimension(options.get("width", 1200), ratio, field="width"),
        height=device_dimension(
            options.get("height", default_height),
            ratio,
            field="height",
        ),
        font_size=options.get("font_size", 16.0),
        device_pixel_ratio=ratio,
        draw_debug_border=options.get("draw_debug_border", False),
        time_ms=options.get("time_ms", 0),
        dithering=options.get("dithering", "none"),
    )
    _apply_present(
        native, options, ("keyframes", "lang", "color_scheme", "grapheme_images")
    )
    _apply_font_families(native, options.get("font_families"))
    return native


def _svg_kwargs(
    state: TakumiRuntimeState,
    options: TakumiSvgOptions,
    *,
    images: Sequence[ImageInput] | None,
) -> dict[str, object]:
    native = render_defaults(state, images=images)
    native.update(
        width=device_dimension(options.get("width", 1200), 1.0, field="width"),
        height=device_dimension(options.get("height", 630), 1.0, field="height"),
        font_size=options.get("font_size", 16.0),
        time_ms=options.get("time_ms", 0),
    )
    _apply_present(
        native, options, ("keyframes", "lang", "color_scheme", "grapheme_images")
    )
    _apply_font_families(native, options.get("font_families"))
    return native


def _frame_encode_kwargs(options: TakumiFrameEncodeOptions) -> dict[str, object]:
    native: dict[str, object] = {
        "format": options.get("format", "webp"),
        "webp_blend": options.get("webp_blend", True),
        "webp_dispose": options.get("webp_dispose", False),
    }
    _apply_present(native, options, ("quality", "lossless", "loop_count", "webp_speed"))
    return native


def _animation_kwargs(
    state: TakumiRuntimeState,
    options: TakumiAnimationOptions,
    *,
    images: Sequence[ImageInput] | None,
) -> dict[str, object]:
    ratio = validate_device_pixel_ratio(options.get("device_pixel_ratio", 1.0))
    native = render_defaults(state, images=images)
    native.update(
        width=device_dimension(options.get("width", 1200), ratio, field="width"),
        height=device_dimension(options.get("height", 630), ratio, field="height"),
        font_size=options.get("font_size", 16.0),
        device_pixel_ratio=ratio,
        draw_debug_border=options.get("draw_debug_border", False),
        dithering=options.get("dithering", "none"),
        fps=options.get("fps", 30),
    )
    native.update(_frame_encode_kwargs(options))
    _apply_present(
        native, options, ("keyframes", "lang", "color_scheme", "grapheme_images")
    )
    _apply_font_families(native, options.get("font_families"))
    return native


def _expect_bytes(value: object) -> bytes:
    if not isinstance(value, bytes):
        raise TakumiRuntimeError(
            f"Takumi returned {type(value).__name__}, expected bytes."
        )
    return value


def _expect_svg(value: object) -> str:
    if not isinstance(value, str):
        raise TakumiRuntimeError(
            f"Takumi returned {type(value).__name__}, expected str."
        )
    return value


def _expect_compiled_node(value: object) -> NativeCompiledNode:
    from takumi_py import CompiledNode  # noqa: PLC0415

    if not isinstance(value, CompiledNode):
        raise TakumiRuntimeError(
            f"Takumi returned {type(value).__name__}, expected CompiledNode."
        )
    return value


def _expect_compiled_stylesheet(value: object) -> NativeCompiledStyleSheet:
    from takumi_py import CompiledStyleSheet  # noqa: PLC0415

    if not isinstance(value, CompiledStyleSheet):
        raise TakumiRuntimeError(
            f"Takumi returned {type(value).__name__}, expected CompiledStyleSheet."
        )
    return value


def _expect_measured_node(value: object) -> NativeMeasuredNode:
    from takumi_py import MeasuredNode  # noqa: PLC0415

    if not isinstance(value, MeasuredNode):
        raise TakumiRuntimeError(
            f"Takumi returned {type(value).__name__}, expected MeasuredNode."
        )
    return value


@dataclass(frozen=True, slots=True)
class TakumiAPIAdapter:
    """Complete Takumi API bound to one admitted runtime lease.

    Raster dimensions use CSS pixels and are converted to Takumi's device-pixel
    canvas. Native operations run through the runtime's bounded worker pool
    while HTML resources are materialized through the shared resource policy.
    """

    _state: TakumiRuntimeState
    _observer: OperationObserver = field(
        default_factory=NoopOperationObserver,
        repr=False,
        compare=False,
    )
    _lease_guard: _TakumiLeaseGuard | None = field(
        default=None,
        repr=False,
        compare=False,
    )

    def __post_init__(self) -> None:
        if self._lease_guard is None:
            object.__setattr__(
                self,
                "_lease_guard",
                _TakumiLeaseGuard(self._state),
            )

    def _ensure_open(self, operation: str) -> None:
        if self._lease_guard is None:
            raise TakumiRuntimeError("Takumi API has no active lease guard.")
        self._lease_guard.ensure_active(operation)
        self._state._ensure_open()

    def _ensure_document(
        self,
        document: TakumiCompiledDocument,
        operation: str,
    ) -> None:
        if self._lease_guard is None:
            raise TakumiRuntimeError("Takumi API has no active lease guard.")
        document._ensure_owned_by(
            self._state,
            self._lease_guard,
            operation,
        )

    @property
    def registered_font_families(self) -> tuple[str, ...]:
        with _translate_managed_error("takumi.api.registered_font_families"):
            self._ensure_open("takumi.api.registered_font_families")
            return self._state.registered_font_families

    @property
    def compiled_cache_stats(self) -> TakumiCacheStats:
        with _translate_managed_error("takumi.api.compiled_cache_stats"):
            self._ensure_open("takumi.api.compiled_cache_stats")
            return self._state.compiled_cache_stats

    def _layout(self, layout: NativeLayoutOptions | None) -> NativeLayoutOptions:
        if layout is not None:
            return layout
        from takumi_py import LayoutOptions  # noqa: PLC0415

        config = self._state.config
        return LayoutOptions(
            lang=config.default_lang,
            font_families=config.font_families or None,
            color_scheme=config.color_scheme,
        )

    @staticmethod
    def _prepared(html: str | PreparedHtml, base_url: str | None) -> PreparedHtml:
        if isinstance(html, PreparedHtml):
            return html
        return parse_html(html, base_url=base_url)

    @_tracked("takumi.api.compile_document")
    async def compile_document(
        self, document: NativeDocument
    ) -> NativeCompiledDocument:
        from takumi_py import compile_document  # noqa: PLC0415

        return await self._state.run(compile_document, document)

    @_tracked("takumi.api.cache_stats")
    async def cache_stats(self) -> NativeCacheStats:
        from takumi_py import Renderer  # noqa: PLC0415

        return await self._state.invoke_renderer(Renderer.cache_stats)

    @_tracked("takumi.api.load_font_file")
    async def load_font_file(self, url: str, data: bytes) -> None:
        from takumi_py import Renderer  # noqa: PLC0415

        return await self._state.invoke_renderer(Renderer.load_font_file, url, data)

    @_tracked("takumi.api.forget_font_file")
    async def forget_font_file(self, url: str) -> bool:
        from takumi_py import Renderer  # noqa: PLC0415

        return await self._state.invoke_renderer(Renderer.forget_font_file, url)

    @_tracked("takumi.api.needs")
    async def needs(
        self,
        document: NativeDocument | NativeCompiledDocument,
        *,
        layout: NativeLayoutOptions | None = None,
        scale: float = 1.0,
    ) -> NativeRenderNeeds:
        from takumi_py import Renderer  # noqa: PLC0415

        return await self._state.invoke_renderer(
            Renderer.needs, document, layout=self._layout(layout), scale=scale
        )

    @_tracked("takumi.api.render")
    async def render(
        self,
        document: NativeDocument | NativeCompiledDocument,
        *,
        layout: NativeLayoutOptions | None = None,
        output: NativeRasterOptions | None = None,
    ) -> bytes:
        from takumi_py import Renderer  # noqa: PLC0415

        return await self._state.invoke_renderer(
            Renderer.render, document, layout=self._layout(layout), output=output
        )

    @_tracked("takumi.api.rasterize")
    async def rasterize(
        self,
        document: NativeDocument | NativeCompiledDocument,
        *,
        layout: NativeLayoutOptions | None = None,
        scale: float = 1.0,
        dithering: DitheringAlgorithm = "none",
        draw_debug_border: bool = False,
    ) -> NativeRasterImage:
        from takumi_py import Renderer  # noqa: PLC0415

        return await self._state.invoke_renderer(
            Renderer.rasterize,
            document,
            layout=self._layout(layout),
            scale=scale,
            dithering=dithering,
            draw_debug_border=draw_debug_border,
        )

    @_tracked("takumi.api.measure")
    async def measure(
        self,
        document: NativeDocument | NativeCompiledDocument,
        *,
        layout: NativeLayoutOptions | None = None,
    ) -> NativeMeasuredNode:
        from takumi_py import Renderer  # noqa: PLC0415

        return await self._state.invoke_renderer(
            Renderer.measure, document, layout=self._layout(layout)
        )

    @_tracked("takumi.api.render_svg")
    async def render_svg(
        self,
        document: NativeDocument | NativeCompiledDocument,
        *,
        layout: NativeLayoutOptions | None = None,
    ) -> str:
        from takumi_py import Renderer  # noqa: PLC0415

        return await self._state.invoke_renderer(
            Renderer.render_svg, document, layout=self._layout(layout)
        )

    @_tracked("takumi.api.encode")
    async def encode(
        self,
        image: NativeRasterImage,
        format: StaticImageFormat = "png",  # noqa: A002 - mirrors RasterImage.encode
        *,
        quality: int | None = None,
        lossless: bool | None = None,
    ) -> bytes:
        return await self._state.run(
            image.encode, format, quality=quality, lossless=lossless
        )

    @_tracked("takumi.api.typeset_math")
    async def typeset_math(
        self, tex: str, *, options: NativeMathOptions | None = None
    ) -> NativeMathSvg:
        return await self._state.typeset_math(tex, options)

    @_tracked("takumi.api.compile_html")
    async def compile_html(
        self,
        html: str | PreparedHtml,
        *,
        stylesheets: Sequence[str] = (),
        images: Sequence[ImageInput] | None = None,
        base_url: str | None = None,
    ) -> TakumiCompiledDocument:
        document = await materialize_takumi_document(
            self._prepared(html, base_url),
            resources=self._state.resources,
            stylesheets=stylesheets,
            images=images,
            image_sources=image_resource_keys(images),
        )
        node, compiled_stylesheets = await self._state.compile_document(
            document.html,
            document.stylesheets,
        )
        return TakumiCompiledDocument(
            node=_expect_compiled_node(node),
            stylesheets=tuple(
                _expect_compiled_stylesheet(stylesheet)
                for stylesheet in compiled_stylesheets
            ),
            images=document.images,
            _lease_guard=self._lease_guard,
        )

    @_tracked("takumi.api.compile_node")
    @_compile_node_signature
    async def compile_node(self, *args: Any, **kwargs: Any) -> NativeCompiledNode:
        from takumi_py import Renderer  # noqa: PLC0415

        return await self._state.invoke_renderer(
            Renderer.compile_node,
            *args,
            **kwargs,
        )

    @_tracked("takumi.api.compile_stylesheet")
    async def compile_stylesheet(
        self,
        css: str,
        *,
        lossy: bool = False,
    ) -> NativeCompiledStyleSheet:
        compiled = await self._state.compile_stylesheet(css, lossy=lossy)
        return _expect_compiled_stylesheet(compiled)

    @_tracked("takumi.api.compile_keyframes")
    @_compile_keyframes_signature
    async def compile_keyframes(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> NativeCompiledStyleSheet:
        from takumi_py import Renderer  # noqa: PLC0415

        return await self._state.invoke_renderer(
            Renderer.compile_keyframes,
            *args,
            **kwargs,
        )

    @_tracked("takumi.api.render_html")
    async def render_html(
        self,
        html: str | PreparedHtml,
        *,
        stylesheets: Sequence[str] = (),
        images: Sequence[ImageInput] | None = None,
        base_url: str | None = None,
        **options: Unpack[TakumiRasterOptions],
    ) -> bytes:
        return await render_prepared_html(
            self._state,
            self._prepared(html, base_url),
            stylesheets=stylesheets,
            images=images,
            width=options.get("width", 1200),
            height=options.get("height"),
            image_format=options.get("format", "png"),
            quality=options.get("quality"),
            lossless=options.get("lossless"),
            font_size=options.get("font_size", 16.0),
            device_pixel_ratio=options.get("device_pixel_ratio", 1.0),
            draw_debug_border=options.get("draw_debug_border", False),
            time_ms=options.get("time_ms", 0),
            dithering=options.get("dithering", "none"),
            color_scheme=options.get("color_scheme"),
            grapheme_images=options.get("grapheme_images"),
            lang=options.get("lang"),
            font_families=options.get("font_families"),
            keyframes=options.get("keyframes"),
        )

    @_tracked("takumi.api.render_compiled")
    async def render_compiled(
        self,
        document: TakumiCompiledDocument,
        **options: Unpack[TakumiRasterOptions],
    ) -> bytes:
        self._ensure_document(document, "takumi.api.render_compiled")
        native = _static_raster_kwargs(
            self._state,
            options,
            default_height=None,
            images=document.images,
            time_ms=options.get("time_ms", 0),
        )
        rendered = await self._state.call_renderer(
            "render_compiled",
            document.node,
            stylesheets=document.stylesheets,
            **native,
        )
        return _expect_bytes(rendered)

    @_tracked("takumi.api.measure_html")
    async def measure_html(
        self,
        html: str | PreparedHtml,
        *,
        stylesheets: Sequence[str] = (),
        images: Sequence[ImageInput] | None = None,
        base_url: str | None = None,
        **options: Unpack[TakumiMeasureOptions],
    ) -> NativeMeasuredNode:
        document = await materialize_takumi_document(
            self._prepared(html, base_url),
            resources=self._state.resources,
            stylesheets=stylesheets,
            images=images,
            image_sources=(options.get("grapheme_images") or {}).values(),
        )
        native = _measure_kwargs(
            self._state,
            options,
            default_height=None,
            images=document.images,
        )
        measured = await self._state.call_document(
            "measure_compiled",
            document.html,
            document.stylesheets,
            **native,
        )
        return _expect_measured_node(measured)

    @_tracked("takumi.api.measure_compiled")
    async def measure_compiled(
        self,
        document: TakumiCompiledDocument,
        **options: Unpack[TakumiMeasureOptions],
    ) -> NativeMeasuredNode:
        self._ensure_document(document, "takumi.api.measure_compiled")
        native = _measure_kwargs(
            self._state,
            options,
            default_height=None,
            images=document.images,
        )
        measured = await self._state.call_renderer(
            "measure_compiled",
            document.node,
            stylesheets=document.stylesheets,
            **native,
        )
        return _expect_measured_node(measured)

    @_tracked("takumi.api.render_svg_html")
    async def render_svg_html(
        self,
        html: str | PreparedHtml,
        *,
        stylesheets: Sequence[str] = (),
        images: Sequence[ImageInput] | None = None,
        base_url: str | None = None,
        **options: Unpack[TakumiSvgOptions],
    ) -> str:
        document = await materialize_takumi_document(
            self._prepared(html, base_url),
            resources=self._state.resources,
            stylesheets=stylesheets,
            images=images,
            image_sources=(options.get("grapheme_images") or {}).values(),
        )
        native = _svg_kwargs(
            self._state,
            options,
            images=document.images,
        )
        rendered = await self._state.call_document(
            "render_svg_compiled",
            document.html,
            document.stylesheets,
            **native,
        )
        return _expect_svg(rendered)

    @_tracked("takumi.api.render_svg_compiled")
    async def render_svg_compiled(
        self,
        document: TakumiCompiledDocument,
        **options: Unpack[TakumiSvgOptions],
    ) -> str:
        self._ensure_document(document, "takumi.api.render_svg_compiled")
        native = _svg_kwargs(
            self._state,
            options,
            images=document.images,
        )
        rendered = await self._state.call_renderer(
            "render_svg_compiled",
            document.node,
            stylesheets=document.stylesheets,
            **native,
        )
        return _expect_svg(rendered)

    @_tracked("takumi.api.render_node")
    async def render_node(
        self,
        node: NativeNodeInput,
        *,
        stylesheets: Sequence[str] = (),
        images: Sequence[ImageInput] | None = None,
        validate: bool = False,
        **options: Unpack[TakumiRasterOptions],
    ) -> bytes:
        native = _static_raster_kwargs(
            self._state,
            options,
            default_height=630,
            images=images,
            time_ms=options.get("time_ms", 0),
        )
        rendered = await self._state.call_renderer(
            "render_node",
            node,
            stylesheets=tuple(stylesheets),
            validate=validate,
            **native,
        )
        return _expect_bytes(rendered)

    @_tracked("takumi.api.measure_node")
    async def measure_node(
        self,
        node: NativeNodeInput,
        *,
        stylesheets: Sequence[str] = (),
        images: Sequence[ImageInput] | None = None,
        validate: bool = False,
        **options: Unpack[TakumiMeasureOptions],
    ) -> NativeMeasuredNode:
        native = _measure_kwargs(
            self._state,
            options,
            default_height=630,
            images=images,
        )
        measured = await self._state.call_renderer(
            "measure_node",
            node,
            stylesheets=tuple(stylesheets),
            validate=validate,
            **native,
        )
        return _expect_measured_node(measured)

    @_tracked("takumi.api.render_svg_node")
    async def render_svg_node(
        self,
        node: NativeNodeInput,
        *,
        stylesheets: Sequence[str] = (),
        images: Sequence[ImageInput] | None = None,
        validate: bool = False,
        **options: Unpack[TakumiSvgOptions],
    ) -> str:
        native = _svg_kwargs(self._state, options, images=images)
        rendered = await self._state.call_renderer(
            "render_svg_node",
            node,
            stylesheets=tuple(stylesheets),
            validate=validate,
            **native,
        )
        return _expect_svg(rendered)

    @_tracked("takumi.api.render_animation")
    async def render_animation(
        self,
        scenes: Sequence[NativeAnimationScene],
        *,
        stylesheets: Sequence[str] = (),
        images: Sequence[ImageInput] | None = None,
        validate: bool = False,
        **options: Unpack[TakumiAnimationOptions],
    ) -> bytes:
        native = _animation_kwargs(self._state, options, images=images)
        rendered = await self._state.call_renderer(
            "render_animation",
            tuple(scenes),
            stylesheets=tuple(stylesheets),
            validate=validate,
            **native,
        )
        return _expect_bytes(rendered)

    @_tracked("takumi.api.render_sequence")
    async def render_sequence_at_time(
        self,
        scenes: Sequence[NativeAnimationScene],
        time_ms: int,
        *,
        stylesheets: Sequence[str] = (),
        images: Sequence[ImageInput] | None = None,
        validate: bool = False,
        **options: Unpack[TakumiSequenceOptions],
    ) -> bytes:
        native = _static_raster_kwargs(
            self._state,
            options,
            default_height=630,
            images=images,
            time_ms=None,
        )
        rendered = await self._state.call_renderer(
            "render_sequence_at_time",
            tuple(scenes),
            time_ms,
            stylesheets=tuple(stylesheets),
            validate=validate,
            **native,
        )
        return _expect_bytes(rendered)

    @_tracked("takumi.api.encode_frames")
    async def encode_frames(
        self,
        frames: Sequence[NativeRawAnimationFrame],
        **options: Unpack[TakumiFrameEncodeOptions],
    ) -> bytes:
        rendered = await self._state.call_renderer(
            "encode_frames",
            tuple(frames),
            **_frame_encode_kwargs(options),
        )
        return _expect_bytes(rendered)

    @_tracked("takumi.api.register_font")
    async def register_font(
        self,
        font: NativeFontResourceInput,
        *,
        source: str | None = None,
    ) -> tuple[str, ...]:
        return await self._state.register_font(font, source=source)

    @_tracked("takumi.api.register_fonts")
    async def register_fonts(
        self,
        fonts: Sequence[NativeFontResourceInput],
        *,
        sources: Sequence[str | None] | None = None,
    ) -> tuple[str, ...]:
        return await self._state.register_fonts(fonts, sources=sources)

    @_tracked("takumi.api.cache_font")
    async def cache_font(
        self,
        font: NativeFontResourceInput,
        key: str,
    ) -> tuple[str, ...]:
        return await self._state.cache_font(font, key)

    @_tracked("takumi.api.cached_fonts")
    async def cached_fonts(
        self,
        key: str,
        *,
        pin: bool = False,
    ) -> tuple[str, ...] | None:
        return await self._state.cached_fonts(key, pin=pin)

    @_tracked("takumi.api.unregister_font")
    async def unregister_font(self, name: str) -> bool:
        return await self._state.unregister_font(name)

    @_tracked("takumi.api.clear_fonts")
    async def clear_fonts(self) -> None:
        await self._state.clear_fonts()

    @_tracked("takumi.api.register_font_file")
    async def register_font_file(
        self,
        path: str | Path,
        *,
        name: str | None = None,
        weight: float | None = None,
        style: str | None = None,
        subset_of: str | None = None,
        generic_family: GenericFontFamily | None = None,
        unicode_range: Sequence[UnicodeRange] | None = None,
        cache_policy: FileCachePolicy = FileCachePolicy.REVALIDATE,
    ) -> tuple[str, ...]:
        return await self._state.register_font_file(
            path,
            name=name,
            weight=weight,
            style=style,
            subset_of=subset_of,
            generic_family=generic_family,
            unicode_range=unicode_range,
            cache_policy=cache_policy,
        )


__all__ = [
    "TakumiAPIAdapter",
    "TakumiCompiledDocument",
    "TakumiImageResource",
]
