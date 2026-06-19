import math

from logic.actuator_controller import actuators_controller


class SystemRecommendationService:
    """Build user-facing recommendation text from sensor data and mode."""

    def build(self, mode, sensor_model, fuzzy_output):
        mode_norm = str(mode).strip().upper()
        temp = float(sensor_model.temperature)
        humi = float(sensor_model.humidity)
        soil = float(sensor_model.soil_moisture)

        light_rec, fan_rec = actuators_controller(
            soil_moisture=soil,
            temperature=temp,
            humidity=humi,
        )
        pump_recommend = "BẬT bơm" if float(fuzzy_output) > 0 else "KHÔNG bơm"

        # Evaporation calculation using the Magnus formula
        e_min = 0.085
        e_max = 4.05
        e = 0.61 * math.exp((17.625 * temp) / (temp + 243.04)) * (1 - humi / 100)
        e_norm = (e - e_min) / (e_max - e_min)
        e_norm = max(0.0, min(1.0, e_norm))
        evap_percent = e_norm * 100.0

        if mode_norm == "AUTO":
            return (
                "Hệ thống tự động đang hoạt động",
                f"• Với tốc độ bay hơi {evap_percent:.0f}% và độ ẩm rơm hiện tại là {soil:.0f}%\n"
                f"• Hệ thống đã tự động điều chỉnh: Quạt {fan_rec}, Đèn {light_rec}, {pump_recommend}"
            )

        return (
            "Đề xuất điều khiển thiết bị thủ công",
            (
                f"• Với tốc độ bay hơi {evap_percent:.0f}% và độ ẩm rơm hiện tại là {soil:.0f}%\n"
                f"• Hệ thống khuyến nghị: Quạt {fan_rec}, Đèn {light_rec}, {pump_recommend} "
                f"với lượng nước cần là {float(fuzzy_output):.0f} ml.\n"
                "• Bạn nên điều chỉnh thiết bị theo gợi ý này để đạt được hiệu suất tối ưu."
            ),
        )
