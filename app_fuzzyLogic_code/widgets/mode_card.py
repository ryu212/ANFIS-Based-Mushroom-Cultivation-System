from PyQt5.QtWidgets import QButtonGroup, QFrame, QLabel, QRadioButton, QVBoxLayout

from widgets.segment_control import SegmentControl


class ModeCard(QFrame):
    def __init__(self):
        super().__init__()

        layout = QVBoxLayout(self)
        self.setObjectName("controlCard")

        title = QLabel("Chế độ vận hành")
        title.setObjectName("cardTitle")

        self.auto = QRadioButton("Tự động")
        self.manual = QRadioButton("Thủ công")
        self.auto.setChecked(True)

        self.group = QButtonGroup()
        self.group.addButton(self.auto)
        self.group.addButton(self.manual)

        self.segment = SegmentControl(
            ["TỰ ĐỘNG", "THỦ CÔNG"],
            styles=[("#C6F6D5", "#22543D"), ("#C6F6D5", "#22543D")],
        )
        self.segment.setValue(0)
        self.segment.changed.connect(self._on_segment_changed)
        self.auto.toggled.connect(self._on_radio_changed)
        self.manual.toggled.connect(self._on_radio_changed)

        self.auto.hide()
        self.manual.hide()

        layout.addWidget(title)
        layout.addWidget(self.segment)

    def _on_segment_changed(self, idx):
        if idx == 0:
            self.auto.setChecked(True)
        else:
            self.manual.setChecked(True)

    def _on_radio_changed(self):
        if self.auto.isChecked():
            self.segment.setValue(0)
        else:
            self.segment.setValue(1)
