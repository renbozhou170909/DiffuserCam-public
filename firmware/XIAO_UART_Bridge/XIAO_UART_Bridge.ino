#include <Arduino.h>
#include "driver/gpio.h"
#include "esp_timer.h"

// Target: XIAO ESP32-S3, Hardware CDC + JTAG, USB CDC on boot enabled.
// Camera UART remains fixed at 115200. No DTR/RTS wiring is provided to CAM.
static constexpr int CAM_RX = 44;  // XIAO D7 <- CAM U0T
static constexpr int CAM_TX = 43;  // XIAO D6 -> CAM U0R
static constexpr uint32_t UART_BAUD = 115200;

struct Pending {
  uint8_t data[512];
  size_t length = 0;
  size_t offset = 0;
};
static Pending toUSB, toUART;

void setup() {
  // USB can deliver a full esptool packet much faster than the UART drains it.
  Serial.setRxBufferSize(65536);
  Serial.setTxBufferSize(16384);
  Serial.setTxTimeoutMs(50);
  Serial.begin(115200);
  Serial.setDebugOutput(false);
  Serial1.setRxBufferSize(16384);
  Serial1.setTxBufferSize(2048);
  Serial1.begin(UART_BAUD, SERIAL_8N1, CAM_RX, CAM_TX);
  gpio_pullup_en(GPIO_NUM_44);

  // Diagnostics are emitted only during startup. Wait for READY before esptool.
  uint32_t began = millis();
  while (!Serial && millis() - began < 5000) delay(1);
  delay(700);
  Serial.printf("\r\n[XIAO bridge v2] RX=%d TX=%d UART=%lu 8N1\r\n",
                CAM_RX, CAM_TX, (unsigned long)Serial1.baudRate());
  uint32_t high = 0, samples = 0, edges = 0;
  int prior = gpio_get_level(GPIO_NUM_44);
  int64_t start = esp_timer_get_time();
  while (esp_timer_get_time() - start < 20000) {
    int now = gpio_get_level(GPIO_NUM_44);
    high += now != 0;
    ++samples;
    edges += now != prior;
    prior = now;
  }
  Serial.printf("[RX sample] high=%lu/%lu edges=%lu in 20ms; queued=%d\r\n",
                (unsigned long)high, (unsigned long)samples,
                (unsigned long)edges, Serial1.available());
  while (Serial1.available()) Serial1.read();
  Serial.println("[READY] transparent UART bridge at 115200");
  Serial.flush();
}

void loop() {
  // Both directions make bounded progress. Keep bytes after a short write.
  if (toUSB.offset == toUSB.length) {
    toUSB.offset = toUSB.length = 0;
    int n = min(Serial1.available(), (int)sizeof(toUSB.data));
    if (n > 0) toUSB.length = Serial1.read(toUSB.data, n);
  }
  if (toUSB.offset < toUSB.length && Serial) {
    int room = Serial.availableForWrite();
    size_t n = min(toUSB.length - toUSB.offset, (size_t)max(room, 0));
    if (n) toUSB.offset += Serial.write(toUSB.data + toUSB.offset, n);
  }
  if (toUART.offset == toUART.length) {
    toUART.offset = toUART.length = 0;
    int n = min(Serial.available(), (int)sizeof(toUART.data));
    if (n > 0) toUART.length = Serial.read(toUART.data, n);
  }
  if (toUART.offset < toUART.length) {
    int room = Serial1.availableForWrite();
    size_t n = min(toUART.length - toUART.offset, (size_t)max(room, 0));
    if (n) toUART.offset += Serial1.write(toUART.data + toUART.offset, n);
  }
  delay(1);
}
