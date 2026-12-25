from importlib.resources import files
from typing import Any

import freetype  # type: ignore[import-untyped]
import moderngl
import numpy as np

from emg_gui.config.constants import (
    LEGEND_LEFT_PADDING,
    LEGEND_SWATCH_WIDTH,
    LEGEND_TEXT_GAP,
    TEXT_FONT_SIZE,
    TEXT_PIXEL_TICKS,
    TEXT_SCALE,
)
from emg_gui.core.logger import Logger
from emg_gui.processing.window_functions import orthographic
from emg_gui.visualizer.shaders.shader_loader import (
    text_fragment_shader,
    text_vertex_shader,
)


class CharacterSlot:

    def __init__(self, ctx, glyph):
        if not isinstance(glyph, freetype.GlyphSlot):
            raise RuntimeError("TEXT: Unknown glyph type")

        self.width = glyph.bitmap.width
        self.height = glyph.bitmap.rows
        self.bearing_y = glyph.bitmap_top
        self.advance = glyph.advance.x

        size = (self.width, self.height)

        data = np.array(glyph.bitmap.buffer, dtype="u1")
        self.texture = (
            ctx.texture(size, 1, data) if self.width and self.height else None
        )
        if self.texture is not None:
            self.texture.repeat_x = False
            self.texture.repeat_y = False


class TextRenderer:

    def __init__(
        self,
        logger: Logger,
        window_duration_sec: float,
        number_of_emg_channels: int,
        moderngl_context: moderngl.Context,
    ) -> None:
        self._logger = logger
        self._window_duration_sec = window_duration_sec
        self._number_of_emg_channels = number_of_emg_channels

        self._prog = moderngl_context.program(
            vertex_shader=text_vertex_shader, fragment_shader=text_fragment_shader
        )

        self._buffer = moderngl_context.buffer(reserve=6 * 4 * 4, dynamic=True)

        self._vao = moderngl_context.vertex_array(
            self._prog, self._buffer, "vertex", "uv"
        )

        self._prog["color"] = (0.5, 0.5, 0.55, 1)

        _font_path = files("emg_gui.config").joinpath("Roboto-Black.ttf")
        self.init_font(str(_font_path), moderngl_context)

        self.texts: list[tuple[str, float, float, str]] = []

        self._logger.info("TEXT: ModernGL GPU resources created")

    def init_font(self, font: str, moderngl_context: moderngl.Context) -> None:
        self.characters = dict()
        size = int(TEXT_FONT_SIZE * TEXT_SCALE)
        face = freetype.Face(font)
        face.set_pixel_sizes(size, size)

        for char in dict.fromkeys("0123456789-sChannelRawFiltered "):
            face.load_char(char)
            character = CharacterSlot(moderngl_context, face.glyph)
            self.characters[char] = character

    def set_geometry(self, x, y, w, h) -> None:
        vertices = np.array(
            [
                x,
                y,
                0,
                1,
                x + w,
                y,
                1,
                1,
                x + w,
                y - h,
                1,
                0,
                x,
                y,
                0,
                1,
                x + w,
                y - h,
                1,
                0,
                x,
                y - h,
                0,
                0,
            ]
        )
        vertices = vertices.astype("f4")
        self._buffer.write(vertices)

    def text_width(self, text) -> Any:
        w = 0
        for c in text:
            character = self.characters[c]
            w += (character.advance >> 6) / TEXT_SCALE
        return w

    def add(self, text, x, y, align="left") -> None:
        self.texts.append((text, x, y, align))

    def size(self, w, h, w_offset, h_offset) -> None:
        P = orthographic(w, h)
        self._prog["P"].write(P)  # type: ignore[union-attr]

        self.texts.clear()

        tick_gap = (w - w_offset) / self._window_duration_sec
        y = h - (TEXT_PIXEL_TICKS - TEXT_FONT_SIZE) / 2

        for i in range(1, int(self._window_duration_sec) + 1):
            label = f"{-i}s"
            half_width = self.text_width(label) / 2
            x = w - i * tick_gap
            x = max(w_offset + half_width, min(x, w - half_width))
            self.add(label, x, y, align="center")

        channel_height = (h - h_offset) / self._number_of_emg_channels
        for channel_index in range(self._number_of_emg_channels):
            y = (channel_index + 0.5) * channel_height + TEXT_FONT_SIZE / 2
            self.add(f"Channel {channel_index + 1}", w_offset / 2, y, align="center")

        legend_x = LEGEND_LEFT_PADDING + LEGEND_SWATCH_WIDTH + LEGEND_TEXT_GAP
        legend_top = h - h_offset
        row_height = h_offset / 2
        for idx, label in enumerate(("Raw", "Filtered")):
            legend_y = legend_top + (idx + 0.5) * row_height + TEXT_FONT_SIZE / 2
            self.add(label, legend_x, legend_y, align="left")

    def draw(self) -> None:
        for text, x, y, align in self.texts:
            if align == "center":
                w = self.text_width(text)
                x -= w / 2
            if align == "right":
                w = self.text_width(text)
                x -= w
            for c in text:
                character = self.characters[c]
                if character.texture is not None:
                    character.texture.use(0)
                    self.set_geometry(
                        x,
                        y + (character.height - character.bearing_y) / TEXT_SCALE,
                        character.width / TEXT_SCALE,
                        character.height / TEXT_SCALE,
                    )
                    self._vao.render()
                x += (character.advance >> 6) / TEXT_SCALE

    def release(self) -> None:
        for character in self.characters.values():
            if character.texture is not None:
                character.texture.release()
        self._prog.release()
        self._buffer.release()
        self._vao.release()
        self._logger.info("TEXT: ModernGL GPU resources released")
