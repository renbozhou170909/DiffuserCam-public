#pragma once
#include "esp_camera.h"
#define RAW8_WIDTH 800
#define RAW8_HEIGHT 640
#define RAW8_CLKRC 0x07
#define RAW8_PCLK_DIV 0x03
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    uint32_t event_overflows, fb_overflows, short_frames, completed_frames;
    uint32_t last_received_bytes, expected_bytes, last_dma_events;
    uint32_t dma_bytes_per_item, dma_half_buffer_bytes;
} raw8_diag_t;
extern volatile raw8_diag_t raw8_diag;
extern volatile uint32_t raw8_sccb_read_errors, raw8_sccb_write_errors;
esp_err_t raw8_sensor_apply(sensor_t *s);
void raw8_capture_start(void);
void raw8_on_vsync(void);
#ifdef __cplusplus
}
#endif
