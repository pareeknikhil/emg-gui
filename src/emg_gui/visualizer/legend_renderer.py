import moderngl
import numpy as np

from emg_gui.config.constants import (FILTERED_EMG_COLOR, LEGEND_LEFT_PADDING,
                                      LEGEND_SWATCH_WIDTH, LEGEND_TEXT_GAP,
                                      RAW_EMG_COLOR, TEXT_FONT_SIZE)
from emg_gui.core.logger import Logger
from emg_gui.processing.window_functions import orthographic
from emg_gui.visualizer.shaders.shader_loader import (line_fragment_shader,
                                                      line_vertex_shader)
from emg_gui.visualizer.text_renderer import TextRenderer


class LegendRenderer:
    _ENTRIES = (
        ("Raw", RAW_EMG_COLOR),
        ("Filtered", FILTERED_EMG_COLOR),
    )

    def __init__(
        self,
        logger: Logger,
        moderngl_context: moderngl.Context,
        text_renderer: TextRenderer
    ) -> None:
        components_per_vertex = 2
        vertices_per_swatch = 2
        bytes_per_float = np.dtype("f4").itemsize
        buffer_size = (
            len(self._ENTRIES)
            * vertices_per_swatch
            * components_per_vertex
            * bytes_per_float
        )

        self._logger = logger
        self._text_renderer = text_renderer
        self._labels: list[tuple[str, float, float]] = []

        self._prog = moderngl_context.program(
            vertex_shader=line_vertex_shader,
            fragment_shader=line_fragment_shader
        )
        self._buffer = moderngl_context.buffer(
            reserve=buffer_size,
            dynamic=True
        )
        self._vao = moderngl_context.vertex_array(
            self._prog,
            self._buffer,
            "vertex"
        )

        self._logger.info("LEGEND: ModernGL resources created")

    def size(self, w: int, h: int, w_offset: int, h_offset: int) -> None:
        projection = orthographic(w, h)
        self._prog["P"].write(projection)  # type: ignore[union-attr]

        legend_top = h - h_offset
        row_height = h_offset / len(self._ENTRIES)
        swatch_x1 = LEGEND_LEFT_PADDING
        swatch_x2 = LEGEND_LEFT_PADDING + LEGEND_SWATCH_WIDTH
        text_x = swatch_x2 + LEGEND_TEXT_GAP

        vertices = np.empty((len(self._ENTRIES) * 2, 2), dtype="f4")
        self._labels.clear()

        for index, (label, _) in enumerate(self._ENTRIES):
            y = legend_top + (index + 0.5) * row_height
            vertices[index * 2] = (swatch_x1, y)
            vertices[index * 2 + 1] = (swatch_x2, y)
            self._labels.append((label, text_x, y + TEXT_FONT_SIZE / 2))

        self._buffer.write(vertices)

    def draw(self) -> None:
        for index, (_, color) in enumerate(self._ENTRIES):
            self._prog["color"] = color
            self._vao.render(
                moderngl.LINES,
                vertices=2,
                first=index * 2,
            )

        for label, x, y in self._labels:
            self._text_renderer.draw_text(label, x, y)

    def release(self) -> None:
        self._prog.release()
        self._buffer.release()
        self._vao.release()
        self._logger.info("LEGEND: ModernGL resources released")
