#ifndef CONTROLLER_H
#define CONTROLLER_H
#ifdef __cplusplus
extern "C"{
#endif
#include "cJSON.h"       // cJSON_Parse, cJSON_GetObjectItem
#include "esp_sntp.h"   // esp_sntp_setoperatingmode(), esp_sntp_setservername(), esp_sntp_init(), esp_sntp_stop()
#include <time.h>       // time(), localtime_r(), strftime(), struct tm
#include "BH1750FVI.h"
#include "SHT30.h"
#include "SEN0193.h"
#include "Mqtt.h"
#include "driver/gpio.h"
#include "ada_fuzzy_pump.h"
#include "secure_cfg.h"
typedef struct {
    // BH1750FVI, SHT30, and SEN0193 sensor configurations
    sht30_t sht30;
    SEN0193_t sen0193;
} SensorEntities_t;

typedef struct{
    gpio_num_t fan_pin;
    gpio_num_t light1_pin;
    gpio_num_t light2_pin;
    gpio_num_t pump_pin;
} ActuatorEntities_t;

typedef struct {
    float temperature;  // Temperature in Celsius
    float humidity;     // Relative Humidity in percentage
    float light;        // Light level in lux
    float soil_moisture;  // Soil moisture level as a percentage
} SensorData_t;

// Actuator states structure
typedef struct {
    bool fan_on;
} FAN_t;
typedef struct {
    bool light1_on; 
    bool light2_on;
} LIGHT_t;
typedef struct {
    bool pump_on;
    uint8_t volume; // m3
} PUMP_t;
// stage of plant growth
// typedef enum {
//     stage_spawn = 0,
//     stage_pinning = 1,
//     stage_fruiting = 2
// } PlantGrowthStage_t;

typedef struct {
    FAN_t fan;
    PUMP_t pump;
    LIGHT_t light; 
    uint8_t mode; // 1 - auto control, 0 - manual control
    uint8_t stage; // 0 - spawn, 1 - pinning, 2 - fruiting
} ActuatorStates_t;



// Function 
esp_err_t controller_init(SensorEntities_t *sensors, ActuatorEntities_t *actuators);
void read_sensors(SensorEntities_t *sensors, SensorData_t *data);
void publish_data(SensorData_t *data, ActuatorStates_t *actuators_state, const char *topic);
void manual_control_actuators(ActuatorEntities_t *actuators, ActuatorStates_t *actuators_state); 
void auto_control_actuators(SensorData_t *data, 
                            ActuatorEntities_t *actuators, 
                            ActuatorStates_t *actuators_state);
void auto_control_light_fan(SensorData_t *data, ActuatorEntities_t *actuators, ActuatorStates_t *actuators_state);
void auto_control_pump(SensorData_t *data, ActuatorEntities_t *actuators, ActuatorStates_t *actuators_state);
#ifdef __cplusplus
}  
#endif
#endif