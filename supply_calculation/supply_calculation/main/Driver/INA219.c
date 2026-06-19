#include "INA219.h"
#include <stdio.h>
static esp_err_t ina219_write_register(ina219_t *ina,
                                       uint8_t reg,
                                       uint16_t data)
{
    uint8_t buf[3];

    buf[0] = reg;
    buf[1] = (data >> 8) & 0xFF;
    buf[2] = data & 0xFF;

    return i2c_master_transmit(ina->dev_handle,
                               buf,
                               sizeof(buf),
                               -1);
}

static esp_err_t ina219_read_register(ina219_t *ina,
                                      uint8_t reg,
                                      uint16_t *data)
{
    uint8_t rx_buf[2];

    esp_err_t ret = i2c_master_transmit_receive(
        ina->dev_handle,
        &reg,
        1,
        rx_buf,
        2,
        -1);

    if (ret != ESP_OK)
    {
        return ret;
    }

    *data = (rx_buf[0] << 8) | rx_buf[1];

    return ESP_OK;
}

esp_err_t ina219_init(ina219_t *ina,
                      i2c_master_bus_handle_t bus_handle,
                      uint8_t addr)
{
    if (ina == NULL)
    {
        printf("INA219 init failed: NULL pointer\n");
        return ESP_ERR_INVALID_ARG;
    }

    ina->addr = addr;

    i2c_device_config_t dev_cfg = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address  = addr,
        .scl_speed_hz    = 100000,
    };

    esp_err_t ret = i2c_master_bus_add_device(bus_handle,
                                              &dev_cfg,
                                              &ina->dev_handle);

    if (ret != ESP_OK)
    {
        printf("INA219 init failed: I2C device add error\n");
        return ret;
    }

    // =========================
    // Step 1:
    // Configure INA219
    // Bus Voltage Range  = 32V
    // Shunt Voltage Gain = 320mV
    // =========================
    ret = ina219_write_register(ina,
                                INA219_REG_CONFIG,
                                0x399F);

    if (ret != ESP_OK)
    {
        printf("INA219 init failed: Config register write error\n");
        return ret;
    }

    // =========================
    // Step 2:
    // Calibration Register
    // =========================
    ret = ina219_write_register(ina,
                                INA219_REG_CALIBRATION,
                                0x1000);

    if (ret != ESP_OK)
    {
        printf("INA219 init failed: Calibration register write error\n");
    }

    return ret;
}

esp_err_t ina219_get_current(ina219_t *ina, float *current_a)
{
    if ((ina == NULL) || (current_a == NULL))
    {
        return ESP_ERR_INVALID_ARG;
    }

    uint16_t raw_current;

    esp_err_t ret = ina219_read_register(ina,
                                         INA219_REG_CURRENT,
                                         &raw_current);

    if (ret != ESP_OK)
    {
        return ret;
    }

    // Current LSB = 100uA
    *current_a = (int16_t)raw_current * 0.0001f;

    return ESP_OK;
}

esp_err_t ina219_get_power(ina219_t *ina, float *power_w)
{
    if ((ina == NULL) || (power_w == NULL))
    {
        return ESP_ERR_INVALID_ARG;
    }

    uint16_t raw_power;

    esp_err_t ret = ina219_read_register(ina,
                                         INA219_REG_POWER,
                                         &raw_power);

    if (ret != ESP_OK)
    {
        return ret;
    }

    // Power LSB = 2mW
    *power_w = raw_power * 0.002f;

    return ESP_OK;
}