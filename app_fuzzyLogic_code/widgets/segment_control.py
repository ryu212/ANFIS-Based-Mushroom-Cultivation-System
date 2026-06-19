from PyQt5.QtCore import pyqtSignal, Qt
from PyQt5.QtWidgets import QWidget, QHBoxLayout, QPushButton, QSizePolicy


class SegmentControl(QWidget):
    changed = pyqtSignal(int)

    def __init__(self, labels, styles=None, parent=None):
        super().__init__(parent)
        # Reusable segmented control for ON/OFF and mode toggles.
        self._buttons = []
        self._value = 0
        self._readonly = False
        self._styles = styles or [("#DBEAFE", "#1D4ED8")] * len(labels)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        for idx, label in enumerate(labels):
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setObjectName("segmentButton")
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            btn.setMinimumHeight(36)
            btn.clicked.connect(lambda _=False, i=idx: self.setValue(i, emit=True))
            self._buttons.append(btn)
            layout.addWidget(btn)

        self._refresh()

    def value(self):
        return self._value

    def setValue(self, idx, emit=False):
        # Block user-triggered changes in read-only mode but still allow programmatic updates.
        if self._readonly and emit:
            return
        if idx < 0 or idx >= len(self._buttons):
            return
        self._value = idx
        self._refresh()
        if emit:
            self.changed.emit(idx)

    def setReadOnly(self, readonly):
        # Prevent user interaction while keeping visual state visible.
        self._readonly = readonly
        for btn in self._buttons:
            btn.setFocusPolicy(Qt.NoFocus if readonly else Qt.StrongFocus)
        self._refresh()

    def _refresh(self):
        # Apply active/inactive style for each segment button.
        for idx, btn in enumerate(self._buttons):
            active = idx == self._value
            if not self.isEnabled():
                btn.setStyleSheet(
                    "QPushButton { background-color: #EDF2F7; color: #718096; "
                    "border: 1px solid #CBD5E0; border-radius: 8px; font-size: 12px; "
                    "font-weight: 600; padding: 8px 4px; }"
                )
                continue

            if active:
                bg, fg = self._styles[idx]
                border = "#00000020" if not self._readonly else "#94A3B8"
                btn.setStyleSheet(
                    f"QPushButton {{ background-color: {bg}; color: {fg}; "
                    f"border: 1px solid {border}; border-radius: 8px; "
                    f"font-size: 12px; font-weight: 700; padding: 8px 4px; }}"
                )
            else:
                inactive_bg = "#EDF2F7"
                inactive_fg = "#718096" if not self._readonly else "#64748B"
                btn.setStyleSheet(
                    f"QPushButton {{ background-color: {inactive_bg}; color: {inactive_fg}; "
                    "border: 1px solid #00000020; border-radius: 8px; font-size: 12px; "
                    "font-weight: 600; padding: 8px 4px; }"
                )
