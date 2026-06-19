# ANFIS-based IoT Irrigation:

![alt text](image.png)

![alt text](image-1.png)
# ANFIS 

## Evaporation Rate Input

The evaporation rate is calculated using the following equation:

E = 0.61 * exp((17.625 * T) / (T + 243.04)) * (1 - RH)

where:

- T is the air temperature (°C)
- RH is the relative humidity expressed as a fraction in the range [0, 1]
- E is the evaporation rate

### Min-Max Normalization

The calculated evaporation rate is normalized to the range [0, 1] using Min-Max scaling.

Reference points:

- Minimum condition:
  - T = 15 °C
  - RH = 95%
  - E_min = 0.085

- Maximum condition:
  - T = 38 °C
  - RH = 40%
  - E_max = 4.05

Normalization formula:

E_norm = (E - E_min) / (E_max - E_min)

---

# Fuzzy Inference System

## 1. Inputs

The fuzzy controller uses two inputs:

### Evaporation

- Computed from the evaporation equation above
- Normalized to the range [0, 1]
### Soil Moisture Offset

\[
offset = SetPoint - SoilMoisture
\]

where the soil moisture set point is:

\[
SetPoint = 60\%
\]

---

## 2. Fuzzification

### Evaporation Membership Functions

- Low:

  \[
  trapmf(0,\ 0,\ 0.25,\ 0.50)
  \]

- Medium:

  \[
  trimf(0.25,\ 0.50,\ 0.75)
  \]

- High:

  \[
  trapmf(0.50,\ 0.75,\ 1,\ 1)
  \]

### Offset Membership Functions

- Positive:

  \[
  trapmf(0,\ 20,\ 30,\ 30)
  \]

- Zero:

  \[
  trimf(-10,\ 0,\ 10)
  \]

- Negative:

  \[
  trapmf(-30,\ -30,\ -20,\ 0)
  \]

---

## 3. Fuzzy Rule Base

| Evaporation | Offset | Pump Output |
|------------|----------|-------------|
| Low | Negative | Low |
| Low | Zero | Low |
| Low | Positive | Medium |
| Medium | Negative | Low |
| Medium | Zero | Medium |
| Medium | Positive | High |
| High | Negative | Medium |
| High | Zero | High |
| High | Positive | High |

The fuzzy AND operator is defined as:

\[
AND(a,b)=a * b
\]

---

## 4. Rule Weight Calculation

w1 = μ_low(E) × μ_negative(offset)

w2 = μ_low(E) × μ_zero(offset)

w3 = μ_low(E) × μ_positive(offset)

w4 = μ_medium(E) × μ_negative(offset)

w5 = μ_medium(E) × μ_zero(offset)

w6 = μ_medium(E) × μ_positive(offset)

w7 = μ_high(E) × μ_negative(offset)

w8 = μ_high(E) × μ_zero(offset)

w9 = μ_high(E) × μ_positive(offset)

### Aggregate Weights

Z_low = w1 + w2 + w4

Z_medium = w3 + w5 + w7

Z_high = w6 + w8 + w9

S = Z_low + Z_medium + Z_high

### Normalization

Z_low = Z_low / S

Z_medium = Z_medium / S

Z_high = Z_high / S

---

## 5. Output Layer

The pump control output is computed using first-order Sugeno functions:

Pump_low = C11 × offset + C12 × E + A1

Pump_medium = C21 × offset + C22 × E + A2

Pump_high = C31 × offset + C32 × E + A3

### Final Output

PumpOutput =
(Z_low × Pump_low) +
(Z_medium × Pump_medium) +
(Z_high × Pump_high)

---

## 6. Adaptive Learning

After an irrigation interval t, the soil moisture reaches a new value.

The control error is calculated as:

error = SetPoint - SoilMoisture_new

This error is used to adapt the consequent parameters online.

### Offset Coefficient Updates

C11 = C11 + α × error × Z_low × offset

C21 = C21 + α × error × Z_medium × offset

C31 = C31 + α × error × Z_high × offset

### Evaporation Coefficient Updates

C12 = C12 + β × error × Z_low × E

C22 = C22 + β × error × Z_medium × E

C32 = C32 + β × error × Z_high × E

### Bias Updates

A1 = A1 + λ × error × Z_low

A2 = A2 + λ × error × Z_medium

A3 = A3 + λ × error × Z_high

where:

- α is the learning rate for offset coefficients.
- β is the learning rate for evaporation coefficients.
- λ is the learning rate for bias parameters.
- A1, A2, and A3 are the bias terms associated with the Low, Medium, and High pump output functions.---

# Fan and Lighting Control Logic

Based on soil moisture (SM):

| Soil Moisture Range | Light Level | Fan |
|--------------------|------------|-----|
| \(65 < SM \le 70\) | 0 (Off) | On |
| \(70 < SM \le 80\) | 1 | On |
| \(SM > 80\) | 2 | On |
| Otherwise | 0 (Off) | Off |

Where:

- Light Level 0 = Off
- Light Level 1 = Medium intensity
- Light Level 2 = High intensity







# INA219 Driver

Lightweight INA219 current / power sensor driver for ESP-IDF using the project's `i2c_master` helper.

**Files**
- Driver: [main/Driver/INA219.h](main/Driver/INA219.h#L1)
- Implementation: [main/Driver/INA219.c](main/Driver/INA219.c#L1)
- Example usage: [main/supply_calculation.c](main/supply_calculation.c#L1-L200)

**Overview**

This driver provides a small wrapper around the INA219 I2C power monitor. It exposes a minimal API to initialize the device and to read current (A) and power (W). The driver performs a fixed configuration and calibration suitable for many low-voltage measurements (32V bus range, 320mV shunt range) and uses the following register values by default:

- Config register: `0x399F`
- Calibration register: `0x1000`

These values set the Current LSB to 100 µA and Power LSB to 2 mW in the implementation.

**Hardware wiring**

- VCC -> 3.3V (or 5V depending on your INA219 board)
- GND -> GND
- SDA -> your MCU SDA pin
- SCL -> your MCU SCL pin
- Default I2C address: `0x40`

Make sure pull-ups for SDA/SCL are enabled (internal or external).

**API**

Include the header and use the provided functions.

```c
#include "INA219.h"
```

- `esp_err_t ina219_init(ina219_t *ina, i2c_master_bus_handle_t bus_handle, uint8_t addr)`
  - Initialize the INA219 device structure and add it to the `i2c_master` bus.
  - `addr` is the 7-bit I2C address (use `INA219_I2C_ADDR` macro by default).
  - Returns `ESP_OK` on success or an `esp_err_t` on failure.

- `esp_err_t ina219_get_current(ina219_t *ina, float *current_a)`
  - Reads the raw current register and converts to amperes.
  - Conversion: Current LSB = 100 µA → multiply raw by `0.0001f`.

- `esp_err_t ina219_get_power(ina219_t *ina, float *power_w)`
  - Reads the raw power register and converts to watts.
  - Conversion: Power LSB = 2 mW → multiply raw by `0.002f`.

See the driver sources for static helper functions used for register transfers.

**Example**

The project includes a working example in `main/supply_calculation.c`. Minimal initialization and read loop:

```c
// configure and create i2c bus (see example for full config)
i2c_master_bus_handle_t bus_handle = ...; // created with i2c_new_master_bus

ina219_t ina219;
esp_err_t ret = ina219_init(&ina219, bus_handle, INA219_I2C_ADDR);
if (ret != ESP_OK) { /* handle error */ }

float current_a, power_w;
ina219_get_current(&ina219, &current_a);
ina219_get_power(&ina219, &power_w);
```

Refer to the full example for I2C bus setup and a periodic read loop: [main/supply_calculation.c](main/supply_calculation.c#L1-L200).

**Integration / build**

The driver is already referenced by `main/CMakeLists.txt` (adds `Driver/INA219.c`). No extra CMake configuration is required when using the repository layout.

**Notes & troubleshooting**

- If reads fail with `ESP_ERR_INVALID_ARG`, ensure pointers passed to the API are valid.
- If I2C transactions fail, verify the bus pins, pull-ups, and that the device address matches your hardware.
- The driver uses fixed calibration values. If you need different shunt resistor values or LSB scaling, modify the calibration write in `INA219.c`.

**License**

Follow the repository's license for this driver. If no license is present, treat this file as project-internal documentation.

# Hardware design: 

## Schematic:
![alt text](images/schematic.png)

## INA219 connection:
![alt text](images/INA219.png)

# PCB available:
https://drive.google.com/drive/folders/16mSLglxA0k6ke2eItgx887Jobz8M00Lf?usp=sharing

