from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout


class PumpCard(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("controlCard")

        root = QVBoxLayout(self)
        root.setContentsMargins(6, 6, 6, 6)
        root.setSpacing(10)

        title = QLabel("Bơm nước")
        title.setObjectName("cardTitle")
        root.addWidget(title)

        row = QHBoxLayout()
        row.setSpacing(12)
        root.addLayout(row)

        # Left area: water volume editor.
        left_box = QFrame()
        left_box.setObjectName("pumpPane")
        left_layout = QVBoxLayout(left_box)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)

        self.spin = QSpinBox()
        self.spin.setRange(0, 2000)
        self.spin.setSuffix(" ml")
        self.spin.setObjectName("pumpSpin")
        self.spin.setAlignment(Qt.AlignCenter)
        left_layout.addWidget(self.spin)

        # Right area: pump action and running status.
        self.action_pane = QFrame()
        self.action_pane.setObjectName("pumpPane")
        right_layout = QVBoxLayout(self.action_pane)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        self.button = QPushButton("Bật bơm")
        self.button.setObjectName("pumpActionButton")
        right_layout.addWidget(self.button)

        row.addWidget(left_box, 1)
        row.addWidget(self.action_pane, 1)
        self.setMinimumHeight(145)

    def set_running(self, is_running: bool):
        self.button.setProperty("running", is_running)
        self.action_pane.setProperty("running", is_running)
        if is_running:
            self.button.setText("Đang bơm")
            self.button.setEnabled(False)
        else:
            self.button.setText("Bật bơm")
            self.button.setEnabled(True)
        self.button.style().unpolish(self.button)
        self.button.style().polish(self.button)
        self.action_pane.style().unpolish(self.action_pane)
        self.action_pane.style().polish(self.action_pane)
