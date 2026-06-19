#include <stdio.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include "driver/i2c_master.h"
#include "INA219.h"
#include "wifi.h"

#define I2C_SCL_IO         22
#define I2C_SDA_IO         21
#define I2C_FREQ_HZ        100000

ina219_t ina219;
esp_err_t ret;
i2c_master_bus_handle_t bus_handle;


void init(void);
void app_main(void)
{
    init();
        ina_queue = xQueueCreate(5, sizeof(ina219_data_t));
        if (ina_queue == NULL)
        {
            printf("Queue create failed\n");
            return;
        }
        // Create Tasks
        xTaskCreate(ina219_task, "ina219_task", 4096, NULL, 5, NULL);
        xTaskCreate(mqtt_publish_task, "mqtt_publish_task", 4096, NULL, 5, NULL);
        while (1)
        {
            vTaskDelay(pdMS_TO_TICKS(1000));
        }
    
}



void init(void)
{
    wifi_init_sta();
    mqtt_app_start();
    i2c_master_bus_config_t i2c_bus_config = {
        .clk_source                   = I2C_CLK_SRC_DEFAULT,
        .i2c_port                     = I2C_NUM_0,
        .scl_io_num                   = I2C_SCL_IO,
        .sda_io_num                   = I2C_SDA_IO,
        .glitch_ignore_cnt            = 7,
        .flags.enable_internal_pullup = false,
    };
    ret = i2c_new_master_bus(&i2c_bus_config, &bus_handle);
    if (ret != ESP_OK)
    {
        printf("I2C bus init failed: %s\n",
            esp_err_to_name(ret));
        return;
    }
    printf("I2C bus init success\n");
    // =========================
    // INA219 Init
    // =========================
    ret = ina219_init(&ina219, bus_handle, INA219_I2C_ADDR);
    if (ret != ESP_OK)
    {
        printf("INA219 init failed: %s\n",
            esp_err_to_name(ret));
        return;
    }
    printf("INA219 init success\n");
}