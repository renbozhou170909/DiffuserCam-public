**English** · [简体中文](THIRD_PARTY_NOTICES.md)

# Sources and third-party notices

[Home](README.md) · [License scope](LICENSE-SCOPE.md) · [Capture sets](docs/data.en.md) · [Firmware](docs/firmware.en.md)

## Camera driver

The two commits below are also recorded in [Raw8Probe.ino](firmware/Raw8Probe/Raw8Probe.ino). The reference directories contain selected upstream files for comparison.

| Source | Included files | Terms |
|---|---|---|
| [Espressif esp32-camera](https://github.com/espressif/esp32-camera/tree/f37e65608f709bd94846dee01d947f02ae07c0b0) · `f37e65608f709bd94846dee01d947f02ae07c0b0` | [Driver and OV2640 references](reference/esp32-camera/) | [Apache-2.0](reference/esp32-camera/LICENSE) plus the notices in individual files |
| [Espressif esp-video-components](https://github.com/espressif/esp-video-components/tree/3ae2756e21c5f85ed8d9809100ab02d079347a79/esp_cam_sensor) · `3ae2756e21c5f85ed8d9809100ab02d079347a79` | [esp_cam_sensor OV2640 references](reference/esp-video-components/esp_cam_sensor/) | [Apache-2.0](reference/esp-video-components/esp_cam_sensor/LICENSE) plus the notices in individual files |

The [local driver](firmware/Raw8Probe/src/rawcam/) carries its [license](firmware/Raw8Probe/src/rawcam/LICENSE). The [generator](tools/prepare_driver.py) records the transformation. The [patch](evidence/raw8-driver.patch) covers seven C files and the camera header from `esp32-camera`.

| File in the local driver | Project changes |
|---|---|
| `esp_camera.c`, `cam_hal.c`, `ll_cam.c` | Configure RAW8, handle frame sizes and sample packing, report timing and receive statistics. |
| `ov2640.c`, `sccb-ng.c` | Configure sensor modes and register banks, and report read and write errors. |
| `sensor.c`, `xclk.c` | Resolve includes against local headers. |
| `include/esp_camera.h` | Omit the image conversion interface. |

The other component supplies the [OV2640 mode tables](reference/esp-video-components/esp_cam_sensor/sensors/ov2640/). The generator extracts only `ov2640_settings_cif` into [common_cif.h](firmware/Raw8Probe/src/rawcam/raw8_reference/common_cif.h). [raw8_sensor.c](firmware/Raw8Probe/src/rawcam/raw8_sensor.c) applies this table and the RAW8 register sequence. These files have separate provenance from the eight-file patch.

**OpenMV.** Some OV2640, SCCB and sensor sources and headers include OpenMV code. Keep the original credits and the [MIT permission and disclaimer](licenses/OpenMV-MIT.txt). The [OV2640 register definitions](firmware/Raw8Probe/src/rawcam/raw8_reference/ov2640_regs.h) carry both Espressif and OpenMV notices, as does the corresponding upstream copy.

## Computational imaging

The optical model follows Antipa et al., [DiffuserCam: Lensless Single-exposure 3D Imaging](https://doi.org/10.1364/OPTICA.5.000001), *Optica* **5**, 1–9 (2018). Waller Lab publishes a [3D implementation](https://github.com/Waller-Lab/DiffuserCam) under [BSD-3-Clause](https://github.com/Waller-Lab/DiffuserCam/blob/c8516cb8f482c2bb15e75ebebd91a74b88732c95/LICENSE). This project implements a separate 2D solver at a fixed object distance. The upstream MATLAB distribution and published figures are not bundled.

<a id="calibration"></a>

## Simulation calibration

The [DiffuserCam Lensless Mirflickr Dataset (DLMD)](https://waller-lab.github.io/LenslessLearning/dataset.html) provides the external PSF used for the [E simulation](examples/simulation/README.en.md). The [manifest](matlab/assets/waller_simulation/manifest.json) contains its checksum and the path where you can place your own copy. Obtain the [original PNG](https://huggingface.co/datasets/bezzam/DiffuserCam-Lensless-Mirflickr-Dataset/tree/main) separately and follow the [MATLAB guide](matlab/README.en.md#simulation). The release includes the project's E chart, calculated results and metrics. It excludes the calibration image, direct PSF previews and third-party scenes. The 34 PSF arrays in `data/` come from the project's own captures.

For research that uses DLMD, the dataset authors request the following citation.

Kristina Monakhova, Joshua Yurtsever, Grace Kuo, Nick Antipa, Kyrollos Yanny, and Laura Waller. [Learned reconstructions for practical mask-based lensless imaging](https://doi.org/10.1364/OE.27.028075). *Optics Express* **27**, 28075–28090 (2019).

## Separately installed dependencies

The [Python requirements](tools/requirements.txt), MATLAB and [Arduino-ESP32](https://github.com/espressif/arduino-esp32/blob/3.3.12/LICENSE.md) are installed separately. The release contains no board SDK, prebuilt firmware, MATLAB runtime or Python packages. Review the terms of all linked components before redistributing a compiled firmware image.
