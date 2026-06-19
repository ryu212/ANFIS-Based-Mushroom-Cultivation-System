#include "Pin.h"
#include "Wifi.h"
#include "app_tasks.h"

void app_main(void)
{
    static SensorEntities_t sensors;
    static ActuatorEntities_t actuators;
    static SensorData_t sensor_data = {0};
    static ActuatorStates_t actuator_states = {0};
    static app_context_t app_ctx;

    sensors.sht30 = (sht30_t){0};
    
    actuators.fan_pin = FAN_PIN;
    actuators.light1_pin = LIGHT1_PIN;
    actuators.light2_pin = LIGHT2_PIN;
    actuators.pump_pin = PUMP_PIN;
    // actuators.fan_pin = LIGHT1_PIN;
    // actuators.light1_pin = FAN_PIN;
    // actuators.light2_pin = PUMP_PIN;
    // actuators.pump_pin = LIGHT2_PIN;

    app_ctx.sensor_queue = xQueueCreate(5, sizeof(SensorData_t));
    app_ctx.actuator_queue = xQueueCreate(1, sizeof(ActuatorStates_t));
    //app_ctx.mqtt_topic = MQTT_TOPIC_PUBLISH_DATA;
    app_ctx.mqtt_topic = MQTT_TOPIC_PUBLISH_DATA;
    app_ctx.sensors = &sensors;
    app_ctx.actuators = &actuators;
    app_ctx.sensor_data = &sensor_data;
    app_ctx.actuator_states = &actuator_states;

    esp_err_t err = controller_init(&sensors, &actuators);
    if (err != ESP_OK) {
        ESP_LOGE("Controller", "Failed to initialize controller: %s", esp_err_to_name(err));
    } else {
        ESP_LOGI("Controller", "All sensors initialized successfully");
    }

    // test send state of actuators to MQTT broker
    // actuator_states.fan.fan_on = true;
    // actuator_states.light.light1_on = true;
    // actuator_states.light.light2_on = false;
    //actuator_states.pump.pump_on = true;
    //---------------------------------------------
    wifi_init_sta();
    vTaskDelay(pdMS_TO_TICKS(3000));
    mqtt_app_start();
    vTaskDelay(pdMS_TO_TICKS(3000));
    subscribe_single_topic(MQTT_TOPIC_SUBSCRIBE);

    xTaskCreate(sensor_task, "sensor_task", 4096, &app_ctx, 2, NULL);
    xTaskCreate(actuator_task, "actuator_task", 4096*2, &app_ctx, 5, NULL);
    xTaskCreate(mqtt_public_task, "mqtt_pub", 4096, &app_ctx, 4, NULL);
    xTaskCreate(mqtt_message_queue_task, "mqtt_queue_task", 4096*2, &app_ctx, 5, NULL);

    while (1) {
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}
