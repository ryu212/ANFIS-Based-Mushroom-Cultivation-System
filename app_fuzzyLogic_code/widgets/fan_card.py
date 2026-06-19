from PyQt5.QtWidgets import QComboBox, QFrame, QLabel, QVBoxLayout

from widgets.segment_control import SegmentControl


class FanCard(QFrame):
    def __init__(self):
        super().__init__()

        layout = QVBoxLayout(self)
        self.setObjectName("controlCard")

        title = QLabel("Quạt")
        title.setObjectName("cardTitle")

        self.combo = QComboBox()
        self.combo.addItems(["OFF", "ON"])

        self.segment = SegmentControl(
            ["Tắt", "Bật"],
            styles=[("#FED7D7", "#742A2A"), ("#C6F6D5", "#22543D")],
        )
        self.segment.changed.connect(self._on_segment_changed)
        self.combo.currentTextChanged.connect(self._on_combo_changed)
        self.combo.hide()

        layout.addWidget(title)
        layout.addWidget(self.segment)

    def _on_segment_changed(self, idx):
        self.combo.setCurrentText("OFF" if idx == 0 else "ON")

    def _on_combo_changed(self, value):
        self.segment.setValue(0 if value == "OFF" else 1)
