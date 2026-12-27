/*
 * SPDX-FileCopyrightText: 2023-2026 Espressif Systems (Shanghai) CO LTD
 *
 * SPDX-License-Identifier: Apache-2.0
 */
/* Modified by DiffuserCam-public for 800 x 640 output and fixed sensor controls.
 * Adapted from Espressif esp-video-components, esp_cam_sensor/sensors/ov2640/
 * at 3ae2756e21c5f85ed8d9809100ab02d079347a79.
 * Uses ov2640_set_outsize logic from ov2640.c and the ov2640_settings_cif
 * and ov2640_dvp_8bit_20Minput_1600x1200_raw8_15fps tables in raw8_reference/.
 * Each table retains its own upstream attribution in the included header.
 */
#include "include/raw8_port.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "raw8_reference/ov2640_types.h"
#include "raw8_reference/ov2640_regs.h"
#include "raw8_reference/common_cif.h"
#include "raw8_reference/ov2640_dvp_8bit_20Minput_1600x1200_raw8_15fps.h"

static int write_array(sensor_t *s, const ov2640_reginfo_t *a, size_t count) {
    unsigned bank = 0;
    for (size_t i = 0; i < count; i++) {
        if (a[i].reg == REG_DELAY) { vTaskDelay(pdMS_TO_TICKS(a[i].val)); continue; }
        if (a[i].reg == BANK_SEL) { bank = a[i].val; continue; }
        if (s->set_reg(s, (bank << 8) | a[i].reg, 0xff, a[i].val)) return -1;
    }
    return 0;
}

esp_err_t raw8_sensor_apply(sensor_t *s) {
    if (s->id.PID != OV2640_PID) return ESP_ERR_NOT_SUPPORTED;
    if (write_array(s, ov2640_settings_cif, sizeof(ov2640_settings_cif)/sizeof(ov2640_settings_cif[0])) ||
        write_array(s, ov2640_dvp_8bit_20Minput_1600x1200_raw8_15fps,
                    sizeof(ov2640_dvp_8bit_20Minput_1600x1200_raw8_15fps)/sizeof(ov2640_reginfo_t))) return ESP_FAIL;
    /* Required follow-up from official ov2640_set_outsize; table name is not the output size. */
    unsigned w = RAW8_WIDTH / 4, h = RAW8_HEIGHT / 4;
    if (s->set_reg(s, 0x00e0, 0xff, 0x04) ||
        s->set_reg(s, 0x005a, 0xff, w & 255) || s->set_reg(s, 0x005b, 0xff, h & 255) ||
        s->set_reg(s, 0x005c, 0xff, ((w >> 8) & 3) | ((h >> 6) & 4)) ||
        s->set_reg(s, 0x00e0, 0xff, 0)) return ESP_FAIL;
    /* Slow clocks for classic ESP32; exposure units are deliberately not claimed as microseconds. */
    if (s->set_reg(s, 0x0111, 0xff, RAW8_CLKRC) || s->set_reg(s, 0x00d3, 0xff, RAW8_PCLK_DIV)) return ESP_FAIL;
    if (s->set_gain_ctrl(s, 0) || s->set_exposure_ctrl(s, 0) || s->set_aec2(s, 0) ||
        s->set_whitebal(s, 0) || s->set_awb_gain(s, 0) || s->set_raw_gma(s, 0) ||
        s->set_lenc(s, 0) || s->set_bpc(s, 0) || s->set_wpc(s, 0) ||
        s->set_agc_gain(s, 0) || s->set_aec_value(s, 160)) return ESP_FAIL;
    if (s->set_reg(s, 0x00c2, CTRL0_AEC_EN, 0)) return ESP_FAIL;
    vTaskDelay(pdMS_TO_TICKS(300));
    if (s->get_reg(s, 0x00da, 0xff) != 0x04 || s->get_reg(s, 0x0113, 0x05) != 0 ||
        s->get_reg(s, 0x0111, 0xff) != RAW8_CLKRC || s->get_reg(s, 0x00d3, 0xff) != RAW8_PCLK_DIV ||
        s->get_reg(s, 0x00c3, 0x2e) != 0 || s->get_reg(s, 0x0087, 0xc0) != 0 ||
        raw8_sccb_read_errors || raw8_sccb_write_errors)
        return ESP_FAIL;
    return ESP_OK;
}
