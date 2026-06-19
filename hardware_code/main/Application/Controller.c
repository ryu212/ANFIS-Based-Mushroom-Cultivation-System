#include "Controller.h"
#include <string.h>
#include <stdio.h>
#include "esp_vfs_dev.h"
#include "esp_timer.h" 

static gpio_num_t CALIB_STATUS_LED_PIN = 2;

#define timeout_for_1m3_ms 1000 // timeout for pump to deliver 1 m3 of water
static bool pump_running = false;
static uint32_t pump_start_time = 0;
static uint32_t pump_duration_ms = 0;
static uint32_t max_volume_for_afp = 10; // m3, maximum volume for adaptive fuzzy pump control


static uint32_t get_current_time_ms() {
    return esp_timer_get_time() / 1000; // Convert microseconds to milliseconds
}

static float ema_filter(float new_value)
{
    static bool initialized = false;
    static float filtered = 0.0f;
    const float alpha = 0.3f;
    if (!initialized) {
        filtered = new_value;
        initialized = true;
    } else {
        filtered = filtered + alpha * (new_value - filtered);
    }
    return filtered;
}

esp_err_t controller_init(SensorEntities_t *sensors, ActuatorEntities_t *actuators)
{
    esp_err_t err;
    err = sht30_init(&sensors->sht30);
    if (err != ESP_OK) {
        ESP_LOGE("Controller", "Failed to initialize SHT30: %s", esp_err_to_name(err));
    }
    else {
        ESP_LOGI("Controller", "SHT30 initialized successfully");
    }
    // Initialize SEN0193 sensor
    err = SEN0193_Init(&sensors->sen0193, SEN0193_ADC_UNIT, SEN0193_CHANNEL);
    if (err != ESP_OK) {
        ESP_LOGE("Controller", "Failed to initialize SEN0193: %s", esp_err_to_name(err));
    }
    else {
        ESP_LOGI("Controller", "SEN0193 initialized successfully");
    }
    gpio_reset_pin(CALIB_STATUS_LED_PIN);
    gpio_set_direction(CALIB_STATUS_LED_PIN, GPIO_MODE_OUTPUT);
    
    SEN0193_Calibration(&sensors->sen0193, 0);
    gpio_set_level(CALIB_STATUS_LED_PIN, 0);
    ESP_LOGI("Controller", "Dry calibration done.");
    vTaskDelay(pdMS_TO_TICKS(5000));

    SEN0193_Calibration(&sensors->sen0193, 1);
    gpio_set_level(CALIB_STATUS_LED_PIN, 1);
    ESP_LOGI("Controller", "Wet calibration done.");
    // Initialize GPIOs for actuators
    gpio_reset_pin(actuators->fan_pin);
    gpio_set_direction(actuators->fan_pin, GPIO_MODE_OUTPUT);
    
    gpio_reset_pin(actuators->light1_pin);
    gpio_set_direction(actuators->light1_pin, GPIO_MODE_OUTPUT);
    
    gpio_reset_pin(actuators->light2_pin);
    gpio_set_direction(actuators->light2_pin, GPIO_MODE_OUTPUT);
    
    gpio_reset_pin(actuators->pump_pin);
    gpio_set_direction(actuators->pump_pin, GPIO_MODE_OUTPUT);
    return ESP_OK;
}
void read_sensors(SensorEntities_t *sensors, SensorData_t *data)
{
    // Read BH1750FVI sensor
    // data->light = bh1750_read_light();
    // vTaskDelay(pdMS_TO_TICKS(100));  
    // data->light = ema_filter(data->light);
    // Read SHT30 sensor
    // ESP_LOGI("Controller", "Reading SHT30 sensor...");
    sht30_read(&sensors->sht30, &data->temperature, &data->humidity, SHT3X_CMD_MEAS_HIGH_CS);
    vTaskDelay(pdMS_TO_TICKS(100));
    // data->temperature = ema_filter(data->temperature);
    // data->humidity = ema_filter(data->humidity);
    // Read SEN0193 sensor
    // ESP_LOGI("Controller", "Reading SEN0193 sensor...");
    data->soil_moisture = SEN0193_Read_Percentage(&sensors->sen0193);
    vTaskDelay(pdMS_TO_TICKS(100));
    ESP_LOGI("Controller", "Sensor readings - Temperature: %.2f °C, Humidity: %.2f %%, Soil Moisture: %.2f %%", 
             data->temperature, data->humidity, data->soil_moisture);
}

//process massage incoming from MQTT broker


void publish_data(SensorData_t *data, ActuatorStates_t *actuators_state, const char *topic)
{
    if (data == NULL || topic == NULL) {
        ESP_LOGE("Controller", "Invalid data or topic for publishing");
        return;
    }

    char content[128];

    if (strcmp(topic, MQTT_TOPIC_PUBLISH_DATA) == 0) {
        snprintf(content, sizeof(content),
                "{\"Temperature\":%.2f,\"Humidity\":%.2f, \"Soil_Moisture\":%.2f}",
                data->temperature, data->humidity, data->soil_moisture);
    } else if (strcmp(topic, MQTT_TOPIC_PUBLISH_STATUS) == 0) {
        if (actuators_state == NULL) {
            ESP_LOGE("Controller", "Missing actuator state for status publish");
            return;
        }
        int light_level = (actuators_state->light.light1_on && actuators_state->light.light2_on) ? 2 :
                          (actuators_state->light.light1_on || actuators_state->light.light2_on) ? 1 : 0;
        snprintf(content, sizeof(content),
                "{\"Light\":%d,\"Pump\":%d,\"Fan\":%d,\"Mode\":%d,\"Stage\":%d}",
                light_level,
                actuators_state->pump.volume,
                actuators_state->fan.fan_on ? 1 : 0,
                actuators_state->mode,
                actuators_state->stage);
    } else {
        ESP_LOGW("Controller", "Unknown publish topic: %s", topic);
        return;
    }

    publish(topic, content);
    ESP_LOGI("Controller", "Published data: %s", content);
}


// contorl actuators based on the received commands from MQTT broker
void manual_control_actuators(ActuatorEntities_t *actuators, ActuatorStates_t *actuators_state){
    if (actuators_state->fan.fan_on) {
        gpio_set_level(actuators->fan_pin, 1); // Turn on the fan (thử LOW nếu relay cần)
        ESP_LOGI("Controller", "Fan turned ON");
    } else {
        gpio_set_level(actuators->fan_pin, 0); // Turn off the fan
        ESP_LOGI("Controller", "Fan turned OFF");
    }

    if (actuators_state->light.light1_on) {
        gpio_set_level(actuators->light1_pin, 1); // Turn on light 1
        ESP_LOGI("Controller", "Light 1 turned ON");
    } else {
        gpio_set_level(actuators->light1_pin, 0); // Turn off light 1
        ESP_LOGI("Controller", "Light 1 turned OFF");
    }

    if (actuators_state->light.light2_on) {
        gpio_set_level(actuators->light2_pin, 1); // Turn on light 2
        ESP_LOGI("Controller", "Light 2 turned ON");
    } else {
        gpio_set_level(actuators->light2_pin, 0); // Turn off light 2
        ESP_LOGI("Controller", "Light 2 turned OFF");
    }
    // Control pump based on the volume and on/off state
    if (actuators_state->pump.pump_on) {

        // if (!pump_running) {
        //     pump_running = true;
        //     pump_start_time = get_current_time_ms();
        //     pump_duration_ms = timeout_for_1m3_ms * actuators_state->pump.volume;

        //     gpio_set_level(actuators->pump_pin, 1);
        //     ESP_LOGI("Controller", "Pump started with volume: %d m3",
        //             actuators_state->pump.volume);
        // }

        // if ((get_current_time_ms() - pump_start_time) >= pump_duration_ms) {
        //     gpio_set_level(actuators->pump_pin, 0);
        //     pump_running = false;
        //     actuators_state->pump.pump_on = false;

        //     ESP_LOGI("Controller", "Pump finished");
        // }5
            gpio_set_level(actuators->pump_pin, 1);
            pump_running = true;
        }
        else {
            gpio_set_level(actuators->pump_pin, 0);
            pump_running = false;
        }
}
void auto_control_pump(SensorData_t *data,
                       ActuatorEntities_t *actuators,
                       ActuatorStates_t *actuators_state)
{
    if (data == NULL || actuators == NULL || actuators_state == NULL) {
        return;
    }

    DataInputFuzzy input = {
        .substrate_moisture = data->soil_moisture,
        .temperature = data->temperature,
        .humidity = data->humidity
    };

    AFP_Debug_t dbg;
    DataOutputFuzzy output = ada_fuzzy_pump_compute_debug(input, &dbg);
    uint8_t volume = (uint8_t)(output.pump_speed * max_volume_for_afp);
    actuators_state->pump.pump_on = (volume > 0);
    actuators_state->pump.volume = volume;
    ESP_LOGI("AutoPump",
             "SM=%.2f T=%.2f RH=%.2f err=%.2f EI=%.3f EIs=%.3f u=%.3f K=%.3f",
             dbg.substrate_moisture,
             dbg.temperature,
             dbg.humidity,
             dbg.error,
             dbg.ei,
             dbg.ei_scaled,
             dbg.pump_speed,
             dbg.k);
}
void auto_control_actuators(SensorData_t *data, ActuatorEntities_t *actuators, ActuatorStates_t *actuators_state){
    // control light and fan based on the temperature and humidity
    if (data == NULL || actuators_state == NULL) {
        return;
    }
    /*
    in the spawn stage
    tem [30; 35] +- 2%
    HR [80;85] +- 5%
    dont need light
    */
    if(actuators_state->stage == 0){
        if (data->temperature > 35.0f) {
            actuators_state->fan.fan_on = true; // Turn on the fan
            actuators_state->light.light1_on = false; // Turn on light 1
            actuators_state->light.light2_on = false; // Turn on light 2
        }
        else if (data->temperature < 30.0f) {
            actuators_state->fan.fan_on = false; // Turn off the fan
            // on led to increase temperature
            actuators_state->light.light1_on = true; // Turn on light 1
            actuators_state->light.light2_on = false; // Turn on light 2
            if (data->temperature < 28.0f) {
                // on led to increase temperature
                actuators_state->light.light2_on = true; // Turn on light 2
            }
        }
        else{
            actuators_state->light.light1_on = false; // Turn on light 1
            actuators_state->light.light2_on = false; // Turn on light 2
            if (data->humidity > 90.0f) {
                actuators_state->fan.fan_on = true; // Turn on the fan
            }
            else {
                actuators_state->fan.fan_on = false; // Turn off the fan
            }
        }
    }
    /*
    in the pinning stage
    tem [28; 32] +- 2%
    HR [85;90] +- 5%
    need mid light
    */
    else if(actuators_state->stage == 1){
        if (data->temperature > 32.0f) {
            actuators_state->fan.fan_on = true; // Turn on the fan
            actuators_state->light.light1_on = false; // Turn on light 1
            actuators_state->light.light2_on = false; // Turn on light 2
        }
        else if (data->temperature < 28.0f) {
            actuators_state->fan.fan_on = false; // Turn off the fan
            actuators_state->light.light1_on = true; // Turn on light 1
            actuators_state->light.light2_on = false; // Turn on light 2
            if (data->temperature < 26.0f) {
                // on led to increase temperature
                actuators_state->light.light2_on = true; // Turn on light 2
            }
        }
        else{
            actuators_state->light.light1_on = true; // Turn on light 1
            actuators_state->light.light2_on = true; // Turn on light 2
            if (data->humidity > 95.0f) {
                actuators_state->fan.fan_on = true; // Turn on the fan
            }
            else {
                actuators_state->fan.fan_on = false; // Turn off the fan
            }
        }
    }
    /*
    in the fruiting stage
    tem [28; 32] +- 2%
    HR [85;90] +- 5%
    need mid light
    */
    else if(actuators_state->stage == 2){
        if (data->temperature > 32.0f) {
            actuators_state->fan.fan_on = true; // Turn on the fan
            actuators_state->light.light1_on = false; // Turn on light 1
            actuators_state->light.light2_on = false; // Turn on light 2
        }
        else if (data->temperature < 28.0f) {
            actuators_state->fan.fan_on = false; // Turn off the fan
            actuators_state->light.light1_on = true; // Turn on light 1
            actuators_state->light.light2_on = false; // Turn on light 2
            if (data->temperature < 26.0f) {
                // on led to increase temperature
                actuators_state->light.light2_on = true; // Turn on light 2
            }
        }
        else{
            actuators_state->light.light1_on = true; // Turn on light 1
            actuators_state->light.light2_on = true; // Turn on light 2
            if (data->humidity > 95.0f) {
                actuators_state->fan.fan_on = true; // Turn on the fan
            }
            else {
                actuators_state->fan.fan_on = false; // Turn off the fan
            }
        }
    }
    manual_control_actuators(actuators, actuators_state);

    auto_control_pump(data, actuators, actuators_state);
}


