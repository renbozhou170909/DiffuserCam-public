**English** · [简体中文](firmware.md)

# RAW8 firmware for the ESP32-CAM and OV2640

[Home](../README.md) · [Capture tools](../tools/README.en.md) · [Hardware](hardware.en.md) · [Data](data.en.md) · [MATLAB](../matlab/README.en.md)

The [Raw8Probe sketch](../firmware/Raw8Probe/Raw8Probe.ino) targets a verified classic ESP32-CAM with the AI Thinker pinout. The XIAO ESP32-S3 runs a [separate UART bridge sketch](../firmware/XIAO_UART_Bridge/XIAO_UART_Bridge.ino) at 115200 baud. Flash the camera application only to the ESP32-CAM.

## RAW8 data path and frame geometry

The sketch uses the [local driver](../firmware/Raw8Probe/src/rawcam/). The system-wide Arduino ESP32 3.3.12 driver stays unchanged.

The [patch](../evidence/raw8-driver.patch) covers seven C files and `esp_camera.h` from [esp32-camera](../reference/esp32-camera/). The [generator](../tools/prepare_driver.py) also extracts the [CIF register table](../firmware/Raw8Probe/src/rawcam/raw8_reference/common_cif.h) from [esp_cam_sensor](../reference/esp-video-components/esp_cam_sensor/) and retains its copyright and license. The hand-written [sensor adapter](../firmware/Raw8Probe/src/rawcam/raw8_sensor.c) and [port header](../firmware/Raw8Probe/src/rawcam/include/raw8_port.h) are checked by hash. See [third-party notices](../THIRD_PARTY_NOTICES.en.md) for the pinned revisions and upstream terms.

The RAW path reads each sensor byte from `sample1` in a 32-bit I2S DMA word. It exports every byte without the grayscale routine’s alternate-byte extraction or any JPEG decoding. DMA padding stays out of the file.

The [sensor setup](../firmware/Raw8Probe/src/rawcam/raw8_sensor.c) follows the Espressif `esp_cam_sensor` sequence after generic initialization, so later size and format calls cannot overwrite the RAW settings.

1. Apply the common CIF initialization and the RAW register table.
2. Set the output size to **800 × 640** with the equivalent of `set_outsize(800,640)`.
3. Apply the slower clocks `CLKRC=0x07` and `R_DVP_SP=0x03`.
4. Set fixed controls and read back the key bits.

The register table name contains `1600x1200`, but the output size depends on the subsequent configuration. `FRAMESIZE_SVGA` serves only the initial API call. In RAW mode both the `cam_hal` receive layout and framebuffer metadata specify 800 × 640 instead of 800 × 600. Each pixel occupies one byte on input and output. Expect **512,000 bytes** per frame.

The sketch requests a 20 MHz XCLK and measures frame intervals from VSYNC timestamps. The PCLK frequency remains unmeasured. Version 1 produced only 355 rows with DVP divider 8. Version 2 restores divider 3 from the reference table and adds runtime clock control.

Two PCNT units count PCLK rising edges while HREF is high and HREF rising edges independently. Check the differences between consecutive VSYNC events for 512,000 active byte clocks and 640 rows. Inspect row quality and verify the Bayer pattern separately.

## Commands and packets

The board boots in JPEG QVGA self-test mode. Send `RAW` to switch. After capturing one frame, the firmware stops DMA, holds the single framebuffer, sends the packet and waits for another command.

| Command | Response or action |
|---|---|
| `INFO` | Report identity, PSRAM, mode, registers and receiver statistics. |
| `JPEG` | Reinitialize in JPEG QVGA mode. |
| `RAW` | Reinitialize in experimental RAW8 mode. |
| `SET exposure_code gain_index` | In RAW mode, set exposure register code 0–1200 and legacy gain table index 0–30. The response includes readback values. |
| `CLOCK sensor_clock_code dvp_divider` | In RAW mode, v2 accepts sensor CLKRC 0–63 and DSP DVP divider 1–127. Verify readback and recheck timing after each change. |
| `CAPTURE` | Capture one frame, stop DMA and transmit the image packet. |

Terminate each command with LF. Every response starts with `OVCAP1\r\n`. The 28-byte little-endian header uses the Python format `<8sHHIIII`. Its fields, in order, are magic, version (1), packet kind (1 status, 2 image, 3 error), metadata length in bytes, payload length in bytes, metadata CRC32 and payload CRC32. Both checksums use IEEE/zlib CRC32. An empty payload has CRC 0. UTF-8 JSON follows the header, then the binary payload.

ROM and bridge startup messages belong outside packets. If extra bytes corrupt the metadata or payload, the [receiver](../tools/capture.py) rejects the packet on CRC mismatch. The host saves the received byte stream to `wire.bin` for diagnosis.

## Exposure, gain and Bayer checks

The driver splits the exposure code across sensor registers `REG04[1:0]`, `AEC` and `REG45[5:0]`. Gain is a lookup-table index. These values have no verified conversion to microseconds or dB. Metadata includes actual register values. The AGC and AEC bits in `COM8` must be clear.

The firmware requests that AWB, AWB gain, raw gamma, LENC, BPC/WPC and DSP AEC be disabled and reads back key bits. Additional black-level corrections or internal sensor processing in the RAW path remain unverified.

BGGR is the initial assumption. The firmware records mirror, flip and window registers on each frame and always reports `bayer_verified=false`. Check the red, green and blue targets separately using [the hardware guide](hardware.en.md). A filename, format enumeration or plausible demosaiced image cannot establish the Bayer order.

## Build and update a compatible camera

Activate the Python 3.11 environment in the [capture tools guide](../tools/README.en.md). From the repository root, verify the driver and compile the application without connecting a device. Set `$port` and `$env:DIFFUSERCAM_CAMERA_MAC` in the current PowerShell session only for hardware operations.

```powershell
python -B tools/prepare_driver.py
& .\tools\build_firmware.ps1
```

The camera application was compiled with Arduino CLI 1.5.1 and the ESP32 3.3.12 core. [Driver hashes](../evidence/local-driver-manifest.json) cover 24 files. The [camera build manifest](../evidence/compiled-source-manifest.json) covers all 27 files in `firmware/Raw8Probe/`, including its README. These records identify the release sources. The captured measurements predate the attribution changes. The release build check did not flash a board or repeat the captures.

Keep backups, `wire.bin`, capture logs and build outputs private. They may contain identifiers or host paths.

**Check the partition layout before writing.** The verified board uses a custom [partition table](../firmware/Raw8Probe/partitions.csv) with `app0` at `0x10000` and size `0x3c0000`. The standard `huge_app` size is `0x300000`. The first 4 MiB backup exposed this difference. A size check stopped the update before the application changed. The project now uses the original board’s partition layout.

Only use the following command on a verified compatible board that you intend to update. Put the ESP32-CAM in download mode first. A blank board or a different partition layout requires a separate setup.

```powershell
python .\tools\program_camera.py --port $port --action flash
```

The [updater](../tools/program_camera.py) reads the ROM identity with `--chip esp32`, checks the expected MAC and by default backs up all 4 MiB of flash. Keep the default backup procedure unless you have a verified current backup from this project. It checks the partition MD5, application type, offset and capacity, then compares the backup with both the compiled table and the live device table.

The updater writes only the application at `0x10000` and requires successful hash verification from esptool. It leaves the bridge, bootloader and partition table untouched and performs no full-chip erase. After programming, the camera remains in download mode. Remove the IO0–GND jumper and power-cycle the board.

## Capture examples

These are example commands for a connected camera. They do not document completed captures.

```powershell
python .\tools\capture.py --port $port --mode jpeg --frames 1 --label baseline
python .\tools\capture.py --port $port --mode raw --frames 1 --label first_raw
python .\tools\capture.py --port $port --mode raw --frames 20 --exposure-code 160 --gain-index 0 --label repeat_flat
```

Each capture session gets a timestamped directory with status, `wire.bin`, image files, JSON and separate RAW display previews. A 512 kB RAW frame takes about 45 seconds or more over the 115200-baud bridge. Allow at least 15 minutes for 20 frames. The design prioritizes complete single frames over video throughput.

[Check the captures](../tools/README.en.md) · [Reconstruct your own data](hardware.en.md#new-captures)
