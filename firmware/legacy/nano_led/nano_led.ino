
#include <Arduino.h>

// Seeed XIAO ESP32-S3
// D6 = GPIO43 = TX
// D7 = GPIO44 = RX

static constexpr int CAM_RX = D7;
static constexpr int CAM_TX = D6;
static constexpr uint32_t UART_BAUD = 115200;

void setup() {
  // USB CDC <-> 电脑
  Serial.begin(115200);

  // UART <-> ESP32-CAM
  // 参数顺序：波特率、格式、RX、TX
  Serial1.setRxBufferSize(2048);
  Serial1.begin(
    UART_BAUD,
    SERIAL_8N1,
    CAM_RX,
    CAM_TX
  );
}

void loop() {
  // ESP32-CAM -> 电脑
  while (Serial1.available()) {
    int data = Serial1.read();
    if (data >= 0 && Serial) {
      Serial.write((uint8_t)data);
    }
  }

  // 电脑 -> ESP32-CAM
  while (Serial.available()) {
    int data = Serial.read();
    if (data >= 0) {
      Serial1.write((uint8_t)data);
    }
  }
}
