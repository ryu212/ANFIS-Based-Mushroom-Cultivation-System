from PyQt5.QtCore import QObject, pyqtSignal
import time


class SensorModel(QObject):

    updated = pyqtSignal()

    def __init__(self, initial_state: dict = None):
        super().__init__()

        self.temperature = 0.0
        self.humidity = 0.0
        self.soil_moisture = 0.0
        self.has_received_data = False
        self.min_emit_interval_sec = 0.5
        self._last_emit_time = 0.0

        # =====================================
        # INIT FROM DB IF EXISTS
        # =====================================

        if initial_state:
            print("INIT SENSOR MODEL:", initial_state)
            self.temperature = float(initial_state.get("Temperature", 0))
            self.humidity = float(initial_state.get("Humidity", 0))
            self.soil_moisture = float(initial_state.get("Soil_Moisture", 0))
            self.has_received_data = True

        self.updated.emit()
        print("INIT:", self.temperature, self.humidity, self.soil_moisture)

    def update(self, payload):

        self.temperature = float(payload.get("Temperature", 0))
        self.humidity = float(payload.get("Humidity", 0))
        self.soil_moisture = float(payload.get("Soil_Moisture", 0))
        self.has_received_data = True

        now = time.monotonic()
        if now - self._last_emit_time >= self.min_emit_interval_sec:
            self._last_emit_time = now
            self.updated.emit()
