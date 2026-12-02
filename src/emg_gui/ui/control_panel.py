from time import monotonic

from PyQt5.QtCore import QTimer, pyqtSignal, pyqtSlot
from PyQt5.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QLCDNumber,
    QPushButton,
    QVBoxLayout,
)

from emg_gui.acquisition.dataset_files import get_all_labels
from emg_gui.core.enums import DatasetSplit


class EMGControlPanel(QGroupBox):

    stream_request = pyqtSignal()
    record_request = pyqtSignal(str, str)
    marker_request = pyqtSignal()
    reset_request = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._control_layout = QVBoxLayout()
        self._add_widgets()
        self.setLayout(self._control_layout)

    def _add_widgets(self) -> None:
        self._stream_button = QPushButton("Start")
        self._stream_button.clicked.connect(lambda: self.stream_request.emit())

        streaming_group = QGroupBox("Streaming")
        streaming_layout = QVBoxLayout(streaming_group)
        streaming_layout.addWidget(self._stream_button)

        self._record_button = QPushButton("Record")
        self._record_button.clicked.connect(
            lambda: self.record_request.emit(
                self.selected_datasplit, self.selected_folder
            )
        )

        self._recording_time = QLCDNumber(5)
        self._recording_time.setSegmentStyle(QLCDNumber.SegmentStyle.Flat)
        self._recording_time.setMinimumHeight(100)
        self._recording_time.display("00:00")

        self._recording_started_at = 0.0
        self._recording_timer = QTimer(self)
        self._recording_timer.setInterval(1000)
        self._recording_timer.timeout.connect(
            lambda: self._display_recording_time(monotonic())
        )

        self._folders = QComboBox()
        self._folders.setCurrentIndex(-1)

        self._datasplit = QComboBox()
        self._datasplit.addItems(data_split.value for data_split in DatasetSplit)
        self._datasplit.setCurrentIndex(-1)
        self._datasplit.currentTextChanged.connect(self._update_dir_list_dropdown)

        self._marker_button = QPushButton("Mark Start")
        self._marker_button.clicked.connect(lambda: self.marker_request.emit())

        self._reset_button = QPushButton("Reset")
        self._reset_button.clicked.connect(lambda: self.reset_request.emit())

        recording_group = QGroupBox("Recording")
        recording_layout = QVBoxLayout(recording_group)

        selection_form = QFormLayout()
        selection_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        selection_form.addRow("Dataset Split", self._datasplit)
        selection_form.addRow("Activity", self._folders)

        recording_layout.addWidget(self._recording_time)
        recording_layout.addLayout(selection_form)
        recording_layout.addWidget(self._record_button)
        recording_layout.addWidget(self._marker_button)

        reset_group = QGroupBox("Reset")
        reset_layout = QVBoxLayout(reset_group)

        reset_layout.addWidget(self._reset_button)

        self._control_layout.setSpacing(16)

        self._control_layout.addWidget(streaming_group)
        self._control_layout.addWidget(recording_group)
        self._control_layout.addWidget(reset_group)
        self._control_layout.addStretch(1)

    @property
    def selected_datasplit(self) -> str:
        return self._datasplit.currentText()

    @property
    def selected_folder(self) -> str:
        return self._folders.currentText()

    @pyqtSlot(str)
    def set_stream_button_text(self, text: str) -> None:
        self._stream_button.setText(text)

    @pyqtSlot(str, float)
    def set_record_button_text(self, text: str, timestamp: float) -> None:
        self._record_button.setText(text)

        if text == "Recording":
            self._recording_started_at = timestamp
            self._recording_timer.start()
            self._display_recording_time(monotonic())
        else:
            self._recording_timer.stop()
            self._display_recording_time(self._recording_started_at)

    @pyqtSlot(str)
    def set_marker_button_text(self, text: str) -> None:
        self._marker_button.setText(text)

    @pyqtSlot(str)
    def set_reset_button_text(self, text: str) -> None:
        self._reset_button.setText(text)

    def _update_dir_list_dropdown(self, selected_datasplit) -> None:
        self._folders.blockSignals(True)
        self._folders.clear()
        self._folders.addItems(get_all_labels(selected_datasplit))
        self._folders.setCurrentIndex(-1)
        self._folders.blockSignals(False)

    def _display_recording_time(self, timestamp: float) -> None:
        seconds = int(timestamp - self._recording_started_at)
        minutes, seconds = divmod(seconds, 60)
        text = f"{minutes:02d}:{seconds:02d}"
        self._recording_time.setDigitCount(len(text))
        self._recording_time.display(text)
