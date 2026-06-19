import math

def actuators_controller(
    soil_moisture,
    temperature,
    humidity,
    stage=0,
    soil_too_wet=70.0,
    soil_critical_wet=80.0
):
    light = "OFF"
    fan = "OFF"
    # Evaporation calculation using the Magnus formula
    E_min = 0.085
    E_max = 4.05
    E = 0.61 * math.exp((17.625 * temperature) / (temperature + 243.04)) * (1 - humidity / 100)
    E_norm = (E - E_min) / (E_max - E_min)
    E_norm = max(0.0, min(1.0, E_norm))
    # Stage is deprecated; use one consistent control profile.
    if soil_moisture >= soil_too_wet and soil_moisture < soil_critical_wet:
        if E_norm < 0.8:
            light = "LOW"
    elif soil_moisture >= soil_critical_wet:
        if E_norm < 0.8:
            light = "LOW"
        else:
            light = "HIGH"
    elif soil_moisture < soil_too_wet:
        if E_norm < 0.2:
            fan = "ON"
        elif E_norm > 0.8:
            fan = "ON"
    return light, fan

def should_block_pump(soil_moisture, soil_too_wet=75.0):
    return soil_moisture >= soil_too_wet
