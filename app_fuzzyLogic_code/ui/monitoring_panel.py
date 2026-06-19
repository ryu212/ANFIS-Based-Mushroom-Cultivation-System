from PyQt5.QtWidgets import (
    QFrame,
    QLabel,
    QVBoxLayout,
    QHBoxLayout
)

from widgets.chart_card import ChartCard


class MonitoringPanel(QFrame):

    def __init__(
        self,
        sensor_model
    ):

        super().__init__()
        self.sensor_model = sensor_model

        layout = QVBoxLayout(self)
        self.setObjectName("monitoringPanel")

        title = QLabel("Giám sát môi trường")
        title.setObjectName("panelTitle")

        self.temp_card = ChartCard("Nhiệt độ", "°C", "#FF5252")
        self.hum_card = ChartCard("Độ ẩm khí", "%", "#40C4FF")
        self.soil_card = ChartCard("Độ ẩm rơm", "%", "#69F0AE")

        layout.addWidget(title)
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(self.temp_card)
        row.addWidget(self.hum_card)
        row.addWidget(self.soil_card)
        layout.addLayout(row)

        self.sensor_model.updated.connect(self.refresh_ui)

    def refresh_ui(self):
        self.temp_card.update_value(self.sensor_model.temperature)
        self.hum_card.update_value(self.sensor_model.humidity)
        self.soil_card.update_value(self.sensor_model.soil_moisture)
