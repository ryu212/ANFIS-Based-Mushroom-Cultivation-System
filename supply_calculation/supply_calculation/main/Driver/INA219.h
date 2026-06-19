#ifndef INA219_H
#define INA219_H

#include <stdint.h>
#include "driver/i2c_master.h"
#include "esp_err.h"

#ifdef __cplusplus
extern "C" {
#endif

// ======================
// INA219 Register Map
// ======================
#define INA219_REG_CONFIG          0x00
#define INA219_REG_SHUNT_VOLTAGE   0x01
#define INA219_REG_BUS_VOLTAGE     0x02
#define INA219_REG_POWER           0x03
#define INA219_REG_CURRENT         0x04
#define INA219_REG_CALIBRATION     0x05

// ======================
// INA219 Default Address
// ======================
#define INA219_I2C_ADDR            0x40

typedef struct
{
    i2c_master_dev_handle_t dev_handle;
    uint8_t                 addr;
} ina219_t;

// ======================
// Public Functions
// ======================
esp_err_t ina219_init(ina219_t *ina,
                      i2c_master_bus_handle_t bus_handle,
                      uint8_t addr);

// ======================
// Static Internal Functions
// ======================
static esp_err_t ina219_write_register(ina219_t *ina,
                                       uint8_t reg,
                                       uint16_t data);

static esp_err_t ina219_read_register(ina219_t *ina,
                                      uint8_t reg,
                                      uint16_t *data);


esp_err_t ina219_get_current(ina219_t *ina, float *current_a);
esp_err_t ina219_get_power(ina219_t *ina, float *power_w);


#ifdef __cplusplus
}
#endif

#endif // INA219_H