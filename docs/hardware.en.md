**English** · [简体中文](hardware.md)

# Build a lensless camera with an ESP32-CAM

[Home](../README.md) · [MATLAB](../matlab/README.en.md) · [Capture](../tools/README.en.md) · [Rect45](../examples/rect45/README.en.md)

A piece of double-sided tape acts as a diffuser. It spreads light from a small bright dot into a textured pattern on the sensor. Record this pattern to measure the camera’s point spread function (PSF). Then display the letter E on the same screen and use the PSF to reconstruct it. **Between calibration and capture, change only the image on the screen. Keep the camera, mask and screen fixed.**

<p align="center">
  <img src="./images/setup.jpg" width="42%" alt="Camera facing a screen displaying the letter E in a darkened room">
  <img src="./images/mount.jpg" width="23.6%" alt="Camera on its mounting bracket">
  <img src="./images/camera-board.png" width="30.3%" alt="Close-up of the ESP32-CAM, the tape over the OV2640 lens barrel and the power leads">
</p>

To reproduce the original experiment without building a camera, use [point frame 033 and scene frame 073](../data/09_Rect45/README.en.md) with the [MATLAB guide](../matlab/README.en.md#measured). Follow the steps below to collect your own data.

## 1. Assemble and align the camera

![Light from a point on the display passes through a rectangular aperture and a tape diffuser to the OV2640 sensor on the ESP32-CAM](./images/optical-path-en.svg)

The diagram shows the aperture and diffuser separately for clarity. On the camera, the electrical tape sits directly on the diffuser.

| Part | Assembly notes |
|---|---|
| ESP32-CAM with OV2640 | Use the classic AI Thinker pinout. Disconnect power and remove the lens elements. Keep the barrel, sensor and ribbon cable in place. Avoid touching the sensor surface. |
| Double-sided tape and rectangular aperture | Stretch one layer of clear double-sided tape across the barrel rim, clear of the sensor. Apply electrical tape to the side facing the screen, leaving a rectangular opening. |
| Screen and stand | Face the screen toward the camera. Fix the distance and brightness, disable automatic dimming and reduce reflections. Prepare a small bright dot, the [E target](../matlab/assets/waller_simulation/groundtruth/e_target.png) and a full black screen. |
| XIAO ESP32-S3, USB data cable and camera power supply | Use the XIAO as a USB-to-UART bridge. Power the camera separately according to its board specifications. Connect both boards to a common ground. |

The Rect45 archive does not specify the aperture dimensions, tape thickness, diffuser-to-sensor distance or object distance. Record these for your own rig, along with the tape type and the size of the dot on the screen. In a test exposure, look for a clearly textured pattern with no large saturated areas. Recalibrate if you move the aperture or replace the tape.

## 2. Wire the serial bridge and check the firmware

Disconnect power before wiring. The connections below follow the [bridge firmware](../firmware/XIAO_UART_Bridge/XIAO_UART_Bridge.ino) and [Seeed’s pinout](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/). The UART runs at 115200 baud, 8N1.

| XIAO ESP32-S3 | ESP32-CAM | Signal direction |
|---|---|---|
| D7 / GPIO44, RX | U0T | Camera → computer |
| D6 / GPIO43, TX | U0R | Computer → camera |
| GND | GND | Common ground |

Follow the [Python 3.11 setup instructions](../tools/README.en.md#environment) in PowerShell at the repository root. Keep the environment active for the rest of the capture steps. If both boards already have the correct firmware, skip the expandable section.

<details>
<summary>First-time firmware setup</summary>

The reference build used Arduino ESP32 core 3.3.12. After configuring Arduino CLI, run the following commands. The first builds the firmware for both boards. The second regenerates the driver in a local folder and compares it with the bundled copy. Neither command writes to a device.

```powershell
& .\tools\build_firmware.ps1 -Target all
python -B tools/prepare_driver.py
```

1. In Arduino IDE, select the XIAO ESP32-S3, choose **Hardware CDC + JTAG** and enable **USB CDC On Boot**. Flash the bridge sketch to the XIAO. Look for `[READY]` in the serial monitor at startup, then close the monitor to release the port.
2. The ESP32-CAM runs [Raw8Probe](firmware.en.md). Use the [application updater](../tools/program_camera.py) only after verifying the camera’s identity and confirming that its existing 4 MiB flash layout matches the project’s [partition table](../firmware/Raw8Probe/partitions.csv). The updater preserves the bootloader and partitions and writes only the application. A blank board or one with a different layout needs a separate bootloader and partition setup for that board. Stop if a check fails.
3. The bridge has no DTR/RTS connection for automatic camera reset. After updating the camera application, disconnect the IO0-to-GND jumper used for download mode and power-cycle the camera to boot normally.

</details>

Verify the MAC address of the **ESP32-CAM controller**. The [identity check](../tools/camera_identity.py) expects an `ESP32-D0WDQ6-V3`. Enter the serial port assigned to the XIAO and the MAC address of the ESP32-CAM. Use six hexadecimal byte pairs separated consistently by colons or hyphens. The archive label `camera-01` is for offline analysis only.

```powershell
python -m serial.tools.list_ports -v
$port = Read-Host 'XIAO serial port'
$env:DIFFUSERCAM_CAMERA_MAC = Read-Host 'Verified ESP32-CAM MAC'
python -B tools/capture.py --port $port --mode info --label device
```

Continue when the command reports `"success": true`. If the camera does not respond, make sure no other application has the port open. Check that each TX pin connects to the other board’s RX pin, that the boards share ground and that the camera has booted normally.

## 3. Verify the Bayer pattern

Rect45 used exposure code **45** and gain index **0**. These are driver settings with no direct conversion to milliseconds or dB. Start with these values, adjust for the available light and then keep the settings fixed. The helper below captures two frames per condition. A frame takes about 46 seconds to transfer. Keep the target steady until the command finishes.

```powershell
$batch = 'data/inbox/demo01'
$code = 45
function Save-DiffuserCamPair([string]$label) {
    $out = Join-Path $batch $label
    python -B tools/capture.py --port $port --mode raw --frames 2 --exposure-code $code --gain-index 0 --label $label --out $out
    if ($LASTEXITCODE -ne 0) { throw "Capture failed for $label" }
    python -B tools/check_data.py --folder $out
    if ($LASTEXITCODE -ne 0) { throw "RAW check failed for $label" }
}
```

**Run one line at a time, after setting up the corresponding target.** Use a new batch name in place of `demo01` for each run. The capture script refuses to overwrite an existing output folder.

```powershell
Save-DiffuserCamPair red       # Full-screen red
Save-DiffuserCamPair green     # Full-screen green
Save-DiffuserCamPair blue      # Full-screen blue
Save-DiffuserCamPair dark      # Block all light from reaching the sensor
```

Run the Bayer check in the same PowerShell session. If the signal is too weak or the color targets saturate the sensor, adjust brightness or exposure and repeat the entire set.

```powershell
$proof = "$batch/bggr.json"
python -B tools/verify_bayer.py --red "$batch/red" --green "$batch/green" --blue "$batch/blue" --dark "$batch/dark" --out $proof
```

Use the G1 sampling below only when the console reports both `"verified": true` and `"candidate": "BGGR"`. Repeat the check if you change the sensor window, mirroring or flip settings. Each RAW8 frame has 800 columns and 640 rows for a total of 512,000 bytes. In MATLAB, `raw(1:2:end,2:2:end)` extracts the first green plane (G1) with 320 rows and 400 columns.

## 4. Capture the point source, the E and their backgrounds

Uncover the camera. Approximate a point source with a small bright dot at the center of a black screen. Make the dot as small as possible while keeping a measurable signal. Work down the table one row at a time. Keep the backlight and room lighting unchanged when displaying black.

| Screen | PowerShell command | Purpose |
|---|---|---|
| Centered bright dot on black | `Save-DiffuserCamPair point` | PSF calibration |
| All black | `Save-DiffuserCamPair point_bg` | Calibration background |
| White E on black | `Save-DiffuserCamPair scene` | Scene measurement |
| All black | `Save-DiffuserCamPair scene_bg` | Scene background |

Each folder should contain two complete RAW files with matching JSON files. Check for `"success": true` in each `session.json`. Generate the point-source histograms and the scene quality report with these commands.

```powershell
$env:DIFFUSERCAM_BAYER_REPORT = (Resolve-Path -LiteralPath $proof).Path
python -B tools/psf_pilot.py "$batch/point/frame_0000.json" --out "$batch/pilot"
python -B tools/analyze_raw8.py "$batch/scene" --out "$batch/quality.json"
```

Inspect the exposure readback, unusual rows, receiver errors and the number of pixels saturated at 255. Previews use contrast stretching. Use the RAW values for quantitative analysis.

<a name="new-captures"></a>

## 5. Reconstruct your captures in MATLAB

**The original Rect45 frames 033 and 073 have no matched background frames.** The reference reconstruction retains the sensor offset. To reproduce it, follow the [MATLAB guide](../matlab/README.en.md#measured).

The example below uses the new captures from step 4. It subtracts a separate mean black-screen background from each of the point and scene measurements. The fully covered dark frames from step 3 serve only to verify the Bayer pattern. Do not subtract them again.

In MATLAB, set the current folder to the repository root. If you changed `demo01`, use the same batch name here. This example uses the expanded Rect45 grid and the [shared solver](../matlab/reconstruct_lensless.m). It leaves the reference experiment manifests unchanged.

```matlab
addpath('matlab')
batch = fullfile('data', 'inbox', 'demo01');
geo = struct('format','BGGR RAW8','height',640,'width',800,'row_stride_bytes',800);
labels = {'point','point_bg','scene','scene_bg'};
avg = cell(1,4);
for k = 1:4
    folder = fullfile(batch, labels{k});
    frames = zeros(320,400,2);
    for j = 1:2
        name = sprintf('frame_%04d.json', j-1);
        meta = jsondecode(fileread(fullfile(folder,name)));
        frames(:,:,j) = read_raw8_g1(fullfile(folder,meta.raw_file),geo,meta.sha256);
    end
    avg{k} = mean(frames,3);
end
h = max(avg{1} - avg{2}, 0);
assert(sum(h(:)) > 0, 'Check the point and its background.')
h = h / sum(h(:));
y = avg{3} - avg{4};
gridSpec = struct('objectSize',[640 800],'fftSize',[960 1200],'cropStart',[321 401]);
fit = reconstruct_lensless(h, y, 1e-8, 5000, gridSpec);
disp([fit.converged, fit.relativeGradientMapping, fit.relativePrimalDualGap])
imagesc(fit.coefficient(161:480,201:600))
axis image off
colormap gray
```

After background subtraction, the code clips negative PSF values to zero and normalizes the PSF to a unit sum. It keeps signed values in the scene measurement. The image shows the central crop of the reconstruction.

If `fit.converged` is false, the displayed image is an intermediate result. If the solver converges but the letter is distorted, first check background pairing, saturation and mask movement. Then check whether a point near the edge of the field produces approximately the same pattern as a shifted copy of the central PSF.

New captures under `data/inbox/` may contain serial logs, device identifiers and local paths. Review and anonymize them before sharing. See the [data verification notes](../index/verification.en.md).

[Project home](../README.md) · [Run all four experiments](../matlab/README.en.md#reproduce) · [Check the results](../matlab/README.en.md#results)
