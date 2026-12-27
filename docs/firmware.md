[English](firmware.en.md) · **简体中文**

# ESP32-CAM 与 OV2640 的 RAW8 实验固件

[项目首页](../README.zh-CN.md) · [采集工具](../tools/README.md) · [硬件搭建](hardware.md) · [实测数据](data.md) · [MATLAB 复现](../matlab/README.md)

[Raw8Probe 相机程序](../firmware/Raw8Probe/Raw8Probe.ino)仅适用于已确认采用经典 AI Thinker 引脚配置的 ESP32-CAM。XIAO ESP32-S3 运行[独立的 UART 桥程序](../firmware/XIAO_UART_Bridge/XIAO_UART_Bridge.ino)，波特率固定为 115200。相机应用只写入 ESP32-CAM。

## RAW8 接收与帧尺寸

固件使用项目内的[相机驱动](../firmware/Raw8Probe/src/rawcam/)，Arduino ESP32 3.3.12 的全局驱动保持原样。

[驱动补丁](../evidence/raw8-driver.patch)覆盖 [esp32-camera](../reference/esp32-camera/) 的七份 C 文件和 `esp_camera.h`。[生成器](../tools/prepare_driver.py)另从 [esp_cam_sensor](../reference/esp-video-components/esp_cam_sensor/) 摘取 [CIF 寄存器表](../firmware/Raw8Probe/src/rawcam/raw8_reference/common_cif.h)，保留原有版权与许可。项目编写的[传感器适配代码](../firmware/Raw8Probe/src/rawcam/raw8_sensor.c)及[接口头文件](../firmware/Raw8Probe/src/rawcam/include/raw8_port.h)通过哈希核验。上游提交和许可见[第三方声明](../THIRD_PARTY_NOTICES.md)。

RAW 接收路径从每个 32 位 I2S DMA 字的 `sample1` 中提取一个传感器字节，逐个导出，不使用灰度路径的隔字节提取，也不做 JPEG 解码。DMA 中间填充不进入导出文件。

[传感器设置](../firmware/Raw8Probe/src/rawcam/raw8_sensor.c)遵循 Espressif `esp_cam_sensor` 的顺序。RAW 配置放在所有通用初始化之后，避免后续尺寸或格式设置将其覆盖。

1. 加载公共 CIF 初始化配置和 RAW 寄存器表。
2. 执行等效于 `set_outsize(800,640)` 的设置，指定 **800 × 640** 输出。
3. 设置本实验较慢的时钟参数 `CLKRC=0x07`、`R_DVP_SP=0x03`。
4. 固定控制参数并回读关键位。

官方 RAW 表原名含 `1600x1200`，实际输出尺寸还取决于后续配置。`FRAMESIZE_SVGA` 仅供原初始化接口调用。RAW 分支在 `cam_hal` 接收布局和帧缓冲元数据两处都指定 800 × 640，避免误报为 800 × 600。接收和输出均为每像素 1 字节，每帧应为 **512,000 字节**。

程序请求 20 MHz 的 XCLK，实际帧间隔由 VSYNC 时间戳测量，PCLK 频率尚未实测。v1 在 DVP 分频为 8 时实测只输出 355 行。v2 恢复参考表的分频 3，并加入运行时分频命令。

两个 PCNT 硬件计数器并行工作，一个在 HREF 高电平期间数 PCLK 上升沿，另一个数 HREF 上升沿。对连续两次 VSYNC 处的读数取差，检查有效字节时钟和行数是否分别为 512,000 和 640。还需单独分析逐行数据和验证 Bayer 排列。

## 命令与数据包

启动时进入 JPEG QVGA 自检模式，主机发送 `RAW` 后才切换。相机采完一帧后停止 DMA，保留单帧缓冲区，发送数据包后等待下一条命令。

| 命令 | 行为 |
|---|---|
| `INFO` | 返回身份、PSRAM、模式、寄存器及接收统计。 |
| `JPEG` | 重新初始化为 JPEG QVGA。 |
| `RAW` | 重新初始化为实验 RAW8 模式。 |
| `SET exposure_code gain_index` | 在 RAW 模式下设定曝光寄存器码 0–1200 和旧驱动增益表索引 0–30，回读结果随响应返回。 |
| `CLOCK sensor_clock_code dvp_divider` | v2 在 RAW 模式下接受传感器 CLKRC 0–63 和 DSP DVP 分频 1–127。每次修改后回读确认并复查时序。 |
| `CAPTURE` | 采一帧后停止 DMA，再发送图像包。 |

命令以 LF 结尾。所有响应使用 `OVCAP1\r\n` 帧头。28 字节小端序包头的 Python 格式为 `<8sHHIIII`，依次包含魔数、版本（1）、包类型（1 状态、2 图像、3 错误）、元数据字节数、负载字节数、元数据 CRC32 和负载 CRC32。两项校验均用 IEEE/zlib CRC32，空负载 CRC 为 0。UTF-8 JSON 紧随包头，之后是二进制负载。

ROM 和串口桥的启动日志应位于数据包之外。若日志混入元数据或负载并造成 CRC 不符，[接收端](../tools/capture.py)会拒绝该帧。电脑保留接收到的字节流 `wire.bin` 供排查。

## 曝光、增益和 Bayer 核验

驱动将曝光码拆分写入传感器寄存器 `REG04[1:0]`、`AEC`、`REG45[5:0]`。增益是查表索引。曝光码与微秒、增益索引与 dB 的换算均未验证。元数据保留实际寄存器值，`COM8` 的 AGC 和 AEC 位必须关闭。

程序请求关闭 AWB、AWB gain、raw gamma、LENC、BPC/WPC 和 DSP AEC，并回读关键位。RAW 路径是否还有其他黑电平校正或传感器内部处理，仍需实验确认。

Bayer 初始参考为 BGGR。固件逐帧记录翻转、镜像和窗口寄存器，始终报告 `bayer_verified=false`。按[硬件搭建教程](hardware.md)另行采集红、绿、蓝靶核验。文件名、格式枚举或能成功去马赛克都不足以确认 Bayer 排列。

## 构建与更新相机应用

先按[采集工具说明](../tools/README.md)启用 Python 3.11 环境。在仓库根目录执行以下命令，无需连接设备即可核对驱动并编译应用。实机操作前再在当前 PowerShell 会话设置 `$port` 和 `$env:DIFFUSERCAM_CAMERA_MAC`。

```powershell
python -B tools/prepare_driver.py
& .\tools\build_firmware.ps1
```

发布版相机应用使用 Arduino CLI 1.5.1 和 ESP32 3.3.12 核心完成编译核验。[驱动清单](../evidence/local-driver-manifest.json)覆盖 24 个文件。[相机构建清单](../evidence/compiled-source-manifest.json)记录 `firmware/Raw8Probe/` 下包括 README 在内的 27 个文件。两份清单对应发布版源码。实测数据采自补充署名之前的版本，本次编译核验未烧录设备或重新采集。

备份、`wire.bin`、采集日志和编译产物可能含设备标识或本机路径，请保留在本地。

**写入前核对分区布局。** 实验板使用自定义[分区表](../firmware/Raw8Probe/partitions.csv)，`app0` 从 `0x10000` 起，容量 `0x3c0000`。默认 `huge_app` 的容量为 `0x300000`。首次 4 MiB 备份后，容量检查发现差异，在修改应用前中止写入。核对后工程已复用原板分区表。

仅在确认板卡兼容且准备更新应用时执行下方命令。先让 ESP32-CAM 进入下载模式。空白板或分区不同的板卡需单独配置。

```powershell
python .\tools\program_camera.py --port $port --action flash
```

[更新工具](../tools/program_camera.py)先以 `--chip esp32` 查询 ROM 身份，核对预期 MAC，默认备份当前全部 4 MiB 闪存。如无本项目已验证的最新备份，请保留默认的全片备份流程。脚本检查分区 MD5、应用类型、位置和容量，并核对备份、项目编译产物和设备当前的分区表是否一致。

脚本仅写入 `0x10000` 的应用，并要求 esptool 散列验证成功。串口桥、引导程序和分区表保持不变，不擦除整个闪存。烧录后摄像头仍处于下载模式，需移除 IO0–GND 跳线并重新上电。

## 采集示例

下面是供连接实机后使用的示例命令，不代表已有采集记录。

```powershell
python .\tools\capture.py --port $port --mode jpeg --frames 1 --label baseline
python .\tools\capture.py --port $port --mode raw --frames 1 --label first_raw
python .\tools\capture.py --port $port --mode raw --frames 20 --exposure-code 160 --gain-index 0 --label repeat_flat
```

每组输出目录自动带时间戳，状态、`wire.bin`、图像数据、JSON 和 RAW 显示预览独立保存。512 kB 的 RAW 帧在 115200 波特的串口桥上传输至少需约 45 秒，20 帧请预留 15 分钟以上。采集优先保证单帧完整可靠。

[检查采集结果](../tools/README.md) · [重建新采集数据](hardware.md#new-captures)
