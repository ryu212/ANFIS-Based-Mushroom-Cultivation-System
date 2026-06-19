import sys
from pathlib import Path

from PyQt5.QtWidgets import QApplication

from ui.main_window import MainWindow

from services.mqtt_service import MQTTService

from services.database_service import (
    DatabaseService
)
from models.sensor_model import SensorModel

from models.system_state_model import (
    SystemStateModel
)


def resource_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    return Path(__file__).resolve().parent


def main():
    base_dir = resource_dir()

    # =========================================
    # QT APPLICATION
    # =========================================

    app = QApplication(
        sys.argv
    )

    # =========================================
    # LOAD STYLE
    # =========================================

    with open(
        base_dir / "styles" / "dark.css",
        "r",
        encoding="utf-8"
    ) as f:

        app.setStyleSheet(
            f.read()
        )

    # =========================================
    # SERVICES
    # =========================================

    mqtt_service = MQTTService()
    db_service = DatabaseService()

    # =========================================
    # LOAD INITIAL STATE
    # =========================================

    # Ignore old persisted actuator state at boot.
    # Start clean and wait for first sensor packet.
    initial_state = {
        "Pump_Volume": 0,
        "Pump_Running": False,
        "Light": "OFF",
        "Fan": "OFF",
        "Mode": "MANUAL",
        "Stage": 0,
    }

    # =========================================
    # MODELS
    # =========================================

    # Start from 0.0 and wait for first broker packet.
    sensor_model = SensorModel()

    system_model = SystemStateModel(
        initial_state
    )
    # =========================================
    # MQTT -> SENSOR MODEL
    # =========================================

    mqtt_service.sensor_received.connect(
        sensor_model.update
    )


    # Keep MANUAL at boot to avoid unintended AUTO control before first sensor packet.
    system_model.set_mode("MANUAL")

    # =========================================
    # MQTT CONNECT
    # =========================================

    mqtt_service.connect()

    # =========================================
    # MAIN WINDOW
    # =========================================

    window = MainWindow(
        mqtt_service,
        sensor_model,
        system_model,
        db_service        
    )

    window.showMaximized()

    sensor_model.updated.emit()

    # =========================================
    # QT LOOP
    # =========================================

    sys.exit(
        app.exec_()
    )


if __name__ == "__main__":

    main()
