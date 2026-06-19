#ifndef ADA_FUZZY_PUMP_H
#define ADA_FUZZY_PUMP_H

#include <stdint.h>
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

/* ============================================================
 * Adaptive Sugeno Fuzzy Pump Controller
 *
 * Input:
 *   - substrate_moisture: độ ẩm cơ chất/rơm (%)
 *   - temperature       : nhiệt độ không khí (°C)
 *   - humidity          : độ ẩm không khí (%)
 *
 * Output:
 *   - pump_speed: in [0.0, 1.0]
 *
 * Main formulas:
 *   e = sm_ref - substrate_moisture
 *
 *   EI = 0.61 * exp(17.625*T / (T + 243.04)) * (1 - RH/100)
 *
 *   EI_scaled = (EI - ei_min) / (ei_max - ei_min)
 *
 *   u_i = a_i * e + b_i * EI_scaled + c_i
 *
 *   u_fuzzy = sum(w_i * u_i) / sum(w_i)
 *
 *   pump_speed = K * u_fuzzy
 *
 *   K_new = K_old + alpha * e_after
 * ============================================================
 */

/* Number of fuzzy sets and rules */
typedef enum
{
    AFP_NUM_ERROR_SETS = 3,
    AFP_NUM_EI_SETS    = 3,
    AFP_NUM_RULES      = 9
} AFP_Size_t;

/* Default configuration values */
typedef struct
{
    float sm_ref;      /* Moisture reference, default 60% */
    float k;           /* Adaptive gain K */
    float k_min;       /* Minimum K */
    float k_max;       /* Maximum K */
    float alpha;       /* Learning rate for adaptive gain */
    float ei_min;      /* Minimum EI for scaling */
    float ei_max;      /* Maximum EI for scaling */
} AFP_DefaultConfig_t;

/* Sugeno coefficients for each fuzzy rule */
typedef struct
{
    float a;           /* Weight of moisture error */
    float b;           /* Weight of evaporation index */
    float c;           /* Bias term */
} AFP_SugenoCoeff_t;

/* Input data from sensors */
typedef struct
{
    float substrate_moisture;  /* Substrate/rice straw moisture, % */
    float temperature;         /* Air temperature, °C */
    float humidity;            /* Relative humidity, % */
} DataInputFuzzy;

/* Output data */
typedef struct
{
    float pump_speed;          /* Pump speed ratio, from 0.0 to 1.0 */
} DataOutputFuzzy;

/* Membership values for 3 fuzzy sets */
typedef struct
{
    float low;
    float medium;
    float high;
} FuzzySet;

/* Debug information */
typedef struct
{
    float substrate_moisture;
    float temperature;
    float humidity;

    float error;
    float ei;
    float ei_scaled;

    FuzzySet error_membership;
    FuzzySet ei_membership;

    float u_fuzzy;
    float pump_speed;
    float k;
} AFP_Debug_t;

/* Main controller object */
typedef struct
{
    AFP_DefaultConfig_t config;
    AFP_SugenoCoeff_t coeff[AFP_NUM_RULES];
} AFP_Controller_t;

/* Global default config*/
extern const AFP_DefaultConfig_t AFP_DEFAULT_CONFIG;

void ada_fuzzy_pump_init(void);

void ada_fuzzy_pump_init_controller(AFP_Controller_t *ctrl);

// Compute pump speed from sensor input.
DataOutputFuzzy ada_fuzzy_pump_compute(DataInputFuzzy input);

// Compute pump speed with debug information.
DataOutputFuzzy ada_fuzzy_pump_compute_debug(DataInputFuzzy input,
                                             AFP_Debug_t *debug);

// Compute pump speed using a specific controller object.
DataOutputFuzzy ada_fuzzy_pump_compute_with_controller(AFP_Controller_t *ctrl,
                                                       DataInputFuzzy input);

/**
 * Compute raw Evaporation Index from temperature and humidity.
 * Formula:
 *   EI = 0.61 * exp(17.625*T / (T + 243.04)) * (1 - RH/100)
 */
float ada_fuzzy_pump_calculate_ei(float temperature, float humidity);

// Scale EI to [0.0, 1.0].
float ada_fuzzy_pump_scale_ei(AFP_Controller_t *ctrl, float ei);

/**
* Update adaptive gain K based on moisture after irrigation.
 * Call this function after pumping and after measuring substrate moisture again.
 * Formula:
 *   e_after = sm_ref - substrate_moisture_after
 *   K_new = K_old + alpha * e_after
 */
void ada_fuzzy_pump_update(float substrate_moisture_after);

// Update adaptive gain K for a specific controller object.
void ada_fuzzy_pump_update_with_controller(AFP_Controller_t *ctrl,
                                           float substrate_moisture_after);

/**
 * Set Sugeno coefficients after offline training.
 * inter to controller.
 * Array of 9 trained Sugeno coefficients.
 */
void ada_fuzzy_pump_set_coefficients(AFP_Controller_t *ctrl,
                                     const AFP_SugenoCoeff_t coeff[AFP_NUM_RULES]);

// Set adaptive gain K manually.
void ada_fuzzy_pump_set_gain(AFP_Controller_t *ctrl, float k);

// Get current adaptive gain K from global controller.
float ada_fuzzy_pump_get_gain(void);

#ifdef __cplusplus
}
#endif

#endif /* ADA_FUZZY_PUMP_H */