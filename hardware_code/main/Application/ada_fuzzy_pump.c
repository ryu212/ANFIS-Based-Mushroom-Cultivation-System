#include "ada_fuzzy_pump.h"
#include <math.h>
#include <stddef.h>

const AFP_DefaultConfig_t AFP_DEFAULT_CONFIG =
{
    .sm_ref = 60.0f,
    .k      = 1.0f,
    .k_min  = 0.05f,
    .k_max  = 2.0f,
    .alpha  = 0.005f,

    /* EI range for approximately T = 20-40 C, RH = 40-99% */
    .ei_min = 0.023f,
    .ei_max = 4.430f
};

static AFP_Controller_t g_controller;
static bool g_initialized = false;

/* ============================================================
 * Internal utility functions
 * ============================================================ */

static float afp_clip(float value, float min_value, float max_value)
{
    if (value < min_value) {
        return min_value;
    }

    if (value > max_value) {
        return max_value;
    }

    return value;
}

static float afp_safe_div(float numerator, float denominator, float fallback)
{
    if (fabsf(denominator) < 1e-6f) {
        return fallback;
    }

    return numerator / denominator;
}

// fomula of triangular membership function
static float afp_trimf(float x, float a, float b, float c)
{
    /* Left shoulder, trimf(0, 0, 50) */
    if (a == b) {
        if (x <= b) {
            return 1.0f;
        }
        if (x >= c) {
            return 0.0f;
        }
        return (c - x) / (c - b);
    }

    /* Right shoulder, trimf(50, 100, 100) */
    if (b == c) {
        if (x <= a) {
            return 0.0f;
        }
        if (x >= b) {
            return 1.0f;
        }
        return (x - a) / (b - a);
    }

    if (x <= a || x >= c) {
        return 0.0f;
    }

    if (x == b) {
        return 1.0f;
    }

    if (x < b) {
        return (x - a) / (b - a);
    }

    return (c - x) / (c - b);
}

/* ============================================================
 * Fuzzification
 * ============================================================ */

/**
 * Fuzzify moisture error.
 * error = sm_ref - substrate_moisture
 */
static FuzzySet afp_fuzzify_error(float error)
{
    FuzzySet set;

    set.low    = afp_trimf(error, -40.0f, -20.0f, 0.0f);  /* Negative */
    set.medium = afp_trimf(error, -10.0f, 0.0f, 10.0f);   /* Zero */
    set.high   = afp_trimf(error, 0.0f, 20.0f, 60.0f);    /* Positive */

    return set;
}

/**
 *Fuzzify scaled evaporation index.
 * ei_scaled in [0.0, 1.0]
 */
static FuzzySet afp_fuzzify_ei(float ei_scaled)
{
    FuzzySet set;

    /* Since EI is scaled to [0,1], use membership functions in [0,1]. */
    set.low    = afp_trimf(ei_scaled, 0.0f, 0.0f, 0.5f);
    set.medium = afp_trimf(ei_scaled, 0.25f, 0.5f, 0.75f);
    set.high   = afp_trimf(ei_scaled, 0.5f, 1.0f, 1.0f);

    return set;
}

static float afp_get_set_value(FuzzySet set, int index)
{
    switch (index) {
        case 0: return set.low;
        case 1: return set.medium;
        case 2: return set.high;
        default: return 0.0f;
    }
}

void ada_fuzzy_pump_init(void)
{
    ada_fuzzy_pump_init_controller(&g_controller);
    g_initialized = true;
}

void ada_fuzzy_pump_init_controller(AFP_Controller_t *ctrl)
{
    if (ctrl == NULL) {
        return;
    }

    ctrl->config = AFP_DEFAULT_CONFIG;

    /*
     * Default Sugeno coefficients for pump_speed in [0.0, 1.0].
     *
     * u_i = a_i * error + b_i * EI_scaled + c_i (sugeno level 1)
     *
     * Rule index:
     *   0: Error Negative, EI Low     -> Off
     *   1: Error Negative, EI Medium  -> Off
     *   2: Error Negative, EI High    -> Very low
     *   3: Error Zero,     EI Low     -> Off
     *   4: Error Zero,     EI Medium  -> Low
     *   5: Error Zero,     EI High    -> Medium
     *   6: Error Positive, EI Low     -> Medium
     *   7: Error Positive, EI Medium  -> High
     *   8: Error Positive, EI High    -> Very high
     *
     * These are prototype values. Replace with trained coefficients using
     * ada_fuzzy_pump_set_coefficients() after offline training.
     */
    ctrl->coeff[0] = (AFP_SugenoCoeff_t){0.000f, 0.000f, 0.00f};
    ctrl->coeff[1] = (AFP_SugenoCoeff_t){0.000f, 0.000f, 0.00f};
    ctrl->coeff[2] = (AFP_SugenoCoeff_t){0.000f, 0.050f, 0.02f};

    ctrl->coeff[3] = (AFP_SugenoCoeff_t){0.002f, 0.000f, 0.00f};
    ctrl->coeff[4] = (AFP_SugenoCoeff_t){0.002f, 0.080f, 0.08f};
    ctrl->coeff[5] = (AFP_SugenoCoeff_t){0.002f, 0.150f, 0.18f};

    ctrl->coeff[6] = (AFP_SugenoCoeff_t){0.014f, 0.050f, 0.20f};
    ctrl->coeff[7] = (AFP_SugenoCoeff_t){0.016f, 0.100f, 0.30f};
    ctrl->coeff[8] = (AFP_SugenoCoeff_t){0.018f, 0.150f, 0.40f};
}

DataOutputFuzzy ada_fuzzy_pump_compute(DataInputFuzzy input)
{
    return ada_fuzzy_pump_compute_debug(input, NULL);
}

DataOutputFuzzy ada_fuzzy_pump_compute_debug(DataInputFuzzy input,
                                             AFP_Debug_t *debug)
{
    if (!g_initialized) {
        ada_fuzzy_pump_init();
    }

    DataOutputFuzzy output = ada_fuzzy_pump_compute_with_controller(&g_controller, input);

    if (debug != NULL) {
        float sm = afp_clip(input.substrate_moisture, 0.0f, 100.0f);
        float error = g_controller.config.sm_ref - sm;
        float ei = ada_fuzzy_pump_calculate_ei(input.temperature, input.humidity);
        float ei_scaled = ada_fuzzy_pump_scale_ei(&g_controller, ei);

        debug->substrate_moisture = sm;
        debug->temperature = input.temperature;
        debug->humidity = input.humidity;
        debug->error = error;
        debug->ei = ei;
        debug->ei_scaled = ei_scaled;
        debug->error_membership = afp_fuzzify_error(error);
        debug->ei_membership = afp_fuzzify_ei(ei_scaled);

        /* Recalculate u_fuzzy before K for debug. */
        float k_backup = g_controller.config.k;
        g_controller.config.k = 1.0f;
        DataOutputFuzzy base_output = ada_fuzzy_pump_compute_with_controller(&g_controller, input);
        g_controller.config.k = k_backup;

        debug->u_fuzzy = base_output.pump_speed;
        debug->pump_speed = output.pump_speed;
        debug->k = g_controller.config.k;
    }

    return output;
}

DataOutputFuzzy ada_fuzzy_pump_compute_with_controller(AFP_Controller_t *ctrl,
                                                       DataInputFuzzy input)
{
    DataOutputFuzzy output;
    output.pump_speed = 0.0f;

    if (ctrl == NULL) {
        return output;
    }

    float sm = afp_clip(input.substrate_moisture, 0.0f, 100.0f);
    float error = ctrl->config.sm_ref - sm;

    float ei = ada_fuzzy_pump_calculate_ei(input.temperature, input.humidity);
    float ei_scaled = ada_fuzzy_pump_scale_ei(ctrl, ei);

    FuzzySet error_set = afp_fuzzify_error(error);
    FuzzySet ei_set = afp_fuzzify_ei(ei_scaled);

    float weighted_sum = 0.0f;
    float weight_total = 0.0f;

    for (int error_idx = 0; error_idx < AFP_NUM_ERROR_SETS; error_idx++) {
        for (int ei_idx = 0; ei_idx < AFP_NUM_EI_SETS; ei_idx++) {
            int rule_idx = error_idx * AFP_NUM_EI_SETS + ei_idx;

            float mu_error = afp_get_set_value(error_set, error_idx);
            float mu_ei = afp_get_set_value(ei_set, ei_idx);

            /* AND operator. Product is smooth and lightweight. */
            float w = mu_error * mu_ei;

            float u_i = ctrl->coeff[rule_idx].a * error
                      + ctrl->coeff[rule_idx].b * ei_scaled
                      + ctrl->coeff[rule_idx].c;

            u_i = afp_clip(u_i, 0.0f, 1.0f);

            weighted_sum += w * u_i;
            weight_total += w;
        }
    }

    float u_fuzzy = afp_safe_div(weighted_sum, weight_total, 0.0f);
    u_fuzzy = afp_clip(u_fuzzy, 0.0f, 1.0f);

    float pump_speed = ctrl->config.k * u_fuzzy;
    pump_speed = afp_clip(pump_speed, 0.0f, 1.0f);

    output.pump_speed = pump_speed;
    return output;
}

float ada_fuzzy_pump_calculate_ei(float temperature, float humidity)
{
    float rh = humidity / 100.0f;
    rh = afp_clip(rh, 0.0f, 1.0f);

    /* Avoid division issues if temperature is extremely invalid. */
    if (fabsf(temperature + 243.04f) < 1e-6f) {
        return 0.0f;
    }

    float es = 0.61f * expf((17.625f * temperature) / (temperature + 243.04f));
    float ei = es * (1.0f - rh);

    return afp_clip(ei, 0.0f, 1000.0f);
}

float ada_fuzzy_pump_scale_ei(AFP_Controller_t *ctrl, float ei)
{
    if (ctrl == NULL) {
        return 0.0f;
    }

    float scaled = afp_safe_div(ei - ctrl->config.ei_min,
                                ctrl->config.ei_max - ctrl->config.ei_min,
                                0.0f);

    return afp_clip(scaled, 0.0f, 1.0f);
}

void ada_fuzzy_pump_update(float substrate_moisture_after)
{
    if (!g_initialized) {
        ada_fuzzy_pump_init();
    }

    ada_fuzzy_pump_update_with_controller(&g_controller, substrate_moisture_after);
}

void ada_fuzzy_pump_update_with_controller(AFP_Controller_t *ctrl,
                                           float substrate_moisture_after)
{
    if (ctrl == NULL) {
        return;
    }

    float sm_after = afp_clip(substrate_moisture_after, 0.0f, 100.0f);
    float e_after = ctrl->config.sm_ref - sm_after;

    ctrl->config.k = ctrl->config.k + ctrl->config.alpha * e_after;
    ctrl->config.k = afp_clip(ctrl->config.k, ctrl->config.k_min, ctrl->config.k_max);
}

void ada_fuzzy_pump_set_coefficients(AFP_Controller_t *ctrl,
                                     const AFP_SugenoCoeff_t coeff[AFP_NUM_RULES])
{
    if (ctrl == NULL || coeff == NULL) {
        return;
    }

    for (int i = 0; i < AFP_NUM_RULES; i++) {
        ctrl->coeff[i] = coeff[i];
    }
}

void ada_fuzzy_pump_set_gain(AFP_Controller_t *ctrl, float k)
{
    if (ctrl == NULL) {
        return;
    }

    ctrl->config.k = afp_clip(k, ctrl->config.k_min, ctrl->config.k_max);
}

float ada_fuzzy_pump_get_gain(void)
{
    if (!g_initialized) {
        ada_fuzzy_pump_init();
    }

    return g_controller.config.k;
}
