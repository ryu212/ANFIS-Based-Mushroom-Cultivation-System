#include <stdio.h>
#include <string.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"

#include "mqtt.h"

#include "INA219.h"

#include "app_tasks.h"

// =====================================================
// External Variables
// =====================================================
extern ina219_t ina219;
extern esp_err_t ret;
extern esp_mqtt_client_handle_t mqtt_client;

// =====================================================
// Queue
// =====================================================
QueueHandle_t ina_queue = NULL;



// =====================================================
// INA219 Read Task
// =====================================================
void ina219_task(void *arg)
{
    ina219_data_t data;

    while (1)
    {
        ret = ina219_get_current(
                &ina219,
                &data.I);

        if (ret != ESP_OK)
        {
            printf("Read current failed: %s\n",
                   esp_err_to_name(ret));

            vTaskDelay(pdMS_TO_TICKS(1000));
            continue;
        }
        ret = ina219_get_power(
                &ina219,
                &data.P);

        if (ret != ESP_OK)
        {
            printf("Read power failed: %s\n",
                   esp_err_to_name(ret));

            vTaskDelay(pdMS_TO_TICKS(1000));
            continue;
        }


        printf("Current = %.4f A\t",
               data.I);
        printf("Power   = %.4f W\n",
               data.P);
        if (xQueueSend(
                ina_queue,
                &data,
                pdMS_TO_TICKS(100)) != pdPASS)
        {
            printf("Queue full\n");
        }

        vTaskDelay(pdMS_TO_TICKS(500));
    }
}

// =====================================================
// MQTT Publish Task
// =====================================================
void mqtt_publish_task(void *arg)
{
    ina219_data_t data;

    char current_str[32];
    char power_str[32];

    while (1)
    {
        if (xQueueReceive(
                ina_queue,
                &data,
                portMAX_DELAY) == pdPASS)
        {
            snprintf(current_str,
                     sizeof(current_str),
                     "%.4f",
                     data.I);

            snprintf(power_str,
                     sizeof(power_str),
                     "%.4f",
                     data.P);

            publish("sensor/current",
                    current_str);

            publish("sensor/power",
                    power_str);

            printf("MQTT Publish Success\n");
        }
    }
}