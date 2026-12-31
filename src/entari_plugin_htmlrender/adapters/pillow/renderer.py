"""Pillow raster-scene adapter."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from typing import TYPE_CHECKING, final

from PIL import Image, ImageDraw

from entari_plugin_htmlrender.graphics.drawing_models import DrawingCanvas
from entari_plugin_htmlrender.graphics.errors import (
    DrawingBackendExecutionError,
    RasterBackendExecutionError,
)
from entari_plugin_htmlrender.graphics.execution import (
    draw_with_backend,
    rasterize_with_backend,
    run_drawing_callback,
)
from entari_plugin_htmlrender.graphics.models import (
    DEFAULT_RASTER_ENCODE_OPTIONS,
    GraphicsBackendName,
    RasterEncodeOptions,
)
from entari_plugin_htmlrender.rendering.artifacts import RenderedImage
from entari_plugin_htmlrender.rendering.models import RenderOperation
from entari_plugin_htmlrender.rendering.observers import observe_operation

from .vector import PillowTextMeasurer, draw_vector_scene_pillow

if TYPE_CHECKING:
    from collections.abc import Mapping

    from entari_plugin_htmlrender.graphics.drawing_models import (
        DrawingFunction,
    )
    from entari_plugin_htmlrender.graphics.execution import RasterWorkBudget
    from entari_plugin_htmlrender.graphics.models import RasterScene
    from entari_plugin_htmlrender.graphics.primitives import TextMeasurer, VectorScene
    from entari_plugin_htmlrender.rendering.admission import OperationAdmissionGate
    from entari_plugin_htmlrender.rendering.ports import OperationObserver
    from entari_plugin_htmlrender.resources.ports import WorkerExecutor


@dataclass(frozen=True, slots=True)
class PillowCanvas:
    """Pillow native image and draw handles for one synchronous callback."""

    image: Image.Image
    draw: ImageDraw.ImageDraw
    width: int
    height: int


def _encode(image: Image.Image, output: RasterEncodeOptions) -> RenderedImage:
    stream = BytesIO()
    if output.format == "png":
        image.save(stream, format="PNG")
    else:
        with Image.new(
            "RGBA",
            image.size,
            output.jpeg_matte.as_tuple(),
        ) as matte:
            matte.alpha_composite(image)
            with matte.convert("RGB") as opaque:
                opaque.save(
                    stream,
                    format="JPEG",
                    quality=output.jpeg_quality,
                )
    return RenderedImage.from_bytes(
        stream.getvalue(),
        expected_format=output.format,
    )


def _rasterize_sync(
    scene: RasterScene,
    output: RasterEncodeOptions,
) -> RenderedImage:
    with Image.new(
        "RGBA",
        (scene.width, scene.height),
        scene.background.as_tuple(),
    ) as image:
        for command in scene.commands:
            rect = command.rect.clipped_to(scene.width, scene.height)
            if rect is None:
                continue
            with Image.new(
                "RGBA",
                (rect.width, rect.height),
                command.color.as_tuple(),
            ) as source:
                image.alpha_composite(source, dest=(rect.x, rect.y))
        return _encode(image, output)


def _draw_sync(
    callback: DrawingFunction,
    data: Mapping[str, object],
    canvas: DrawingCanvas,
    output: RasterEncodeOptions,
) -> RenderedImage:
    with Image.new(
        "RGBA",
        (canvas.width, canvas.height),
        canvas.background.as_tuple(),
    ) as image:
        draw = ImageDraw.Draw(image)
        context = PillowCanvas(
            image=image,
            draw=draw,
            width=canvas.width,
            height=canvas.height,
        )
        run_drawing_callback("pillow", callback, context, data)
        if image.size != (canvas.width, canvas.height):
            raise DrawingBackendExecutionError(
                "pillow",
                f"callback changed the canvas from "
                f"{canvas.width}x{canvas.height} to "
                f"{image.width}x{image.height}; callbacks must preserve "
                "the configured dimensions",
            )
        return _encode(image, output)


@final
class PillowRasterSceneRenderer:
    """Rasterize neutral scenes through Pillow on an injected worker thread."""

    def __init__(
        self,
        *,
        worker: WorkerExecutor,
        observer: OperationObserver,
        operation_admission: OperationAdmissionGate,
        budget: RasterWorkBudget,
    ) -> None:
        self._worker = worker
        self._observer = observer
        self._operation_admission = operation_admission
        self._budget = budget
        self._text_measurer = PillowTextMeasurer()

    @property
    def backend_name(self) -> GraphicsBackendName:
        return "pillow"

    @property
    def text_measurer(self) -> TextMeasurer:
        return self._text_measurer

    async def render_vector_scene(
        self,
        scene: VectorScene,
        *,
        output: RasterEncodeOptions = DEFAULT_RASTER_ENCODE_OPTIONS,
    ) -> RenderedImage:
        async with self._operation_admission.operation(
            RenderOperation.DRAWING_TO_IMAGE.value
        ):
            canvas = DrawingCanvas(scene.width, scene.height, scene.background)
            async with self._budget.reserve_drawing(canvas):
                with observe_operation(
                    self._observer,
                    "graphics.pillow.vector",
                    {
                        "render.backend": "pillow",
                        "render.format": output.format,
                    },
                ):
                    try:
                        return await self._worker.run_sync(
                            draw_vector_scene_pillow,
                            scene,
                            output,
                            encode_fn=_encode,
                        )
                    except Exception as error:
                        raise RasterBackendExecutionError(
                            "pillow",
                            "native vector rendering failed",
                            source=error,
                        ) from error

    async def rasterize(
        self,
        scene: RasterScene,
        *,
        output: RasterEncodeOptions = DEFAULT_RASTER_ENCODE_OPTIONS,
    ) -> RenderedImage:
        return await rasterize_with_backend(
            "pillow",
            scene,
            output,
            _rasterize_sync,
            worker=self._worker,
            observer=self._observer,
            operation_admission=self._operation_admission,
            budget=self._budget,
        )

    async def draw(
        self,
        callback: DrawingFunction,
        data: Mapping[str, object],
        *,
        canvas: DrawingCanvas,
        output: RasterEncodeOptions = DEFAULT_RASTER_ENCODE_OPTIONS,
    ) -> RenderedImage:
        async with self._operation_admission.operation(
            RenderOperation.DRAWING_TO_IMAGE.value
        ):
            return await self._draw_admitted(
                callback,
                data,
                canvas=canvas,
                output=output,
            )

    async def _draw_admitted(
        self,
        callback: DrawingFunction,
        data: Mapping[str, object],
        *,
        canvas: DrawingCanvas,
        output: RasterEncodeOptions = DEFAULT_RASTER_ENCODE_OPTIONS,
    ) -> RenderedImage:
        return await draw_with_backend(
            "pillow",
            callback,
            data,
            canvas,
            output,
            _draw_sync,
            worker=self._worker,
            observer=self._observer,
            budget=self._budget,
        )


__all__ = ["PillowCanvas", "PillowRasterSceneRenderer"]
