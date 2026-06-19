from collections import deque
from datetime import datetime

import pyqtgraph as pg
from PyQt5.QtWidgets import QFrame, QLabel, QSizePolicy, QVBoxLayout


class TimeAxisItem(pg.AxisItem):
    def tickStrings(self, values, scale, spacing):
        return [datetime.fromtimestamp(v).strftime("%H:%M") for v in values]


class ChartCard(QFrame):
    def __init__(self, title, unit, color):
        super().__init__()
        self.unit = unit
        self.x_data = deque(maxlen=100)
        self.y_data = deque(maxlen=100)

        layout = QVBoxLayout(self)
        self.setObjectName("chartCard")

        self.title_label = QLabel(title)
        self.value_label = QLabel(f"{title} hiện tại: -- {unit}")
        self.value_label.setObjectName("chartValueLabel")
        if "Nhiệt" in title:
            self.value_label.setProperty("dataType", "temp")
        elif "khí" in title:
            self.value_label.setProperty("dataType", "humi")
        else:
            self.value_label.setProperty("dataType", "soil")

        axis = TimeAxisItem(orientation="bottom")
        self.plot_widget = pg.PlotWidget(axisItems={"bottom": axis})
        self.plot_widget.setMinimumHeight(190)
        self.plot_widget.setMaximumHeight(230)
        self.plot_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.plot_widget.setBackground("transparent")
        self.plot_widget.showGrid(x=True, y=True)

        self.curve = self.plot_widget.plot(pen=pg.mkPen(color=color, width=2))
        self.hover_marker = pg.ScatterPlotItem(
            size=9,
            brush=pg.mkBrush(color),
            pen=pg.mkPen("#0f172a", width=1),
        )
        self.hover_label = pg.TextItem(
            color="#0f172a",
            fill=pg.mkBrush(255, 255, 255, 230),
            border=pg.mkPen("#94a3b8"),
            anchor=(0, 1),
        )
        self.hover_marker.hide()
        self.hover_label.hide()
        self.plot_widget.addItem(self.hover_marker)
        self.plot_widget.addItem(self.hover_label)
        self.mouse_proxy = pg.SignalProxy(
            self.plot_widget.scene().sigMouseMoved,
            rateLimit=30,
            slot=self._on_mouse_moved,
        )

        layout.addWidget(self.title_label)
        layout.addWidget(self.plot_widget)
        layout.addWidget(self.value_label)

    def update_value(self, value):
        timestamp = datetime.now().timestamp()
        self.x_data.append(timestamp)
        self.y_data.append(value)
        self.curve.setData(list(self.x_data), list(self.y_data))
        self.value_label.setText(f"{self.title_label.text()} hiện tại: {value:.1f} {self.unit}")
    def _on_mouse_moved(self, event):
        if not self.x_data:
            self.hover_marker.hide()
            self.hover_label.hide()
            return

        pos = event[0]
        plot_item = self.plot_widget.getPlotItem()
        view_box = plot_item.vb

        if not plot_item.sceneBoundingRect().contains(pos):
            self.hover_marker.hide()
            self.hover_label.hide()
            return

        mouse_point = view_box.mapSceneToView(pos)
        target_x = mouse_point.x()
        x_values = list(self.x_data)
        y_values = list(self.y_data)
        nearest_index = min(
            range(len(x_values)),
            key=lambda index: abs(x_values[index] - target_x)
        )
        nearest_x = x_values[nearest_index]
        nearest_y = y_values[nearest_index]
        time_text = datetime.fromtimestamp(nearest_x).strftime("%H:%M:%S")

        self.hover_marker.setData([nearest_x], [nearest_y])
        self.hover_label.setText(f"{time_text}\n{nearest_y:.1f} {self.unit}")
        self.hover_label.setPos(nearest_x, nearest_y)
        self.hover_marker.show()
        self.hover_label.show()
