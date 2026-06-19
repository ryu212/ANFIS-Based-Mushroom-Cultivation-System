from PyQt5.QtWidgets import QMessageBox

from controllers.safety_confirmation import SafetyConfirmationService


class DashboardController:
    def __init__(
        self,
        dashboard_panel,
        system_model,
        sensor_model,
        fuzzy_estimator,
        mode_controller,
        manual_controller,
    ):
        self.dashboard = dashboard_panel
        self.system_model = system_model
        self.sensor_model = sensor_model
        self.fuzzy_estimator = fuzzy_estimator
        self.mode_controller = mode_controller
        self.manual_controller = manual_controller
        self.safety_confirmation = SafetyConfirmationService(sensor_model)
        self._reverting_fan = False
        self._reverting_light = False
        self.bind_events()

    def bind_events(self):
        self.dashboard.mode_card.auto.toggled.connect(self.on_mode_changed)
        self.dashboard.mode_card.manual.toggled.connect(self.on_mode_changed)
        self.dashboard.pump_card.button.clicked.connect(self.on_pump_clicked)
        self.dashboard.fan_card.combo.currentTextChanged.connect(self.on_fan_changed)
        self.dashboard.light_card.combo.currentTextChanged.connect(self.on_light_changed)

    def on_mode_changed(self):
        if self.dashboard.mode_card.auto.isChecked():
            self.mode_controller.set_auto()
        else:
            self.mode_controller.set_manual()

    def on_pump_clicked(self):
        volume_ml = self.dashboard.pump_card.spin.value()
        if self.system_model.mode == "MANUAL":
            if volume_ml <= 0:
                QMessageBox.warning(
                    self.dashboard,
                    "Thiếu thể tích bơm",
                    "Giá trị đang là 0 ml. Vui lòng tăng thể tích nước trước khi bật bơm.",
                )
                return

            recommended_ml = None
            if self.sensor_model and self.sensor_model.has_received_data:
                recommended_ml, _ = self.fuzzy_estimator.estimate(
                    {
                        "temperature": self.sensor_model.temperature,
                        "humidity": self.sensor_model.humidity,
                        "soil_moisture": self.sensor_model.soil_moisture,
                    }
                )

            if not self.safety_confirmation.confirm_if_risky(
                self.dashboard,
                "Bật bơm",
                requested_volume_ml=volume_ml,
                recommended_volume_ml=recommended_ml,
            ):
                return
        self.manual_controller.pump(volume_ml)

    def on_fan_changed(self, value):
        if self._reverting_fan:
            return

        if self.system_model.mode == "MANUAL":
            action_name = "Quạt OFF" if value == "OFF" else "Quạt ON"
            if not self.safety_confirmation.confirm_if_risky(self.dashboard, action_name):
                self._reverting_fan = True
                self.dashboard.fan_card.combo.setCurrentText(self.system_model.fan)
                self._reverting_fan = False
                return
        self.manual_controller.set_fan(value)

    def on_light_changed(self, value):
        if self._reverting_light:
            return

        if self.system_model.mode == "MANUAL":
            action_name = "Đèn OFF" if value == "OFF" else "Đèn ON"
            if not self.safety_confirmation.confirm_if_risky(self.dashboard, action_name):
                self._reverting_light = True
                self.dashboard.light_card.combo.setCurrentText(self.system_model.light)
                self._reverting_light = False
                return
        self.manual_controller.set_light(value)

    # Stage card removed by request.
