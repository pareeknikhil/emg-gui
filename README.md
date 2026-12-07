<h1 align="center">
  <img src="https://raw.githubusercontent.com/pareeknikhil/emg-gui/main/docs/diagrams/ability-logo.svg" alt="Ability logomark" height="160">
  <br>
  EMG-GUI
  <br>
  <a href="https://pypi.org/project/emg-gui/"><img alt="Python versions" src="https://img.shields.io/pypi/pyversions/emg-gui?logo=python&amp;logoColor=FFE873&amp;v=2"></a>
  <a href="https://pypi.org/project/emg-gui/"><img alt="PyPI version" src="https://img.shields.io/pypi/v/emg-gui"></a>
  <a href="https://pepy.tech/project/emg-gui"><img alt="Monthly PyPI downloads" src="https://api.pepy.tech/personalized-badge/emg-gui?period=MONTH&amp;units=INTERNATIONAL_SYSTEM&amp;left_color=GREY&amp;right_color=BLUE&amp;left_text=pypi%20downloads%2Fmonth"></a>
  <a href="https://pepy.tech/project/emg-gui"><img alt="Total PyPI downloads" src="https://api.pepy.tech/personalized-badge/emg-gui?period=TOTAL&amp;units=INTERNATIONAL_SYSTEM&amp;left_color=GREY&amp;right_color=BLUE&amp;left_text=pypi%20downloads"></a>
  <a href="https://github.com/pareeknikhil/emg-gui/releases"><img alt="GitHub release downloads" src="https://badgen.net/github/assets-dl/pareeknikhil/emg-gui/total?label=github%20downloads&amp;color=yellow"></a>
</h1>

<p align="center">
  <em>Real-time acquisition and visualization of OpenBCI EMG signals with Python</em>
</p>

EMG-GUI is an open-source, multithreaded [Python package](https://pypi.org/project/emg-gui/) for real-time EMG signal processing, visualization and data acquisition. It enables researchers to inspect raw and filtered waveforms alongside live spectrograms, helping identify signal quality issues during recording rather than during offline preprocessing.

Designed to prioritize recording integrity, EMG-GUI uses GPU-accelerated rendering for high-quality, low-latency visualization. Its architecture adapts to available computational resources, allowing acquisition and recording to continue independently even when visualization slows down.

<p align="center">
  <img src="https://raw.githubusercontent.com/pareeknikhil/emg-gui/main/docs/diagrams/emg-preview.webp" alt="EMG-GUI displaying raw and filtered EMG traces alongside a live spectrogram" width="900">
</p>

## Contents

- [Features](#1-features)
- [Installation](#2-installation)
- [Hello World with synthetic data](#3-hello-world-with-synthetic-data)
- [How EMG-GUI works](#4-how-emg-gui-works)
- [Contributing](#5-contributing)
  - [Planned Features](https://github.com/pareeknikhil/emg-gui/blob/main/CONTRIBUTING.md#planned-features)
  - [Tech Debt](https://github.com/pareeknikhil/emg-gui/blob/main/CONTRIBUTING.md#tech-debt)
- [Acknowledgements](#6-acknowledgements)
- [Videos](#videos)

## 1. Features

| Explore and record                                                                                                                    | Design and integration                                                                                                                                                                     |
| :------------------------------------------------------------------------------------------------------------------------------------ | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Live signal processing.** Inspect raw and filtered waveforms on a shared per-channel amplitude scale during recording.              | **Automatic scaling and layout.** Waveforms scale automatically, and channel plots adapt to the window size.                                                                               |
| **Per-channel spectrograms.** Observe changing frequency content alongside each channel’s waveform.                                   | **GPU-accelerated rendering.** High-quality, low-latency visualization using ModernGL, OpenGL 3.3 and custom GLSL shaders.                                                                 |
| **Recording and movement markers.** Save raw EMG with movement start/stop markers in CSV format.                                      | **Python-configured desktop GUI.** Launch from your own script on Windows, macOS, or Linux.                                                                                                |
| **Playback and hardware-free demos.** Replay compatible recordings, explore bundled samples, or use synthetic data.                   | **Decoupled acquisition and visualization.** Independent acquisition and recording reduce the risk of data loss caused by visualization slowdowns.                                         |
| **OpenBCI support.** Configure Cyton, Cyton Daisy, or Ganglion, with channel counts and sampling rates taken from the selected board. | **Resource-adaptive visualization.** Self-paced processing and rendering adapt to available computational resources, preventing visualization backlogs and avoiding redundant computation. |
| **Recording timer and dataset organization.** Monitor recording duration and organize recordings by activity and dataset split.       | **Extensible architecture.** A common data-source interface provides a foundation for integrating additional biosignal acquisition devices.                                                |

## 2. Installation

**Requirement:** Python 3.9, 3.10, 3.11, 3.12, 3.13, or 3.14.

Choose your operating system and follow the steps in order.

<details>
<summary><strong>🍎 macOS</strong></summary>

1. **Install EMG-GUI:**

   ```bash
   pip install emg-gui
   ```

</details>

<details>
<summary><strong>🪟 Windows</strong></summary>

1. **Install EMG-GUI in PowerShell:**

   ```powershell
   pip install emg-gui
   ```

</details>

<details>
<summary><strong>🐧 Linux — Ubuntu / Debian</strong></summary>

1. **Install the system dependencies.** For Debian and Ubuntu:

   ```bash
   sudo apt update
   sudo apt install \
     libgl-dev \
     libegl-dev \
     libxcb-icccm4 \
     libxcb-keysyms1 \
     libxcb-xinerama0 \
     libxcb-xkb1 \
     libxkbcommon-x11-0
   ```

2. **Install EMG-GUI:**

   ```bash
   pip install emg-gui
   ```

</details>

<br>

> **Graphics troubleshooting:** If the application reports an OpenGL context
> error, check that your graphics driver provides OpenGL 3.3 or later.

## 3. Hello world with synthetic data

This example opens raw and filtered EMG traces alongside a live spectrogram.
Run it with Python, then click **Start** under **Streaming** to begin. Close the window to exit.

[Source: examples/synthetic_board.py](https://github.com/pareeknikhil/emg-gui/blob/main/examples/synthetic_board.py)

```python
from emg_gui import (
    ConsoleLogger, EMGVisualizerWindow, MainsFrequency,
    OpenBCIBoard, OpenBCIBoardType, OpenBCIConfig,
)


def main():
    logger = ConsoleLogger()
    board = None
    try:
        config = OpenBCIConfig(board_type=OpenBCIBoardType.SYNTHETIC)
        board = OpenBCIBoard(logger=logger, config=config)
        EMGVisualizerWindow.run(
            logger=logger, board=board, mains_frequency=MainsFrequency.FIFTY_HZ
        )
    finally:
        if board is not None:
            board.release()
        logger.release()


if __name__ == "__main__":
    main()
```

## 4. How EMG-GUI works

EMG-GUI decouples data acquisition and recording from signal processing and visualization through a multithreaded publisher–consumer architecture.

The sensor worker continuously acquires and records raw samples while publishing rolling snapshots. The main GUI thread consumes the latest snapshot through atomic reference exchange, performs signal processing on the CPU and renders the results on the GPU.

Visualization is self-paced, allowing slower systems to skip intermediate snapshots rather than accumulate a processing backlog. This reduces the dependency of data acquisition and recording on visualization performance.

<p align="center">
  <img src="https://raw.githubusercontent.com/pareeknikhil/emg-gui/main/docs/diagrams/runtime-architecture.svg" alt="EMG-GUI runtime architecture showing decoupled acquisition, recording, atomic snapshot exchange, CPU signal processing and self-paced GPU rendering." width="850">
</p>

**A skipped visualization frame does not inherently mean a skipped recorded sample.**

See the [user guide](https://github.com/pareeknikhil/emg-gui/blob/main/docs/user_guide.md)
for the detailed architecture, thread model and API reference.

## 5. Contributing

Contributions are welcome! See [CONTRIBUTING.md](https://github.com/pareeknikhil/emg-gui/blob/main/CONTRIBUTING.md) for the development and linting workflow,
[planned features](https://github.com/pareeknikhil/emg-gui/blob/main/CONTRIBUTING.md#planned-features), and
[tech debt](https://github.com/pareeknikhil/emg-gui/blob/main/CONTRIBUTING.md#tech-debt).

Report reproducible problems through
[GitHub Issues](https://github.com/pareeknikhil/emg-gui/issues), including your
operating system, Python and package versions, and the full error output.

---

## 6. Acknowledgements

### 6.1 BrainFlow

This project uses [BrainFlow](https://brainflow.readthedocs.io/en/stable/) for
biosignal acquisition and hardware integration. BrainFlow provides a uniform
API for acquiring, parsing, and analyzing EEG, EMG, ECG, and other biosensor
data across a wide range of supported boards, including OpenBCI devices.
BrainFlow is distributed under the
[MIT License](https://github.com/brainflow-dev/brainflow/blob/master/LICENSE).

### 6.2 ModernGL Spectrogram

This project uses
[nickcercone/spectrogram](https://github.com/nickcercone/spectrogram) as a
reference for parts of its ModernGL spectrogram rendering implementation. The
referenced project demonstrates real-time audio spectrogram visualization
using ModernGL and is distributed under the
[MIT License](https://github.com/nickcercone/spectrogram/blob/main/LICENCE).

### 6.3 Text Rendering

This project adapts the code in
[How to render text with PyOpenGL?](https://stackoverflow.com/questions/63836707/how-to-render-text-with-pyopengl)
by exiled (question) and Rabbid76 (answer) for its ModernGL text renderer.
The referenced contributions demonstrate text rendering with PyOpenGL and are
distributed under the
[CC BY-SA 4.0 License](https://creativecommons.org/licenses/by-sa/4.0/).

## Videos

Watch demos and tutorials on [EMG-GUI on YouTube](https://www.youtube.com/@emg-gui).
