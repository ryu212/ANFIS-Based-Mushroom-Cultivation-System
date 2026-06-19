#include "app_tasks.h"

static void process_mqtt_message(const mqtt_message_t *message, ActuatorStates_t *actuators_state)
{
    if (message == NULL || actuators_state == NULL) {
        return;
    }
    printf("\nParsing message........\n");
    cJSON *pos = cJSON_Parse(message->payload);
    if (pos == NULL) {
        ESP_LOGE("Controller", "Failed to parse MQTT message payload");
        return;
    }
    /*
    {Light: x, Pump: y, Fan: z, Mode: k, Stage: s}
    Mode: 1 - auto control; 0 - manual control
    Light: 0 - off, 1 - light1 on, 2 - light1 and light2 on
    Pump: 0 - off, X > 0 - on with volume X m3,
    Fan: 0 - off, 1 - on
    Stage: 0 - spawn, 1 - pinning, 2 - fruiting
     */
    cJSON *mode_value = cJSON_GetObjectItem(pos, "Mode");
    cJSON *fan_value = cJSON_GetObjectItem(pos, "Fan");
    cJSON *light_value = cJSON_GetObjectItem(pos, "Light");
    cJSON *pump_value = cJSON_GetObjectItem(pos, "Pump");
    cJSON *stage_value = cJSON_GetObjectItem(pos, "Stage");

    if (!cJSON_IsNumber(light_value) || !cJSON_IsNumber(pump_value) || !cJSON_IsNumber(fan_value) || !cJSON_IsNumber(mode_value) || !cJSON_IsNumber(stage_value)) {
        ESP_LOGW("Controller", "JSON field invalid");
        cJSON_Delete(pos);
        return;
    }
    // update fan state
    actuators_state->fan.fan_on = (fan_value->valueint != 0);

    // update light state
    if (light_value->valueint == 0) {
        actuators_state->light.light1_on = false;
        actuators_state->light.light2_on = false;
    } else if (light_value->valueint == 1) {
        actuators_state->light.light1_on = true;
        actuators_state->light.light2_on = false;
    } else {
        actuators_state->light.light1_on = true;
        actuators_state->light.light2_on = true;
    }

    // update pump state
    actuators_state->pump.pump_on = (pump_value->valueint != 0);
    actuators_state->pump.volume = pump_value->valueint;
    // update control mode
    actuators_state->mode = mode_value->valueint;
    // update stage
    actuators_state->stage = stage_value->valueint;

    printf("\nReceived MQTT message - Mode: %d, Fan: %d, Light: %d, Pump: %d, Stage: %d",
             actuators_state->mode,
             fan_value->valueint, light_value->valueint, pump_value->valueint, stage_value->valueint    );
    printf("\nUpdated Actuator States - Mode: %d, Fan: %d, Light1: %d, Light2: %d, Pump On: %d, Pump Volume: %d, Stage: %d\n",
             actuators_state->mode,
             actuators_state->fan.fan_on ? 1 : 0,
             actuators_state->light.light1_on ? 1 : 0,
             actuators_state->light.light2_on ? 1 : 0,
             actuators_state->pump.pump_on ? 1 : 0,
             actuators_state->pump.volume, 
             actuators_state->stage);
    cJSON_Delete(pos);
}

void sensor_task(void *pv)
{
    app_context_t *ctx = (app_context_t *)pv;
    SensorData_t data;

    while (1) {
        if (ctx == NULL || ctx->sensors == NULL || ctx->sensor_data == NULL) {
            vTaskDelay(pdMS_TO_TICKS(1000));
            continue;
        }

        read_sensors(ctx->sensors, ctx->sensor_data);
        data = *ctx->sensor_data;
        xQueueSend(ctx->sensor_queue, &data, portMAX_DELAY);
        vTaskDelay(pdMS_TO_TICKS(60*1000));
    }
}

void actuator_task(void *pv)
{
    app_context_t *ctx = (app_context_t *)pv;
    ActuatorStates_t state;
    state = *ctx->actuator_states;
    while (1) {
        if (ctx == NULL) {
            vTaskDelay(pdMS_TO_TICKS(1000));
            continue;
        }
        if (xQueueReceive(ctx->actuator_queue, &state, pdMS_TO_TICKS(10)) == pdPASS) {
            // 0 manual, 1 auto control 
            if (ctx->sensor_data != NULL) {
                manual_control_actuators(ctx->actuators, &state);
            }
        }
        vTaskDelay(pdMS_TO_TICKS(100));
    }
}

void mqtt_public_task(void *pv)
{
    app_context_t *ctx = (app_context_t *)pv;

    while (1) {
        if (ctx == NULL) {
            vTaskDelay(pdMS_TO_TICKS(1000));
            continue;
        }
        if (xQueueReceive(ctx->sensor_queue, ctx->sensor_data, portMAX_DELAY) == pdPASS) {
            publish_data(ctx->sensor_data, ctx->actuator_states,ctx->mqtt_topic);
            vTaskDelay(pdMS_TO_TICKS(5000));
        }
    }
}

void mqtt_message_queue_task(void *pvParameters)
{
    app_context_t *ctx = (app_context_t *)pvParameters;
    mqtt_message_t message;

    while (1) {
        if (ctx == NULL) {
            vTaskDelay(pdMS_TO_TICKS(1000));
            continue;
        }

        if (xQueueReceive(mqtt_message_queue, &message, pdMS_TO_TICKS(100)) == pdPASS) {
            if (ctx != NULL && ctx->actuator_states != NULL && ctx->actuator_queue != NULL) {
                process_mqtt_message(&message, ctx->actuator_states);
                xQueueOverwrite(ctx->actuator_queue, ctx->actuator_states);
            }
        }
    }
}
