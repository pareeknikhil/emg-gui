from typing import Optional

import moderngl
import numpy as np
from PyQt5.QtGui import QSurfaceFormat
from PyQt5.QtWidgets import QOpenGLWidget
from typing_extensions import override

from emg_gui.config.constants import (
    EDGE_ARTIFACT_BUFFER,
    MAJOR_PIXEL_TICKS,
    MINOR_PIXEL_TICKS,
    SPECTROGRAM_WINDOW,
    TEXT_PIXEL_TICKS,
    TIME_WINDOW_SAMPLES,
)
from emg_gui.core.enums import MainsFrequency
from emg_gui.core.logger import Logger
from emg_gui.core.types import EMGArray
from emg_gui.processing.filter import filter_data
from emg_gui.processing.spectrogram_history import SpectrogramHistory
from emg_gui.visualizer.legend_renderer import LegendRenderer
from emg_gui.visualizer.spectrogram_renderer import SpectrogramRenderer
from emg_gui.visualizer.text_renderer import TextRenderer
from emg_gui.visualizer.ticks_renderer import TicksRenderer
from emg_gui.visualizer.time_series_renderer import TimeSeriesRenderer


class EMGOpenGLWidget(QOpenGLWidget):

    def __init__(
        self,
        logger: Logger,
        number_of_emg_channels: int,
        sampling_rate: int,
        mains_frequency: MainsFrequency,
    ) -> None:
        super().__init__()

        surface_format = QSurfaceFormat()
        surface_format.setVersion(3, 3)
        surface_format.setProfile(QSurfaceFormat.CoreProfile)
        surface_format.setSamples(4)
        surface_format.setDefaultFormat(surface_format)
        self.setFormat(surface_format)

        self._logger = logger
        self._number_of_emg_channels = number_of_emg_channels
        self._sampling_rate = sampling_rate
        self._noise_type = mains_frequency

        self._window_duration_sec = TIME_WINDOW_SAMPLES / sampling_rate

        self._spectrogram_history = SpectrogramHistory(number_of_emg_channels)

        self._blank_snapshot: EMGArray = np.zeros(
            (number_of_emg_channels, TIME_WINDOW_SAMPLES), dtype=np.float64
        )
        self._raw_snapshot = self._blank_snapshot
        self._filtered_snapshot = self._blank_snapshot
        self._last_snapshot_received: Optional[EMGArray] = None
        self._awaiting_paint = False

    @override
    def initializeGL(self) -> None:
        self._modern_gl_context = moderngl.create_context(require=330)
        self._modern_gl_context.enable(moderngl.BLEND)
        self._time_series = TimeSeriesRenderer(
            self._logger, self._number_of_emg_channels, self._modern_gl_context
        )
        self._spectrogram = SpectrogramRenderer(
            self._logger, self._number_of_emg_channels, self._modern_gl_context
        )
        self._major_ticks = TicksRenderer(
            self._logger,
            self._window_duration_sec,
            MAJOR_PIXEL_TICKS,
            self._modern_gl_context,
        )
        self._minor_ticks = TicksRenderer(
            self._logger,
            self._window_duration_sec * 10,
            MINOR_PIXEL_TICKS,
            self._modern_gl_context,
        )

        self._text = TextRenderer(
            self._logger,
            self._window_duration_sec,
            self._number_of_emg_channels,
            self._modern_gl_context,
        )

        self._legend = LegendRenderer(
            self._logger,
            self._modern_gl_context,
            self._text,
        )

        self._logger.info("OpenGL: Created opengl resources")

    @override
    def paintGL(self) -> None:
        self._awaiting_paint = False
        self._time_series.draw(self._raw_snapshot, self._filtered_snapshot)
        self._spectrogram.draw(self._spectrogram_history.frames)
        self._major_ticks.draw()
        self._minor_ticks.draw()
        self._text.draw()
        self._legend.draw()

    @override
    def resizeGL(self, w, h) -> None:
        self._time_series.size(w, h, 100, MAJOR_PIXEL_TICKS + TEXT_PIXEL_TICKS)
        self._spectrogram.size(w, h, 100, MAJOR_PIXEL_TICKS + TEXT_PIXEL_TICKS)
        self._major_ticks.size(w, h, 100, MAJOR_PIXEL_TICKS + TEXT_PIXEL_TICKS)
        self._minor_ticks.size(w, h, 100, MAJOR_PIXEL_TICKS + TEXT_PIXEL_TICKS)
        self._text.size(w, h, 100, MAJOR_PIXEL_TICKS + TEXT_PIXEL_TICKS)
        self._legend.size(w, h, 100, MAJOR_PIXEL_TICKS + TEXT_PIXEL_TICKS)
        self._logger.info(f"WINDOW: Size - {w} , {h}")

    def submit_snapshot(self, raw_snapshot: EMGArray) -> None:
        # One frame at a time: skip until the last one is painted and data is new.
        if self._awaiting_paint or raw_snapshot is self._last_snapshot_received:
            return
        filter_snapshot = raw_snapshot.copy()
        for count in range(self._number_of_emg_channels):
            filter_data(
                time_series=filter_snapshot[count, :],
                sampling_rate=self._sampling_rate,
                noise_type=self._noise_type,
            )
        filter_snapshot = filter_snapshot[:, EDGE_ARTIFACT_BUFFER:]
        self._spectrogram_history.add(filter_snapshot[:, -SPECTROGRAM_WINDOW:])
        self._raw_snapshot = raw_snapshot[:, EDGE_ARTIFACT_BUFFER:]
        self._filtered_snapshot = filter_snapshot
        self._last_snapshot_received = raw_snapshot
        self._awaiting_paint = True
        self.update()

    def reset(self) -> None:
        self._spectrogram_history.reset()
        self._raw_snapshot = self._blank_snapshot
        self._filtered_snapshot = self._blank_snapshot
        self.update()

    def release(self) -> None:
        self.makeCurrent()
        self._time_series.release()
        self._spectrogram.release()
        self._major_ticks.release()
        self._minor_ticks.release()
        self._legend.release()
        self._text.release()
        self._modern_gl_context.release()
        self._logger.info("OpenGL: Released openGL context")
        self.doneCurrent()
