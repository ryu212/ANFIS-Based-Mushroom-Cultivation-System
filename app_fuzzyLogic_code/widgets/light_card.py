from PyQt5.QtWidgets import QComboBox, QFrame, QLabel, QVBoxLayout

from widgets.segment_control import SegmentControl


class LightCard(QFrame):
    def __init__(self):
        super().__init__()

        layout = QVBoxLayout(self)
        self.setObjectName("controlCard")

        title = QLabel("Đèn chiếu sáng")
        title.setObjectName("cardTitle")

        self.combo = QComboBox()
        self.combo.addItems(["OFF", "LOW", "HIGH"])

        self.segment = SegmentControl(
            ["Tắt", "Mức 1", "Mức 2"],
            styles=[
                ("#FED7D7", "#742A2A"),
                ("#FEFCBF", "#744210"),
                ("#FEEBC8", "#7B341E"),
            ],
        )
        self.segment.changed.connect(self._on_segment_changed)
        self.combo.currentTextChanged.connect(self._on_combo_changed)
        self.combo.hide()

        layout.addWidget(title)
        layout.addWidget(self.segment)

    def _on_segment_changed(self, idx):
        if idx == 0:
            self.combo.setCurrentText("OFF")
        elif idx == 1:
            self.combo.setCurrentText("LOW")
        else:
            self.combo.setCurrentText("HIGH")

    def _on_combo_changed(self, value):
        mapping = {"OFF": 0, "LOW": 1, "HIGH": 2}
        self.segment.setValue(mapping.get(value, 0))
