import math
import json


class AdaptiveFuzzyIrrigation:

    def __init__(self):

        # Learning rate
        self.alpha = 0.001
        self.beta = 0.001
        self.lam = 0.001

        # LOW
        self.C11 = 0.5
        self.C12 = 0.5
        self.A1 = 10.0

        # MEDIUM
        self.C21 = 1.0
        self.C22 = 1.0
        self.A2 = 30.0

        # HIGH
        self.C31 = 1.5
        self.C32 = 1.5
        self.A3 = 60.0

        # Normalize range
        self.E_min = 0.085
        self.E_max = 4.05

        self.setpoint = 60

    # =========================================================
    # Membership functions
    # =========================================================

    def trimf(self, x, a, b, c):

        if x <= a or x >= c:
            return 0.0

        if x == b:
            return 1.0

        if x < b:
            return (x - a) / (b - a)

        return (c - x) / (c - b)

    def trapmf(self, x, a, b, c, d):

        if a == b and x <= b:
            return 1.0

        if c == d and x >= c:
            return 1.0

        if x <= a or x >= d:
            return 0.0

        if b <= x <= c:
            return 1.0

        if a < x < b:
            return (x - a) / (b - a)

        return (d - x) / (d - c)

    # =========================================================
    # Evaporation
    # =========================================================

    def compute_evaporation(self, T, RH):

        RH = RH / 100.0

        E = 0.61 * math.exp((17.625 * T) / (T + 243.04)) * (1 - RH)

        E_norm = (E - self.E_min) / (self.E_max - self.E_min)
        E_norm = max(0.0, min(1.0, E_norm))

        return E, E_norm

    # =========================================================
    # Fuzzy inference
    # =========================================================

    def fuzzy_inference(self, T, RH, soil_moisture):

        E_real, E_norm = self.compute_evaporation(T, RH)
        offset = self.setpoint - soil_moisture

        # Evaporation membership
        mu_E_low = self.trapmf(E_norm, 0.0, 0.0, 0.25, 0.50)
        mu_E_medium = self.trimf(E_norm, 0.25, 0.50, 0.75)
        mu_E_high = self.trapmf(E_norm, 0.50, 0.75, 1.0, 1.0)

        # Offset membership
        mu_O_negative = self.trapmf(offset, -30, -30, -20, 0)
        mu_O_zero = self.trimf(offset, -10, 0, 10)
        mu_O_positive = self.trapmf(offset, 0, 20, 30, 30)

        # Rule weights
        w1 = mu_E_low * mu_O_negative
        w2 = mu_E_low * mu_O_zero
        w3 = mu_E_low * mu_O_positive

        w4 = mu_E_medium * mu_O_negative
        w5 = mu_E_medium * mu_O_zero
        w6 = mu_E_medium * mu_O_positive

        w7 = mu_E_high * mu_O_negative
        w8 = mu_E_high * mu_O_zero
        w9 = mu_E_high * mu_O_positive

        # Aggregation
        Z_low = w1 + w2 + w4
        Z_medium = w3 + w5 + w7
        Z_high = w6 + w8 + w9

        S = Z_low + Z_medium + Z_high

        if S == 0:
            return 0, {}

        Z_low /= S
        Z_medium /= S
        Z_high /= S

        # Sugeno consequent
        f_low = self.C11 * offset + self.C12 * E_norm + self.A1
        f_medium = self.C21 * offset + self.C22 * E_norm + self.A2
        f_high = self.C31 * offset + self.C32 * E_norm + self.A3

        # Final output
        pump_output = (
            Z_low * f_low +
            Z_medium * f_medium +
            Z_high * f_high
        )

        pump_output = max(0, min(100, pump_output))

        debug = {
            "temperature": T,
            "humidity": RH * 100,
            "evaporation_real": E_real,
            "evaporation_norm": E_norm,
            "offset": offset,
            "Z_low": Z_low,
            "Z_medium": Z_medium,
            "Z_high": Z_high,
            "pump_output": pump_output
        }

        return pump_output, debug

    # =========================================================
    # Adaptive learning
    # =========================================================

    def adaptive_update(
        self,
        error,
        offset,
        E_norm,
        Z_low,
        Z_medium,
        Z_high
    ):

        # LOW
        self.C11 += self.alpha * error * Z_low * offset
        self.C12 += self.beta * error * Z_low * E_norm
        self.A1 += self.lam * error * Z_low

        # MEDIUM
        self.C21 += self.alpha * error * Z_medium * offset
        self.C22 += self.beta * error * Z_medium * E_norm
        self.A2 += self.lam * error * Z_medium

        # HIGH
        self.C31 += self.alpha * error * Z_high * offset
        self.C32 += self.beta * error * Z_high * E_norm
        self.A3 += self.lam * error * Z_high

    # =========================================================
    # Save parameters
    # =========================================================

    def save_parameters(self, filename="fuzzy_parameters.json"):

        data = {
            "alpha": self.alpha,
            "beta": self.beta,
            "lam": self.lam,

            "C11": self.C11,
            "C12": self.C12,
            "A1": self.A1,

            "C21": self.C21,
            "C22": self.C22,
            "A2": self.A2,

            "C31": self.C31,
            "C32": self.C32,
            "A3": self.A3,

            "E_min": self.E_min,
            "E_max": self.E_max,

            "setpoint": self.setpoint
        }

        with open(filename, "w") as f:
            json.dump(data, f, indent=4)

        print(f"[SAVE] {filename}")

    # =========================================================
    # Load parameters
    # =========================================================

    def load_parameters(self, filename="fuzzy_parameters.json"):

        with open(filename, "r") as f:
            data = json.load(f)

        self.alpha = data["alpha"]
        self.beta = data["beta"]
        self.lam = data["lam"]

        self.C11 = data["C11"]
        self.C12 = data["C12"]
        self.A1 = data["A1"]

        self.C21 = data["C21"]
        self.C22 = data["C22"]
        self.A2 = data["A2"]

        self.C31 = data["C31"]
        self.C32 = data["C32"]
        self.A3 = data["A3"]

        self.E_min = data["E_min"]
        self.E_max = data["E_max"]

        self.setpoint = data["setpoint"]

        print(f"[LOAD] {filename}")

# =============================================================
# MAIN
# =============================================================

