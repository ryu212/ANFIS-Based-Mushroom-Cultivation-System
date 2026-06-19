from PyQt5.QtWidgets import QFrame, QLabel, QHBoxLayout


class StatusBadge(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("statusBadge")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(10)
        self.dot = QLabel("•")
        self.dot.setObjectName("statusDot")
        self.text = QLabel("Đang chờ dữ liệu cảm biến từ broker")
        self.text.setObjectName("statusBadgeText")
        layout.addWidget(self.dot)
        layout.addWidget(self.text, 1)

    def set_text(self, message):
        self.text.setText(message)
