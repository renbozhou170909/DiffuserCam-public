[English](THIRD_PARTY_NOTICES.en.md) · **简体中文**

# 材料来源与第三方声明

[项目首页](README.zh-CN.md) · [许可范围](LICENSE-SCOPE.zh-CN.md) · [实测数据](docs/data.md) · [相机固件](docs/firmware.md)

## 相机驱动

[Raw8Probe.ino](firmware/Raw8Probe/Raw8Probe.ino) 记录了下列两个上游提交。参考目录保留了用于对照的选定文件。

| 来源 | 随附文件 | 适用条款 |
|---|---|---|
| [Espressif esp32-camera](https://github.com/espressif/esp32-camera/tree/f37e65608f709bd94846dee01d947f02ae07c0b0) · `f37e65608f709bd94846dee01d947f02ae07c0b0` | [驱动和 OV2640 参考文件](reference/esp32-camera/) | [Apache-2.0](reference/esp32-camera/LICENSE) 及各文件原有声明 |
| [Espressif esp-video-components](https://github.com/espressif/esp-video-components/tree/3ae2756e21c5f85ed8d9809100ab02d079347a79/esp_cam_sensor) · `3ae2756e21c5f85ed8d9809100ab02d079347a79` | [esp_cam_sensor 的 OV2640 参考文件](reference/esp-video-components/esp_cam_sensor/) | [Apache-2.0](reference/esp-video-components/esp_cam_sensor/LICENSE) 及各文件原有声明 |

[本地驱动](firmware/Raw8Probe/src/rawcam/)保留[许可文本](firmware/Raw8Probe/src/rawcam/LICENSE)。[生成脚本](tools/prepare_driver.py)记录处理步骤，[补丁](evidence/raw8-driver.patch)覆盖 `esp32-camera` 的七份 C 文件及一份相机头文件。

| 本地驱动文件 | 本项目改动 |
|---|---|
| `esp_camera.c`、`cam_hal.c`、`ll_cam.c` | 适配 RAW8 初始化、帧尺寸、采样解包、时序和接收统计 |
| `ov2640.c`、`sccb-ng.c` | 调整传感器模式、寄存器页选择和读写故障统计 |
| `sensor.c`、`xclk.c` | 改用本地头文件路径 |
| `include/esp_camera.h` | 去除图像转换接口依赖 |

另一个上游组件提供了 [OV2640 模式表](reference/esp-video-components/esp_cam_sensor/sensors/ov2640/)。脚本从中单独摘取 `ov2640_settings_cif` 生成 [common_cif.h](firmware/Raw8Probe/src/rawcam/raw8_reference/common_cif.h)。[raw8_sensor.c](firmware/Raw8Probe/src/rawcam/raw8_sensor.c) 使用该表及 RAW8 寄存器序列。摘录与适配的来源分别记录在文件内，不计入上述八份补丁。

**OpenMV。** 部分 OV2640、SCCB 和传感器源码与头文件含有 OpenMV 代码。请保留原作者署名及 [MIT 授权与免责声明](licenses/OpenMV-MIT.txt)。[OV2640 寄存器定义](firmware/Raw8Probe/src/rawcam/raw8_reference/ov2640_regs.h)及其上游副本同时保留 Espressif 和 OpenMV 的声明。

## 计算成像

成像原理参考 Antipa 等的 [DiffuserCam: Lensless Single-exposure 3D Imaging](https://doi.org/10.1364/OPTICA.5.000001)，*Optica* **5**，1–9（2018）。Waller Lab 的[三维实现](https://github.com/Waller-Lab/DiffuserCam)采用 [BSD-3-Clause](https://github.com/Waller-Lab/DiffuserCam/blob/c8516cb8f482c2bb15e75ebebd91a74b88732c95/LICENSE)。本项目独立实现固定物距的二维求解器，未打包上游 MATLAB 发行文件或论文插图。

<a id="calibration"></a>

## 仿真标定

[E 仿真](examples/simulation/README.md)采用 [DiffuserCam Lensless Mirflickr Dataset（DLMD）](https://waller-lab.github.io/LenslessLearning/dataset.html) 的外部 PSF。[清单](matlab/assets/waller_simulation/manifest.json)记录校验值和本地存放路径。请另行取得[原始 PNG](https://huggingface.co/datasets/bezzam/DiffuserCam-Lensless-Mirflickr-Dataset/tree/main)，并按 [MATLAB 指南](matlab/README.md#simulation)放置。发布版含项目自制 E 靶图、计算结果与指标，未收录外部标定原图、直接展示该 PSF 的预览或第三方场景图。`data/` 中的 34 份 PSF 数组均来自本项目实测。

按数据集作者的说明，使用 DLMD 开展研究时请引用下列文献。

Kristina Monakhova, Joshua Yurtsever, Grace Kuo, Nick Antipa, Kyrollos Yanny, and Laura Waller. [Learned reconstructions for practical mask-based lensless imaging](https://doi.org/10.1364/OE.27.028075). *Optics Express* **27**, 28075–28090 (2019)。

## 单独安装的依赖

[Python 依赖](tools/requirements.txt)、MATLAB 和 [Arduino-ESP32](https://github.com/espressif/arduino-esp32/blob/3.3.12/LICENSE.md) 均需另行安装。发布版未打包开发板 SDK、已编译固件、MATLAB 运行环境或 Python 安装包。另行分发编译后的固件前，请核对实际链接组件的许可。
