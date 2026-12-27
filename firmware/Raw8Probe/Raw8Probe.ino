#include <Arduino.h>
#include "src/rawcam/include/esp_camera.h"
#include "src/rawcam/include/raw8_port.h"
extern "C" {
#include "src/rawcam/include/cam_hal.h"
}
#include "driver/pulse_cnt.h"
#include "esp_mac.h"
#include "esp_timer.h"
#include "esp_log.h"
#include "cJSON.h"

static const char *FW = "ov2640-classic-raw8-experiment-v2";
static pcnt_unit_handle_t pixelCounter = nullptr, lineCounter = nullptr;
static volatile uint32_t lastPixels = 0, lastLines = 0, syncCount = 0;
static volatile uint32_t previousPixels = 0, previousLines = 0;
static volatile uint32_t framePeriodUs = 0;
static volatile int64_t previousSync = 0;
static camera_fb_t *held = nullptr;
static bool initialized = false, rawMode = false;
static esp_err_t initError = ESP_OK;
static uint32_t frameId = 0;
static int exposureCode = 160, gainIndex = 0;

extern "C" void IRAM_ATTR raw8_on_vsync(void) {
    if (!pixelCounter || !lineCounter) return;
    int pixels = 0, lines = 0;
    if (pcnt_unit_get_count(pixelCounter, &pixels) != ESP_OK ||
        pcnt_unit_get_count(lineCounter, &lines) != ESP_OK) return;
    uint32_t p = (uint32_t)pixels, l = (uint32_t)lines;
    lastPixels = p - previousPixels;
    lastLines = l - previousLines;
    previousPixels = p;
    previousLines = l;
    int64_t now = esp_timer_get_time();
    framePeriodUs = previousSync ? (uint32_t)(now - previousSync) : 0;
    previousSync = now;
    syncCount++;
}

static esp_err_t makeCounter(int edge, int gate, pcnt_unit_handle_t *unit) {
    pcnt_unit_config_t cfg = {};
    cfg.low_limit = -32768;
    cfg.high_limit = 32767;
    cfg.flags.accum_count = 1;
    esp_err_t e = pcnt_new_unit(&cfg, unit);
    if (e != ESP_OK) return e;
    pcnt_chan_config_t channelCfg = {};
    channelCfg.edge_gpio_num = edge;
    channelCfg.level_gpio_num = gate;
    channelCfg.flags.virt_level_io_level = 1;
    pcnt_channel_handle_t channel;
    if ((e = pcnt_new_channel(*unit, &channelCfg, &channel)) != ESP_OK) return e;
    if ((e = pcnt_channel_set_edge_action(channel, PCNT_CHANNEL_EDGE_ACTION_INCREASE, PCNT_CHANNEL_EDGE_ACTION_HOLD)) != ESP_OK) return e;
    if ((e = pcnt_channel_set_level_action(channel, PCNT_CHANNEL_LEVEL_ACTION_KEEP, PCNT_CHANNEL_LEVEL_ACTION_HOLD)) != ESP_OK) return e;
    if ((e = pcnt_unit_add_watch_point(*unit, 32767)) != ESP_OK) return e;
    if ((e = pcnt_unit_add_watch_point(*unit, -32768)) != ESP_OK) return e;
    if ((e = pcnt_unit_enable(*unit)) != ESP_OK) return e;
    if ((e = pcnt_unit_clear_count(*unit)) != ESP_OK) return e;
    return pcnt_unit_start(*unit);
}

static uint32_t crc32(const uint8_t *data, size_t length) {
    uint32_t crc = 0xffffffff;
    for (size_t i = 0; i < length; i++) {
        crc ^= data[i];
        for (int bit = 0; bit < 8; bit++) crc = (crc >> 1) ^ (0xedb88320u & (0u - (crc & 1u)));
    }
    return crc ^ 0xffffffff;
}

static void writeAll(const uint8_t *data, size_t length) {
    while (length) {
        size_t n = Serial.write(data, min(length, (size_t)1024));
        data += n;
        length -= n;
        delay(1);
    }
}

static void packet(uint16_t kind, cJSON *metadata, const uint8_t *data = nullptr, size_t length = 0) {
    char *json = cJSON_PrintUnformatted(metadata);
    if (!json) return;
    uint32_t jsonLength = strlen(json);
    // Little endian, 28 bytes. CRCs are IEEE/zlib CRC32 of metadata and payload separately.
    struct __attribute__((packed)) Header {
        char magic[8]; uint16_t version, kind; uint32_t metaLength, dataLength, metaCRC, dataCRC;
    } header = {{'O','V','C','A','P','1','\r','\n'}, 1, kind, jsonLength, (uint32_t)length,
                crc32((const uint8_t *)json, jsonLength), crc32(data, length)};
    esp_log_level_set("*", ESP_LOG_NONE);
    writeAll((const uint8_t *)&header, sizeof(header));
    writeAll((const uint8_t *)json, jsonLength);
    if (length) writeAll(data, length);
    Serial.flush();
    cJSON_free(json);
    cJSON_Delete(metadata);
}

static void number(cJSON *object, const char *name, double value) { cJSON_AddNumberToObject(object, name, value); }

static cJSON *status(const char *event) {
    cJSON *j = cJSON_CreateObject();
    cJSON_AddStringToObject(j, "event", event);
    cJSON_AddStringToObject(j, "firmware", FW);
    cJSON_AddStringToObject(j, "camera_driver_commit", "f37e65608f709bd94846dee01d947f02ae07c0b0+local-raw8");
    cJSON_AddStringToObject(j, "sensor_reference_commit", "3ae2756e21c5f85ed8d9809100ab02d079347a79");
    cJSON_AddStringToObject(j, "arduino_core", ESP_ARDUINO_VERSION_STR);
    cJSON_AddStringToObject(j, "esp_idf", esp_get_idf_version());
    cJSON_AddStringToObject(j, "mcu", ESP.getChipModel());
    uint8_t mac[6]; esp_read_mac(mac, ESP_MAC_WIFI_STA);
    char macText[18]; snprintf(macText, sizeof(macText), "%02x:%02x:%02x:%02x:%02x:%02x", mac[0],mac[1],mac[2],mac[3],mac[4],mac[5]);
    cJSON_AddStringToObject(j, "mac", macText);
    cJSON_AddStringToObject(j, "camera", "OV2640");
    cJSON_AddBoolToObject(j, "initialized", initialized);
    cJSON_AddBoolToObject(j, "psram_found", psramFound());
    number(j, "psram_total_bytes", ESP.getPsramSize());
    number(j, "psram_free_bytes", ESP.getFreePsram());
    number(j, "init_error", initError);
    number(j, "xclk_hz", 20000000);
    number(j, "uptime_us", (double)esp_timer_get_time());
    cJSON_AddStringToObject(j, "mode", rawMode ? "official_RAW8_800x640_adapted_slow_clock" : "JPEG_QVGA_baseline");
    cJSON_AddBoolToObject(j, "bayer_verified", false);
    cJSON_AddStringToObject(j, "bayer_pattern_reference", "BGGR");
    cJSON_AddStringToObject(j, "bayer_pattern_status", "requires red green blue empirical validation");
    number(j, "exposure_requested_driver_code", exposureCode);
    cJSON_AddStringToObject(j, "exposure_units", "sensor register code; microsecond conversion unverified");
    number(j, "gain_requested_driver_index", gainIndex);
    cJSON_AddStringToObject(j, "gain_units", "esp32-camera gain table index; register value stored below");
    cJSON_AddStringToObject(j, "crop_configuration", "sensor window and DSP offsets retained in register snapshot; physical crop mapping unverified");
    cJSON_AddStringToObject(j, "isp_control_note", "RAW route selected; AWB, AWB gain, raw gamma, lens correction, BPC/WPC and AEC requested off and key bits read back. Physical CFA still requires RGB targets.");
    number(j, "vsync_events", syncCount);
    number(j, "pclk_edges_during_href_last_frame", lastPixels);
    number(j, "href_rising_edges_last_frame", lastLines);
    number(j, "measured_frame_period_us", framePeriodUs);
    cJSON *diag = cJSON_AddObjectToObject(j, "receiver");
    number(diag, "event_overflows", raw8_diag.event_overflows);
    number(diag, "fb_overflows", raw8_diag.fb_overflows);
    number(diag, "short_frames", raw8_diag.short_frames);
    number(diag, "completed_frames", raw8_diag.completed_frames);
    number(diag, "last_received_bytes", raw8_diag.last_received_bytes);
    number(diag, "expected_bytes", raw8_diag.expected_bytes);
    number(diag, "last_dma_events", raw8_diag.last_dma_events);
    number(diag, "dma_bytes_per_input_sample", raw8_diag.dma_bytes_per_item);
    number(diag, "dma_half_buffer_bytes", raw8_diag.dma_half_buffer_bytes);
    number(diag, "input_bytes_per_pixel", 1);
    number(diag, "output_bytes_per_pixel", 1);
    sensor_t *s = esp_camera_sensor_get();
    if (s) {
        number(j, "sensor_pid", s->id.PID); number(j, "sensor_version", s->id.VER);
        cJSON *regs = cJSON_AddObjectToObject(j, "registers_bank_address");
        const int addresses[] = {0x0100,0x0103,0x0104,0x010a,0x010b,0x010c,0x0110,0x0111,0x0112,0x0113,0x0114,
                                0x0117,0x0118,0x0119,0x011a,0x0132,0x0145,0x0005,0x0050,0x0051,0x0052,0x0053,
                                0x0054,0x0055,0x005a,0x005b,0x005c,0x0086,0x0087,0x00c0,0x00c1,0x00c2,0x00c3,
                                0x00c7,0x00d3,0x00da,0x00e0};
        for (int address : addresses) { char name[7]; snprintf(name, sizeof(name), "0x%04x", address); number(regs, name, s->get_reg(s, address, 255)); }
        int a04=s->get_reg(s,0x0104,255), a10=s->get_reg(s,0x0110,255), a45=s->get_reg(s,0x0145,255);
        number(j, "exposure_readback_code", (a04 & 3) | (a10 << 2) | ((a45 & 63) << 10));
        number(j, "gain_readback_register", s->get_reg(s,0x0100,255));
        number(j, "hmirror_register_bit", (a04 >> 7) & 1); number(j, "vflip_register_bit", (a04 >> 6) & 1);
    }
    number(j, "sccb_read_errors_since_boot", raw8_sccb_read_errors);
    number(j, "sccb_write_errors_since_boot", raw8_sccb_write_errors);
    return j;
}

static void initialize(bool wantRaw) {
    if (held) { esp_camera_fb_return(held); held = nullptr; }
    if (initialized) { esp_camera_deinit(); initialized = false; }
    rawMode = wantRaw;
    camera_config_t cfg = {};
    cfg.pin_d0=5; cfg.pin_d1=18; cfg.pin_d2=19; cfg.pin_d3=21;
    cfg.pin_d4=36; cfg.pin_d5=39; cfg.pin_d6=34; cfg.pin_d7=35;
    cfg.pin_xclk=0; cfg.pin_pclk=22; cfg.pin_vsync=25; cfg.pin_href=23;
    cfg.pin_sccb_sda=26; cfg.pin_sccb_scl=27; cfg.pin_pwdn=32; cfg.pin_reset=-1;
    cfg.xclk_freq_hz=20000000; cfg.ledc_channel=LEDC_CHANNEL_0; cfg.ledc_timer=LEDC_TIMER_0;
    cfg.pixel_format=wantRaw ? PIXFORMAT_RAW8 : PIXFORMAT_JPEG;
    cfg.frame_size=wantRaw ? FRAMESIZE_SVGA : FRAMESIZE_QVGA; // RAW branch explicitly uses 800x640.
    cfg.jpeg_quality=12; cfg.fb_count=1; cfg.fb_location=CAMERA_FB_IN_PSRAM; cfg.grab_mode=CAMERA_GRAB_WHEN_EMPTY;
    initError = esp_camera_init(&cfg);
    initialized = initError == ESP_OK;
    if (initialized) { cam_stop(); delay(30); }
    packet(initialized ? 1 : 3, status("initialize"));
}

static void capture() {
    if (!initialized) { packet(3, status("not_initialized")); return; }
    if (held) { esp_camera_fb_return(held); held = nullptr; }
    raw8_capture_start();
    held = esp_camera_fb_get();
    cam_stop(); delay(20);
    if (!held) { packet(3, status("capture_timeout")); return; }
    cJSON *j = status("frame");
    number(j,"frame_id",++frameId); number(j,"width",held->width); number(j,"height",held->height);
    number(j,"received_bytes",held->len); number(j,"sensor_frame_timestamp_us",(double)held->timestamp.tv_sec*1000000+held->timestamp.tv_usec);
    cJSON_AddStringToObject(j,"pixel_format",rawMode ? "BAYER_RAW8" : "JPEG");
    if (rawMode) {
        number(j,"bit_depth",8); number(j,"row_stride_bytes",RAW8_WIDTH);
        number(j,"valid_data_length",RAW8_WIDTH*RAW8_HEIGHT);
        cJSON_AddBoolToObject(j,"geometry_matches_requested",lastLines==RAW8_HEIGHT && lastPixels==RAW8_WIDTH*RAW8_HEIGHT);
    }
    char crcText[9]; snprintf(crcText,sizeof(crcText),"%08lx",(unsigned long)crc32(held->buf,held->len));
    cJSON_AddStringToObject(j,"sender_crc32",crcText);
    packet(2,j,held->buf,held->len);
}

void setup() {
    Serial.begin(115200); Serial.setDebugOutput(false); esp_log_level_set("*",ESP_LOG_NONE);
    esp_err_t e = makeCounter(22,23,&pixelCounter);
    if (e == ESP_OK) e = makeCounter(23,-1,&lineCounter);
    if (e != ESP_OK) { initError=e; packet(3,status("counter_init_failed")); return; }
    initialize(false); // Boot into JPEG test; RAW configuration requires explicit host command.
}

void loop() {
    static char command[64]; static size_t used=0;
    while (Serial.available()) {
        char c=Serial.read();
        if (c=='\r') continue;
        if (c=='\n') {
            command[used]=0; used=0;
            int a,b;
            if (!strcmp(command,"INFO")) packet(1,status("info"));
            else if (!strcmp(command,"JPEG")) initialize(false);
            else if (!strcmp(command,"RAW")) initialize(true);
            else if (!strcmp(command,"CAPTURE")) capture();
            else if (sscanf(command,"CLOCK %d %d",&a,&b)==2 && rawMode && initialized && a>=0 && a<=63 && b>=1 && b<=127) {
                sensor_t *s=esp_camera_sensor_get();
                int result=s->set_reg(s,0x0111,255,a) || s->set_reg(s,0x00d3,255,b);
                delay(300);
                result=result || s->get_reg(s,0x0111,255)!=a || s->get_reg(s,0x00d3,255)!=b;
                packet(result ? 3 : 1,status("set_clocks"));
            }
            else if (sscanf(command,"SET %d %d",&a,&b)==2 && rawMode && initialized && a>=0 && a<=1200 && b>=0 && b<=30) {
                sensor_t *s=esp_camera_sensor_get();
                int result=s->set_aec_value(s,a) || s->set_agc_gain(s,b);
                exposureCode=a; gainIndex=b; delay(300);
                packet(result ? 3 : 1,status("set_controls"));
            } else packet(3,status("bad_command"));
        } else if (used<sizeof(command)-1) command[used++]=c;
        else used=0;
    }
    delay(5);
}
