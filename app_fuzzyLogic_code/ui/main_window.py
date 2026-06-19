from PyQt5.QtCore import Qt
from pathlib import Path
from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QLabel,
)

from controllers.auto_controller import AutoController
from ui.monitoring_panel import (
    MonitoringPanel
)

from ui.dashboard_panel import (
    DashboardPanel
)

from services.command_service import (
    CommandService
)

from controllers.dashboard_controller import (
    DashboardController
)
from controllers.mode_controller import (
    ModeController
)
from controllers.manual_controller import (
    ManualController
)
from services.pump_service import (
    PumpService
)
from logic.fuzzy_estimator import FuzzyEstimator
from logic.if_else_control_punp import IfElseFuzzyIrrigation


class MainWindow(QMainWindow):

    def __init__(
        self,
        mqtt_service,
        sensor_model,
        system_model,
        database_service,
    ):

        super().__init__()

        screen = QApplication.primaryScreen().availableGeometry()
        width = min(1400, screen.width() - 80)
        height = min(900, screen.height() - 80)
        self.resize(width, height)
        self.setMinimumSize(1180, 760)

        self.setWindowTitle(
            "MushroomSense Dashboard"
        )

        central = QWidget()
        central.setObjectName("mainRoot")

        root = QVBoxLayout(central)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(12)

        self.setCentralWidget(central)

        title_label = QLabel("MushroomSense Dashboard")
        title_label.setObjectName("mainTitle")
        title_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        root.addWidget(title_label, 0)

        self.monitoring_panel = (
            MonitoringPanel(
                sensor_model
            )
        )

        self.dashboard_panel = (
            DashboardPanel(
                system_model,
                sensor_model
            )
        )
        # Let both sections stretch smoothly to avoid dead space.
        root.addWidget(self.monitoring_panel, 1)
        root.addWidget(self.dashboard_panel, 1)
        self.command_service = (
            CommandService(
                mqtt_service,
                system_model,
                database_service
            )
        )
        self.pump_service = (
            PumpService(
                mqtt_service,
                system_model,
                database_service
            )
         )
        self.auto_controller = (
            AutoController(
                sensor_model,
                system_model,
                self.pump_service,
                self.command_service
            )
        )
        self.anfis_fuzzy = self.auto_controller.fuzzy
        self.if_else_fuzzy = IfElseFuzzyIrrigation()
        parameter_file = Path(self.auto_controller.parameter_file)
        if parameter_file.exists():
            try:
                self.if_else_fuzzy.load_parameters(str(parameter_file))
            except Exception as e:
                print("[IF-ELSE] Load failed:", e)

        # Share the same ANFIS engine between AUTO logic and dashboard display.
        self.dashboard_panel.set_fuzzy_engine(self.anfis_fuzzy, "ANFIS")
        self.dashboard_panel.fuzzy_engine_changed.connect(self._set_fuzzy_engine)
        self.fuzzy_estimator = FuzzyEstimator(self.anfis_fuzzy, "ANFIS")
        self.mode_controller = ModeController(
            system_model,
            self.command_service,
            self.auto_controller,
            auto_mode_callback=self._use_anfis_engine
        )
        self.manual_controller = ManualController(
            system_model,
            self.command_service,
            self.pump_service
        )
        self.controller = (
            DashboardController(
                self.dashboard_panel,
                system_model,
                sensor_model,
                self.fuzzy_estimator,
                self.mode_controller,
                self.manual_controller

            )
        )
        # Small top-right badge showing MQTT connection state.
        self._mqtt_popup = QLabel(self)
        self._mqtt_popup.setObjectName("mqttPopup")
        self._mqtt_popup.setText("Đang kết nối MQTT...")
        self._mqtt_popup.resize(280, 42)
        self._mqtt_popup.show()

        mqtt_service.connected.connect(self._on_mqtt_connected)
        mqtt_service.disconnected.connect(self._on_mqtt_disconnected)
        self._position_mqtt_popup()

    def _set_fuzzy_engine(self, engine_mode):
        if engine_mode == "IF-ELSE":
            self._copy_fuzzy_parameters(self.anfis_fuzzy, self.if_else_fuzzy)
            fuzzy_engine = self.if_else_fuzzy
        else:
            engine_mode = "ANFIS"
            fuzzy_engine = self.anfis_fuzzy

        self.auto_controller.set_fuzzy_engine(fuzzy_engine, engine_mode)
        self.fuzzy_estimator.set_fuzzy_system(fuzzy_engine, engine_mode)
        self.dashboard_panel.set_fuzzy_engine(fuzzy_engine, engine_mode)

    def _use_anfis_engine(self):
        self._set_fuzzy_engine("ANFIS")

    def _copy_fuzzy_parameters(self, source, target):
        for name in (
            "alpha", "beta", "lam",
            "C11", "C12", "A1",
            "C21", "C22", "A2",
            "C31", "C32", "A3",
            "E_min", "E_max", "setpoint",
        ):
            setattr(target, name, getattr(source, name))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_mqtt_popup()

    def _position_mqtt_popup(self):
        # Keep popup pinned to top-right when window is resized.
        margin = 16
        width = self._mqtt_popup.width()
        self._mqtt_popup.move(self.width() - width - margin, margin)

    def _on_mqtt_connected(self, ok):
        if ok:
            self._mqtt_popup.setProperty("connected", True)
            self._mqtt_popup.setText("Đã kết nối MQTT")
        else:
            self._mqtt_popup.setProperty("connected", False)
            self._mqtt_popup.setText("Kết nối MQTT thất bại")
        self._mqtt_popup.style().unpolish(self._mqtt_popup)
        self._mqtt_popup.style().polish(self._mqtt_popup)

    def _on_mqtt_disconnected(self):
        self._mqtt_popup.setProperty("connected", False)
        self._mqtt_popup.setText("Mất kết nối MQTT")
        self._mqtt_popup.style().unpolish(self._mqtt_popup)
        self._mqtt_popup.style().polish(self._mqtt_popup)
