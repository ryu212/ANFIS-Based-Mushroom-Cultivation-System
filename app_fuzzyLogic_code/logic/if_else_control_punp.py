from logic.adaptive_fuzzy_logic import AdaptiveFuzzyIrrigation


class IfElseFuzzyIrrigation(AdaptiveFuzzyIrrigation):
    """Hard soil-moisture if-else control variant."""

    def fuzzy_inference(self, T, RH, soil_moisture):

        E_real, E_norm = self.compute_evaporation(T, RH)
        offset = self.setpoint - soil_moisture

        # Keep the same fuzzification structure as AdaptiveFuzzyIrrigation.
        mu_E_low = self.trapmf(E_norm, 0.0, 0.0, 0.25, 0.50)
        mu_E_medium = self.trimf(E_norm, 0.25, 0.50, 0.75)
        mu_E_high = self.trapmf(E_norm, 0.50, 0.75, 1.0, 1.0)

        mu_O_negative = self.trapmf(offset, -30, -30, -20, 0)
        mu_O_zero = self.trimf(offset, -10, 0, 10)
        mu_O_positive = self.trapmf(offset, 0, 20, 30, 30)

        evaporation_label = self._select_max_label({
            "low": mu_E_low,
            "medium": mu_E_medium,
            "high": mu_E_high,
        })
        offset_label = self._select_max_label({
            "negative": mu_O_negative,
            "zero": mu_O_zero,
            "positive": mu_O_positive,
        })

        pump_output, soil_rule, output_label = self._soil_moisture_rule(
            soil_moisture
        )
        Z_low, Z_medium, Z_high = self._debug_z_values(output_label)

        debug = {
            "inference_type": "if_else",
            "temperature": T,
            "humidity": RH,
            "evaporation_real": E_real,
            "evaporation_norm": E_norm,
            "offset": offset,
            "mu_E_low": mu_E_low,
            "mu_E_medium": mu_E_medium,
            "mu_E_high": mu_E_high,
            "mu_O_negative": mu_O_negative,
            "mu_O_zero": mu_O_zero,
            "mu_O_positive": mu_O_positive,
            "evaporation_label": evaporation_label,
            "offset_label": offset_label,
            "output_label": output_label,
            "soil_rule": soil_rule,
            "rule_output_ml": pump_output,
            "Z_low": Z_low,
            "Z_medium": Z_medium,
            "Z_high": Z_high,
            "pump_output": pump_output,
        }

        return pump_output, debug

    def _select_max_label(self, memberships):
        return max(memberships, key=memberships.get)

    def _soil_moisture_rule(self, soil_moisture):
        if soil_moisture < 40:
            return 300.0, "SM < 40", "high"
        if soil_moisture < 50:
            return 250.0, "40 <= SM < 50", "high"
        if soil_moisture < 60:
            return 150.0, "50 <= SM < 60", "medium"
        if soil_moisture < 70:
            return 80.0, "60 <= SM < 70", "low"
        return 0.0, "SM >= 70", "off"

    def _debug_z_values(self, output_label):
        if output_label == "low":
            return 1.0, 0.0, 0.0
        if output_label == "medium":
            return 0.0, 1.0, 0.0
        if output_label == "high":
            return 0.0, 0.0, 1.0
        return 0.0, 0.0, 0.0

    def adaptive_update(
        self,
        error,
        offset,
        E_norm,
        Z_low,
        Z_medium,
        Z_high
    ):
        # Disable learning so comparison isolates only the inference mechanism.
        return
