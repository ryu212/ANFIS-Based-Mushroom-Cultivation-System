from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from logic.adaptive_fuzzy_logic import AdaptiveFuzzyIrrigation
from logic.system_recommendation import SystemRecommendationService
from widgets.fan_card import FanCard
from widgets.light_card import LightCard
from widgets.mode_card import ModeCard
from widgets.pump_card import PumpCard
from widgets.status_badge import StatusBadge


class DashboardPanel(QFrame):
    fuzzy_info_changed = pyqtSignal(float, float)
    fuzzy_engine_changed = pyqtSignal(str)

    def __init__(self, system_model, sensor_model=None):
        super().__init__()
        self.setObjectName("dashboardRoot")
        self.system_model = system_model
        self.sensor_model = sensor_model
        self.fuzzy_preview = AdaptiveFuzzyIrrigation()
        self.fuzzy_engine_mode = "ANFIS"
        self.recommendation_service = SystemRecommendationService()
        self.last_estimate_water_ml = 0

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(12)

        self.control_group = QGroupBox("THIẾT BỊ ĐIỀU KHIỂN")
        self.control_group.setObjectName("controlGroup")
        self.control_group.setMinimumWidth(260)
        left = QVBoxLayout(self.control_group)
        left.setContentsMargins(12, 18, 12, 12)
        left.setSpacing(10)
        self.fan_card = FanCard()
        self.light_card = LightCard()
        self.pump_card = PumpCard()
        left.addWidget(self.fan_card)
        left.addWidget(self.light_card)
        left.addWidget(self.pump_card)
        left.addStretch()

        self.system_group = QGroupBox("TÌNH TRẠNG HỆ THỐNG")
        self.system_group.setObjectName("systemGroup")
        self.system_group.setMinimumWidth(320)
        mid = QVBoxLayout(self.system_group)
        mid.setContentsMargins(12, 18, 12, 12)
        mid.setSpacing(10)
        self.status_badge = StatusBadge()
        self.system_message = QLabel("")
        self.system_message.setObjectName("detailLabel")
        self.system_message.setWordWrap(True)
        self.mode_card = ModeCard()
        mid.addWidget(self.status_badge)
        mid.addWidget(self.system_message)
        mid.addStretch(1)
        mid.addWidget(self.mode_card)

        self.info_group = QGroupBox("KẾT QUẢ PHÂN TÍCH FUZZY")
        self.info_group.setObjectName("infoGroup")
        self.info_group.setMinimumWidth(320)
        right = QVBoxLayout(self.info_group)
        right.setContentsMargins(14, 20, 14, 14)
        right.setSpacing(10)

        self.analysis_group = QFrame()
        self.analysis_group.setObjectName("analysisGroup")
        self.analysis_grid = QGridLayout(self.analysis_group)
        self.analysis_grid.setContentsMargins(10, 12, 10, 10)
        self.analysis_grid.setHorizontalSpacing(8)
        self.analysis_grid.setVerticalSpacing(8)

        self.fuzzy_now = QLabel("Fuzzy Output\n--")
        self.fuzzy_now.setObjectName("fuzzyResultLabel")
        self.estimate_now = QLabel("Estimate Water\n-- ml")
        self.estimate_now.setObjectName("estimateResultLabel")
        self.offset_now = QLabel("Offset\n--")
        self.offset_now.setObjectName("estimateResultLabel")
        self.evap_now = QLabel("Evap norm\n--")
        self.evap_now.setObjectName("estimateResultLabel")
        self.z_low_now = QLabel("Z low\n--")
        self.z_low_now.setObjectName("estimateResultLabel")
        self.z_med_now = QLabel("Z medium\n--")
        self.z_med_now.setObjectName("estimateResultLabel")
        self.z_high_now = QLabel("Z high\n--")
        self.z_high_now.setObjectName("estimateResultLabel")
        self.error_now = QLabel("Adaptive error\n--")
        self.error_now.setObjectName("estimateResultLabel")

        self.fuzzy_labels = [
            self.fuzzy_now,
            self.estimate_now,
            self.offset_now,
            self.evap_now,
            self.z_low_now,
            self.z_med_now,
            self.z_high_now,
            self.error_now,
        ]

        self._set_anfis_debug_layout()
        self.anfis_button = QPushButton("Hệ số ANFIS")
        self.anfis_button.setObjectName("anfisCoeffButton")
        self.anfis_button.clicked.connect(self._show_anfis_popup)
        self.engine_button_row = QFrame()
        self.engine_button_row.setObjectName("fuzzyEngineButtonRow")
        engine_buttons = QHBoxLayout(self.engine_button_row)
        engine_buttons.setContentsMargins(0, 0, 0, 0)
        engine_buttons.setSpacing(10)

        self.anfis_engine_button = QPushButton("ANFIS")
        self.if_else_engine_button = QPushButton("IF-ELSE")
        self.anfis_engine_button.setObjectName("fuzzyEngineButton")
        self.if_else_engine_button.setObjectName("fuzzyEngineButton")
        self.anfis_engine_button.clicked.connect(lambda: self._select_fuzzy_engine("ANFIS"))
        self.if_else_engine_button.clicked.connect(lambda: self._select_fuzzy_engine("IF-ELSE"))
        engine_buttons.addWidget(self.anfis_engine_button)
        engine_buttons.addWidget(self.if_else_engine_button)

        right.addWidget(self.analysis_group)
        right.addWidget(self.anfis_button)
        right.addWidget(self.engine_button_row)
        right.addStretch(1)
        self._sync_engine_buttons()

        root.addWidget(self.control_group, 4)
        root.addWidget(self.system_group, 4)
        root.addWidget(self.info_group, 5)

        self.control_overlay = QLabel("")
        self.control_overlay.setObjectName("modeOverlay")
        self.control_overlay.setParent(self.control_group)
        self.control_overlay.setAlignment(Qt.AlignCenter)
        self.control_overlay.hide()

        self.fuzzy_overlay = QLabel("")
        self.fuzzy_overlay.setObjectName("modeOverlay")
        self.fuzzy_overlay.setParent(self.info_group)
        self.fuzzy_overlay.setAlignment(Qt.AlignCenter)
        self.fuzzy_overlay.hide()

        self.system_model.updated.connect(self.refresh_ui)
        if self.sensor_model:
            self.sensor_model.updated.connect(self.refresh_sensor_ui)
        self.refresh_ui()
        self.refresh_sensor_ui()

    def set_fuzzy_engine(self, fuzzy_engine, engine_mode=None):
        # Use the same ANFIS instance as AutoController to reflect live learned coefficients.
        self.fuzzy_preview = fuzzy_engine
        if engine_mode:
            self.fuzzy_engine_mode = engine_mode
        self._sync_engine_buttons()
        self.refresh_sensor_ui()

    def _select_fuzzy_engine(self, engine_mode):
        self.fuzzy_engine_changed.emit(engine_mode)

    def _sync_engine_buttons(self):
        if not hasattr(self, "anfis_engine_button"):
            return

        for button, mode in (
            (self.anfis_engine_button, "ANFIS"),
            (self.if_else_engine_button, "IF-ELSE"),
        ):
            button.setProperty("active", self.fuzzy_engine_mode == mode)
            button.style().unpolish(button)
            button.style().polish(button)

        self.anfis_button.setEnabled(self.fuzzy_engine_mode == "ANFIS")

    def _clear_analysis_grid(self):
        for w in self.fuzzy_labels:
            self.analysis_grid.removeWidget(w)

    def _set_anfis_debug_layout(self):
        self._clear_analysis_grid()
        self.analysis_grid.addWidget(self.fuzzy_now, 0, 0)
        self.analysis_grid.addWidget(self.estimate_now, 0, 1)
        self.analysis_grid.addWidget(self.offset_now, 1, 0)
        self.analysis_grid.addWidget(self.evap_now, 1, 1)
        self.analysis_grid.addWidget(self.z_low_now, 2, 0)
        self.analysis_grid.addWidget(self.z_med_now, 2, 1)
        self.analysis_grid.addWidget(self.z_high_now, 3, 0)
        self.analysis_grid.addWidget(self.error_now, 3, 1)

    def _set_if_else_debug_layout(self):
        self._clear_analysis_grid()
        self.analysis_grid.addWidget(self.offset_now, 0, 0)
        self.analysis_grid.addWidget(self.estimate_now, 0, 1)
        self.analysis_grid.addWidget(self.evap_now, 1, 0)
        self.analysis_grid.addWidget(self.z_high_now, 1, 1)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._sync_overlays()

    def _sync_overlays(self):
        margin = 14
        self.control_overlay.setGeometry(
            margin, 30,
            max(80, self.control_group.width() - margin * 2),
            max(80, self.control_group.height() - 44),
        )
        self.fuzzy_overlay.setGeometry(
            margin, 30,
            max(80, self.info_group.width() - margin * 2),
            max(80, self.info_group.height() - 44),
        )
        self.control_overlay.raise_()
        self.fuzzy_overlay.raise_()

    def _set_fuzzy_visible(self, visible):
        for w in self.fuzzy_labels:
            w.setVisible(visible)
        self.fuzzy_overlay.setVisible(not visible)

    def update_mode_ui(self):
        is_manual = self.system_model.mode == "MANUAL"
        self.pump_card.setEnabled(True)
        self.fan_card.setEnabled(True)
        self.light_card.setEnabled(True)
        self.fan_card.segment.setReadOnly(not is_manual)
        self.light_card.segment.setReadOnly(not is_manual)
        self.mode_card.segment.setReadOnly(False)

        self.control_group.setProperty("autoMode", not is_manual)
        self.control_group.style().unpolish(self.control_group)
        self.control_group.style().polish(self.control_group)

        self.control_overlay.setVisible(not is_manual)
        self._set_fuzzy_visible(not is_manual)
        self.anfis_button.setVisible(not is_manual)
        self.engine_button_row.setVisible(not is_manual)
        self._sync_overlays()

    def refresh_sensor_ui(self):
        if not self.sensor_model:
            return
        if not self.sensor_model.has_received_data:
            self.status_badge.set_text("Đang chờ dữ liệu cảm biến")
            self.system_message.setText(
                "Hệ thống sẽ bắt đầu phân tích khi nhận được gói dữ liệu đầu tiên từ broker."
            )
            return
        self._update_fuzzy_snapshot()
        self._update_system_message()

    def set_fuzzy_info(self, fuzzy_output, estimate_water_ml, estimate_label="Estimate Water"):
        self.last_estimate_water_ml = int(round(estimate_water_ml))
        self.fuzzy_info_changed.emit(fuzzy_output, estimate_water_ml)
        self.fuzzy_now.setText(f"Fuzzy Output\n{fuzzy_output:.2f}")
        self.estimate_now.setText(f"{estimate_label}\n{estimate_water_ml:.0f} ml")
        if self.system_model.mode == "AUTO":
            self.pump_card.spin.setValue(self.last_estimate_water_ml)
        self._update_system_message(fuzzy_output=fuzzy_output)

    def _update_fuzzy_snapshot(self):
        if not self.sensor_model:
            return
        temp = self.sensor_model.temperature
        humi = self.sensor_model.humidity
        soil = self.sensor_model.soil_moisture
        pump_output, debug = self.fuzzy_preview.fuzzy_inference(temp, humi, soil)
        error = self.fuzzy_preview.setpoint - soil
        if self.fuzzy_engine_mode == "IF-ELSE":
            self._set_if_else_debug_layout()
            estimate_water_ml = max(0.0, pump_output)
            self.set_fuzzy_info(
                pump_output,
                estimate_water_ml,
                estimate_label="Required Water"
            )

            self.fuzzy_now.setVisible(False)
            self.z_low_now.setVisible(False)
            self.z_med_now.setVisible(False)
            self.error_now.setVisible(False)
            self.estimate_now.setVisible(True)
            self.offset_now.setVisible(True)
            self.evap_now.setVisible(True)
            self.z_high_now.setVisible(True)

            self.offset_now.setText(f"Soil moisture\n{soil:.1f}%")
            self.evap_now.setText(f"Case\n{debug.get('soil_rule', '--')}")
            self.z_low_now.setText(f"Rule output\n{debug.get('rule_output_ml', 0):.0f} ml")
            action = "Pump ON" if float(debug.get("rule_output_ml", 0)) > 0 else "Pump OFF"
            self.z_high_now.setText(f"Action\n{action}")
            self.error_now.setText("Adaptive\nOFF")
        else:
            self._set_anfis_debug_layout()
            estimate_water_ml = max(0.0, pump_output) * 3
            self.set_fuzzy_info(pump_output, estimate_water_ml)

            for w in self.fuzzy_labels:
                w.setVisible(True)

            self.offset_now.setText(f"Offset\n{debug.get('offset', 0):.2f}")
            self.evap_now.setText(f"Evap norm\n{debug.get('evaporation_norm', 0):.3f}")
            self.z_low_now.setText(f"Z low\n{debug.get('Z_low', 0):.3f}")
            self.z_med_now.setText(f"Z medium\n{debug.get('Z_medium', 0):.3f}")
            self.z_high_now.setText(f"Z high\n{debug.get('Z_high', 0):.3f}")
            self.error_now.setText(f"Adaptive error\n{error:.2f}")

    def _update_system_message(self, fuzzy_output=None):
        if not self.sensor_model:
            return
        if not self.sensor_model.has_received_data:
            self.status_badge.set_text("Đang chờ dữ liệu cảm biến")
            self.system_message.setText(
                "Hệ thống sẽ bắt đầu phân tích khi nhận được gói dữ liệu đầu tiên từ broker."
            )
            return
        if fuzzy_output is None:
            fuzzy_output, _ = self.fuzzy_preview.fuzzy_inference(
                self.sensor_model.temperature,
                self.sensor_model.humidity,
                self.sensor_model.soil_moisture,
            )

        title, message = self.recommendation_service.build(
            mode=self.system_model.mode,
            sensor_model=self.sensor_model,
            fuzzy_output=fuzzy_output,
        )
        self.status_badge.set_text(title)
        self.system_message.setText(message)

    def refresh_ui(self):
        if self.system_model.mode == "AUTO":
            self.mode_card.auto.setChecked(True)
        else:
            self.mode_card.manual.setChecked(True)

        self.fan_card.combo.setCurrentText(self.system_model.fan)
        self.light_card.combo.setCurrentText(self.system_model.light)
        if self.system_model.mode == "AUTO":
            self.pump_card.spin.setValue(self.last_estimate_water_ml)
        else:
            self.pump_card.spin.setValue(self.system_model.pump_volume_ml)
        self.pump_card.set_running(bool(self.system_model.pump_running))
        #self.stage_card.combo.setCurrentIndex(int(self.system_model.stage))
        self.update_mode_ui()
        self._update_system_message()

    def _show_anfis_popup(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Hệ số ANFIS")
        dlg.setModal(True)
        dlg.resize(420, 240)

        layout = QVBoxLayout(dlg)
        title = QLabel("•  Hệ số ANFIS:")
        title.setObjectName("statusBadgeText")
        layout.addWidget(title)

        low = QLabel(
            f"-  (C11, C12, A1) (LOW)\n"
            f"    = ({self.fuzzy_preview.C11:.4f}, {self.fuzzy_preview.C12:.4f}, {self.fuzzy_preview.A1:.4f})"
        )
        med = QLabel(
            f"-  (C21, C22, A2) (MED)\n"
            f"    = ({self.fuzzy_preview.C21:.4f}, {self.fuzzy_preview.C22:.4f}, {self.fuzzy_preview.A2:.4f})"
        )
        high = QLabel(
            f"-  (C31, C32, A3) (HIGH)\n"
            f"    = ({self.fuzzy_preview.C31:.4f}, {self.fuzzy_preview.C32:.4f}, {self.fuzzy_preview.A3:.4f})"
        )
        for w in (low, med, high):
            w.setObjectName("estimateResultLabel")
            w.setWordWrap(True)
            layout.addWidget(w)

        dlg.exec_()

