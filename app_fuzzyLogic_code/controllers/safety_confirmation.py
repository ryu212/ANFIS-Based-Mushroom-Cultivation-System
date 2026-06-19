from PyQt5.QtWidgets import QMessageBox

from config.defaults import SOIL_CRITICAL_WET, SOIL_TOO_WET
from logic.actuator_controller import actuators_controller


class SafetyConfirmationService:
    """Show second confirmation when manual action is risky for current sensor state."""

    def __init__(self, sensor_model):
        self.sensor_model = sensor_model

    def confirm_if_risky(self, parent, action_name, requested_volume_ml=None, recommended_volume_ml=None):
        warnings = self._collect_warnings(action_name, requested_volume_ml, recommended_volume_ml)
        if not warnings:
            return True

        detail = "\n".join([f"- {item}" for item in warnings])
        message = (
            f"Dữ liệu hiện tại đang ở mức nhạy cảm cho thao tác '{action_name}'.\n\n"
            f"{detail}\n\n"
            "Bạn có chắc chắn muốn tiếp tục điều khiển thủ công không?"
        )
        result = QMessageBox.question(
            parent,
            "Cảnh báo an toàn",
            message,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        return result == QMessageBox.Yes

    def _collect_warnings(self, action_name, requested_volume_ml=None, recommended_volume_ml=None):
        soil = float(self.sensor_model.soil_moisture)
        temp = float(self.sensor_model.temperature)
        humi = float(self.sensor_model.humidity)
        light_rec, fan_rec = actuators_controller(
            soil_moisture=soil,
            temperature=temp,
            humidity=humi,
            soil_too_wet=SOIL_TOO_WET,
            soil_critical_wet=SOIL_CRITICAL_WET,
        )
        warnings = []

        # Hard safety conditions.
        if soil >= SOIL_TOO_WET and action_name in ("Bật bơm", "Bơm nước"):
            warnings.append(
                f"Độ ẩm rơm cao ({soil:.1f}%), có nguy cơ úng nếu tiếp tục bơm."
            )
        if (
            action_name in ("Bật bơm", "Bơm nước")
            and requested_volume_ml is not None
            and recommended_volume_ml is not None
            and float(requested_volume_ml) > round(max(0.0, float(recommended_volume_ml)))
        ):
            rounded_ml = round(max(0.0, float(recommended_volume_ml)))
            warnings.append(
                f"Lượng bơm yêu cầu ({float(requested_volume_ml):.0f} ml) vượt mức khuyến nghị fuzzy "
                f"({rounded_ml:.0f} ml)."
            )
        if soil >= SOIL_CRITICAL_WET:
            warnings.append(
                f"Độ ẩm rơm đang ở mức rất cao ({soil:.1f}%), cần hạn chế thao tác làm tăng ẩm."
            )
        if humi >= 95.0 and action_name in ("Tắt quạt", "Quạt OFF"):
            warnings.append(
                f"Độ ẩm không khí rất cao ({humi:.1f}%), tắt quạt có thể làm môi trường bí."
            )
        if temp >= 35.0 and action_name in ("Tắt quạt", "Quạt OFF"):
            warnings.append(
                f"Nhiệt độ cao ({temp:.1f}°C), tắt quạt có thể làm tăng nhiệt cục bộ."
            )

        # Recommendation mismatch warnings in sensitive conditions.
        if action_name in ("Quạt OFF", "Tắt quạt") and fan_rec == "ON":
            warnings.append("Khuyến nghị tự động hiện tại là Quạt ON cho điều kiện môi trường này.")
        if action_name in ("Quạt ON", "Bật quạt") and fan_rec == "OFF" and soil < SOIL_TOO_WET:
            warnings.append("Khuyến nghị tự động hiện tại là Quạt OFF để tránh làm khô quá mức.")

        if action_name in ("Đèn OFF", "Tắt đèn") and light_rec in ("LOW", "HIGH"):
            warnings.append(f"Khuyến nghị tự động hiện tại là Đèn {light_rec} cho điều kiện môi trường này.")
        if action_name in ("Đèn ON", "Bật đèn") and light_rec == "OFF":
            warnings.append("Khuyến nghị tự động hiện tại là Đèn OFF cho điều kiện môi trường này.")

        return warnings
