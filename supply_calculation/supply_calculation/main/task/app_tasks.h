#ifndef APP_TASKS_H
#define APP_TASKS_H

#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"

typedef struct
{
    float I;
    float P;

} ina219_data_t;

// Queue
extern QueueHandle_t ina_queue;

// Tasks
void ina219_task(void *arg);
void mqtt_publish_task(void *arg);

// MQTT
void publish(const char *topic,
             const char *data);

#endif