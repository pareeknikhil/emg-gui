import librosa
import matplotlib.cm as cm
import numpy as np

from emg_gui.config.constants import SPECTROGRAM_WINDOW, TIME_WINDOW_SAMPLES
from emg_gui.processing.window_functions import get_hann_window


class SpectrogramHistory:
    """Scrolling spectrogram columns for every EMG channel, independent of OpenGL."""

    _COLOR_MAP = cm.get_cmap(name="inferno")
    _HANN_WINDOW = get_hann_window(window_size=SPECTROGRAM_WINDOW, skew=True)
    _HANN_WINDOW.setflags(write=False)

    def __init__(self, number_of_emg_channels: int) -> None:
        self._frames = np.zeros(
            (
                number_of_emg_channels,
                SPECTROGRAM_WINDOW // 2 + 1,
                TIME_WINDOW_SAMPLES,
                3,
            ),
            dtype="u1",
        )

    @property
    def frames(self) -> np.ndarray:
        return self._frames

    def add(self, window: np.ndarray) -> None:
        slices = SpectrogramHistory._stft_slice(window)
        new_slice = SpectrogramHistory._stft_color(slices)
        self._frames[:, :, :-1, :] = self._frames[:, :, 1:, :]
        self._frames[:, :, -1, :] = new_slice

    def reset(self) -> None:
        self._frames.fill(0)

    @staticmethod
    def _stft_slice(window) -> np.ndarray:
        return np.fft.rfft(window * SpectrogramHistory._HANN_WINDOW, axis=1)

    @staticmethod
    def _stft_color(slices, min_db=-5, max_db=10):
        slices = librosa.amplitude_to_db(np.abs(slices))
        slices = slices.clip(min_db, max_db)
        slices = (slices - min_db) / (max_db - min_db)
        slices = SpectrogramHistory._COLOR_MAP(slices)
        slices = (slices * 255).astype("u1")
        return slices[:, :, :3]
