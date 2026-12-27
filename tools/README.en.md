**English** · [简体中文](README.md)

# Capture and verify RAW8 frames

[Home](../README.md) · [Hardware](../docs/hardware.en.md) · [Firmware](../docs/firmware.en.md) · [Data](../docs/data.en.md) · [MATLAB](../matlab/README.en.md)

<a name="environment"></a>

## Set up Python 3.11

Open PowerShell at the repository root. Use a current Python 3.11 build and a separate environment for the [capture dependencies](requirements.txt). The local MATLAB experiments do not need Python.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r tools/requirements.txt
python -m pip check
```

Keep this session open. In a fresh session, activate the environment again. If activation is unavailable, replace `python` in each command with `.\.venv\Scripts\python.exe`. The [Python 3.9 dependency list](requirements-legacy-py39.txt) records the original environment for historical comparisons. [Python 3.9 has reached end of life](https://peps.python.org/pep-0596/).

## Check the archive offline

```powershell
python -B tools/check_data.py
python -B tests/replay_wire.py
python -B tools/psf_pilot.py data/06_PSF27/point/005_PSF_P01_e060.json --out runs/P01
```

These checks run without a serial port or camera.

1. [Check the data](check_data.py) against the frame manifests, sender and receiver CRCs, file hashes and point positions. Recompute 34 point spread functions (PSFs) and 59 G1 measurements.
2. [Replay a packet](../tests/replay_wire.py) assembled from the original P01 payload to test the receiver.
3. [Inspect the point source](psf_pilot.py) on the two green planes, G1 and G2. Use a new output folder each time.

## Find the correct calibration and background

~~~powershell
python -B tools/optics.py 074
~~~

Pass any frame ID from `001` to `094` to [optics.py](optics.py). Paths are relative to the repository root. In the returned JSON, `frame.background` identifies the background for the selected frame. Each entry in `psfs` has a separate `background` used to build that kernel. Keep missing values (`null`) as recorded.

For frame `089`, `frame.psf` lists the three-plane selection and `frame.dictionary` lists all calibration positions. Browse the [pairing table](../index/pairings.en.csv) or filter the `category` column in the [English frame index](../index/frames.en.csv). See the [verification notes](../index/verification.en.md) for pairing limits.

For Python use, add `tools` to the module search path. The example returns two 320 × 400 arrays for frame `074` and its RectV4 kernel.

~~~python
import sys
sys.path.insert(0, "tools")
from optics import catalogue, measurement, rebuild
catalog = catalogue()
y = measurement(catalog, 74)
h = rebuild(catalog, "RectV4")
~~~

`measurement` supports the 59 IDs with recorded scene measurements. For IDs `091–094` it averages each frame with its companion before subtracting the assigned background. It returns the uncorrected G1 data for `073` and `090`. `rebuild` recomputes each kernel from its point frames and any calibration background, preserving the original numerical precision and normalization.

## Connect the camera and capture frames

The rig uses an ESP32-CAM with the classic AI Thinker pinout and an OV2640 sensor. A XIAO ESP32-S3 acts as the USB-to-UART bridge. Connect D7/GPIO44 to camera U0T and D6/GPIO43 to camera U0R. Share ground and power the camera separately. The serial link runs at 115200 baud, 8N1. See [assembly and wiring](../docs/hardware.en.md).

Verify the **camera’s MAC address** using your board records or local device tools. The serial port belongs to the bridge, but the expected MAC belongs to the camera. Enter six hexadecimal byte pairs, using either colons or hyphens consistently. The live capture and programming tools stop if the address is missing, invalid or mismatched. The archive identifier `camera-01` is for offline use only. Offline checks require no device variables.

```powershell
python -m serial.tools.list_ports -v
$port = Read-Host 'XIAO serial port'
$env:DIFFUSERCAM_CAMERA_MAC = Read-Host 'Verified camera MAC'
python -B tools/capture.py --port $port --mode info --label device
```

After the identity check returns `"success": true`, use the same session for the capture. This example records three point-source frames at exposure code 20 and gain index 0. For the Rect45 settings, see the [hardware guide](../docs/hardware.en.md).

```powershell
python -B tools/capture.py --port $port --mode raw --frames 3 --exposure-code 20 --gain-index 0 --label point_v3
```

- By default, [capture.py](capture.py) saves the RAW session to `data/inbox/<timestamp>_<label>/`. It writes `session.json`, `wire.bin`, per-frame JSON and RAW files, and display previews. Allow about 46 seconds per RAW8 frame. Record the lighting, optical setup, object distance, target and background.
- Keep the rig, exposure code and gain fixed. Turn off the point source and record the corresponding background under a new label. Capture a matching background for the scene as well. Record fully covered dark frames separately.
- Check `success`, the number of frames and the exposure and gain readbacks in `session.json` and the frame metadata. Enter the new RAW session folder below. Inspect zero counts, saturation, brightness changes and abnormal rows before selecting frames. New captures leave the 94-frame archive unchanged.

```powershell
$batch = Read-Host 'RAW session folder under data/inbox, including path'
python -B tools/check_data.py --folder "$batch"
python -B tools/analyze_raw8.py "$batch" --out runs/quality.json
```

## Build the firmware and compare the driver

The reference build used Arduino ESP32 core 3.3.12. The [build script](build_firmware.ps1) looks for Arduino CLI in `ARDUINO_CLI`, then `PATH`, then the local Arduino IDE installation. These commands compile both sketches and compare the driver locally. They leave both boards untouched.

```powershell
& .\tools\build_firmware.ps1 -Target all
python -B tools/prepare_driver.py
```

The camera build goes to `build/raw8/` and the bridge build to `build/bridge/`. Keep each image on its intended board. [prepare_driver.py](prepare_driver.py) regenerates the driver under `runs/` and compares individual files against the build sources.

See the [Raw8Probe firmware guide](../docs/firmware.en.md) for partitions, backups and the packet protocol. [program_camera.py](program_camera.py) uses esptool under the local Arduino15 directory by default. Set `ESPTOOL` to override the executable path.

## Verify the Bayer pattern and process PSFs

The archive uses the [recorded BGGR configuration](../evidence/bggr.json). Before processing a new PSF, use [verify_bayer.py](verify_bayer.py) on the same camera. Keep controls fixed and collect at least two frames each for red, green and blue targets, plus a matching dark set. Replace the sample folder names below with your own.

~~~powershell
python -B tools/verify_bayer.py --red data/inbox/red --green data/inbox/green --blue data/inbox/blue --dark data/inbox/dark --out runs/bggr.local.json
$env:DIFFUSERCAM_BAYER_REPORT = (Resolve-Path -LiteralPath runs/bggr.local.json).Path
~~~

Check that the test reports `"verified": true` and `"candidate": "BGGR"`. Use a fresh point-source frame from this camera for the pilot. [psf_capture_group.py](psf_capture_group.py) captures groups of frames. [process_psf_batch.py](process_psf_batch.py) processes a complete, documented batch. For tools with `--bayer-report` or `--bayer-proof`, pass your local report explicitly. Consult each tool’s `--help` for arguments.

### Additional experiments

Response analysis, photon transfer curve (PTC) estimation and dark subtraction need their own complete datasets. [analyze_stability_response.py](analyze_stability_response.py) and [preprocess_raw8.py](preprocess_raw8.py) require three dark directories via `--dark40`, `--dark20` and `--dark10`. Preprocessing also requires the matching analysis and segmentation records. For [ptc_analysis.py](ptc_analysis.py), pass a batch containing both `dark` and `flat` via `--data`. The archive includes only calibrations associated with the 94 selected frames. Separate PTC, flat-field and general dark-subtraction inputs are outside this release.

## Keep local records private

[Preparing a MATLAB bundle](../matlab/README.en.md#online) is optional. The `--psf` option embeds the external calibration image in the full ZIP. Keep run archives, calibration files and exported logs in your private workspace.

Acquisition and programming logs can include device identifiers, ports, paths and timestamps. New captures go to `data/inbox/` and reports usually go to `runs/`. The [.gitignore](../.gitignore) also excludes local programming records, `backup/`, `build/`, virtual environments and serial logs. Use these directories for custom outputs, review the Git file list before committing and close the PowerShell session to clear its temporary environment variables.

[Hardware guide](../docs/hardware.en.md) · [Reconstruct new captures in MATLAB](../docs/hardware.en.md#new-captures) · [Reproduce the archive](../matlab/README.en.md#measured)
