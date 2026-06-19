#ifndef APP_TASKS_H
#define APP_TASKS_H

#ifdef __cplusplus
extern "C" {
#endif

#include "controller.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"

typedef struct {
    QueueHandle_t sensor_queue;
    QueueHandle_t actuator_queue;
    const char *mqtt_topic;
    SensorEntities_t *sensors;
    ActuatorEntities_t *actuators;
    SensorData_t *sensor_data;
    ActuatorStates_t *actuator_states;
} app_context_t;

void sensor_task(void *pv);
void actuator_task(void *pv);
void mqtt_public_task(void *pv);
void mqtt_message_queue_task(void *pv);

#ifdef __cplusplus
}
#endif

#endif // APP_TASKS_H