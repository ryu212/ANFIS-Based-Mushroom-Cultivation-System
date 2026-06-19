# logic/fuzzy_estimator.py

class FuzzyEstimator:
    def __init__(self, fuzzy_system, engine_name="ANFIS"):
        self.fuzzy_system = fuzzy_system
        self.engine_name = engine_name

    def set_fuzzy_system(self, fuzzy_system, engine_name=None):
        self.fuzzy_system = fuzzy_system
        if engine_name is not None:
            self.engine_name = engine_name

    def estimate(self, inputs: dict):
        """
        inputs:
        {
            "temperature": float,
            "humidity": float,
            "soil_moisture": float
        }
        """

        T = inputs.get("temperature", 0.0)
        RH = inputs.get("humidity", 0.0)
        SM = inputs.get("soil_moisture", 0.0)

        pump_output, debug = self.fuzzy_system.fuzzy_inference(
            T,
            RH,
            SM
        )

        if self.engine_name == "ANFIS":
            estimate_water_ml = max(0.0, pump_output) * 3
        else:
            estimate_water_ml = max(0.0, pump_output)

        debug["required_water_ml"] = estimate_water_ml

        return estimate_water_ml, debug
