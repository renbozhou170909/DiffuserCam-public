[English](#english) · [简体中文](#中文)

# Raw8Probe · ESP32-CAM / OV2640

## English

[Camera and protocol guide](../../docs/firmware.en.md) · [Build and capture](../../tools/README.en.md) · [Driver credits](../../THIRD_PARTY_NOTICES.en.md)

This sketch targets the classic AI Thinker ESP32-CAM. The XIAO ESP32-S3 uses a [separate UART bridge sketch](../XIAO_UART_Bridge/XIAO_UART_Bridge.ino) at 115200 baud. Each RAW8 frame contains 800 × 640 samples and occupies 512,000 bytes.

From the repository root, activate the Python 3.11 environment described in the capture guide. The following commands verify the local sources and compile the camera application without connecting to a device.

```powershell
python -B tools/prepare_driver.py
& .\tools\build_firmware.ps1 -Target camera
```

The [driver patch](../../evidence/raw8-driver.patch) covers seven C files and one header from esp32-camera. The [generator](../../tools/prepare_driver.py) separately extracts the [CIF table](src/rawcam/raw8_reference/common_cif.h) from esp_cam_sensor. [Sensor setup](src/rawcam/raw8_sensor.c) applies both tables and sets the final frame size.

Before flashing, verify the board identity and [partition layout](partitions.csv) using the camera guide. Keep backups, raw serial streams and logs private.

## 中文

[相机与协议说明](../../docs/firmware.md) · [构建与采集](../../tools/README.md) · [驱动来源](../../THIRD_PARTY_NOTICES.md)

本程序适用于经典 AI Thinker 引脚配置的 ESP32-CAM。XIAO ESP32-S3 使用[独立的串口桥程序](../XIAO_UART_Bridge/XIAO_UART_Bridge.ino)，波特率为 115200。每帧 RAW8 含 800 × 640 个采样值，共 512,000 字节。

按采集指南启用 Python 3.11 环境，在仓库根目录执行以下命令即可核对本地源码并编译相机应用，无需连接设备。

```powershell
python -B tools/prepare_driver.py
& .\tools\build_firmware.ps1 -Target camera
```

[驱动补丁](../../evidence/raw8-driver.patch)覆盖 esp32-camera 的七份 C 文件和一份头文件。[生成器](../../tools/prepare_driver.py)另从 esp_cam_sensor 摘取 [CIF 表](src/rawcam/raw8_reference/common_cif.h)。[传感器配置代码](src/rawcam/raw8_sensor.c)加载 CIF 和 RAW 表，再设置实际帧尺寸。

写入前，按相机说明核对板卡身份与[分区布局](partitions.csv)。请将备份、原始串口数据和日志保留在本机。
