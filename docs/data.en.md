**English** · [简体中文](data.md)

# Measured data and calibration index

[Home](../README.md) · [Measured E](../examples/rect45/README.en.md) · [MATLAB](../matlab/README.en.md) · [Hardware](hardware.en.md)

To reproduce the measured E, start with [Rect45](../data/09_Rect45/README.en.md). Its calibration is frame **033** and its scene is frame **073**. For another target, look up its ID in the [frame pairing table](../index/pairings.en.csv) to find the scene background, point spread function (PSF), calibration background and original point source frames. Paths in the table start at the repository root. Each batch page links directly to the relevant files.

The [94 selected frames](../index/frames.en.csv) have fixed IDs 001–094. They comprise 35 point sources, 39 letters and 20 test shapes. The [99 auxiliary frames](../index/references.csv) include 72 backgrounds, 23 additional calibration point frames and 4 companion frames used to compute the original scene averages. All 193 RAW8 frames have distinct pixel data and matching JSON files. Each frame contains an 800 × 640 BGGR mosaic (512,000 bytes). Exposure codes are register readbacks. They have not been converted to seconds.

The [selection and verification notes](../index/verification.en.md) cover anonymization and pairing limits. The [capture tools guide](../tools/README.en.md) covers device configuration and compilation. Records use the alias `camera-01` and omit host timestamps, serial port names and local paths. They retain exposure, gain, relative device timing and the original pixels. Shared calibration files are stored once. **Frame 088 has no confirmed PSF.**

## Optical setups and capture batches

| Folder | Setup or batch | Selected IDs | Selected frames | G1 kernels | Backgrounds | Other inputs |
|---|---|---|---:|---:|---:|---:|
| [01_Z400](../data/01_Z400/README.en.md) | Pinhole source at 400 mm | 001 | 1 | 1 | 10 | 9 |
| [02_Cross60](../data/02_Cross60/README.en.md) | Laterally shifted point source at 400 mm | 002–004 | 3 | 2 | 6 | 8 |
| [03_Tablet](../data/03_Tablet/README.en.md) | Tablet L and test targets | 036–039, 075–087 | 17 | 0 | 5 | 0 |
| [04_A2_unmatched](../data/04_A2_unmatched/README.en.md) | Single frame of the revised digit 8 | 088 | 1 | 0 | 0 | 0 |
| [05_E27](../data/05_E27/README.en.md) | E replay at 27 positions | 040–066 | 27 | 0 | 0 | 0 |
| [06_PSF27](../data/06_PSF27/README.en.md) | New point source at 27 positions and digit 8 | 005–031, 089 | 28 | 27 | 27 | 0 |
| [07_P14](../data/07_P14/README.en.md) | Phone flash at P14 | 032, 067–072 | 7 | 1 | 9 | 2 |
| [08_House](../data/08_House/README.en.md) | Single house pattern frame (inferred) | 090 | 1 | 0 | 0 | 0 |
| [09_Rect45](../data/09_Rect45/README.en.md) | Rectangular aperture in front of the diffuser | 033, 073 | 2 | 1 | 0 | 0 |
| [10_RectV4](../data/10_RectV4/README.en.md) | Rectangular aperture v4 | 034, 074 | 2 | 1 | 4 | 2 |
| [11_V3](../data/11_V3/README.en.md) | Third-generation coding element | 035, 091–093 | 4 | 1 | 9 | 5 |
| [12_V3d_shift](../data/12_V3d_shift/README.en.md) | v3d after repositioning | 094 | 1 | 0 | 2 | 1 |
| Total | | | 94 | 34 | 72 | 27 |

Counts refer to files stored in each folder. A zero may mean the batch uses a kernel or background stored elsewhere, or that no such input was captured. Check the individual frame records. The 12 groups distinguish setups and batches that require separate processing. Multiple batches can share an optical system.

## Verify the data offline

Use a Python 3.11 environment and run these commands from the repository root. The [capture tools guide](../tools/README.en.md#environment) covers installation on Windows. After dependency installation, the checks run offline.

```sh
python -m pip install -r tools/requirements.txt
python -B tools/check_data.py
python -B tools/optics.py 073
python -B tests/check_matlab_bundle.py
python -B tests/replay_wire.py
```

The query for `073` selects the Rect45 example. Frame `074` belongs to the separate RectV4 setup, which has its own background measurements. Keep the two pairs separate.

## Repository layout

See the [license scope](../LICENSE-SCOPE.md) for attribution, [CC BY 4.0](../licenses/CC-BY-4.0.txt) for the measured data and [Apache-2.0](../LICENSE) for original code.

~~~text
DiffuserCam-public/
├─ README.md                    Project overview and reconstruction examples
├─ LICENSE                      Apache-2.0 for original code
├─ LICENSE-SCOPE.md             Materials covered, exclusions and credits
├─ LICENSE-SCOPE.zh-CN.md       Chinese license scope
├─ matlab/                      Imaging model, FFT solver, experiments, manifests and E target
├─ docs/                        Hardware guide, data index and project figures
├─ examples/                    Simulated and measured results, metrics and verification records
├─ data/                        12 capture batches. The first capture creates inbox/
│  └─ Each batch may contain
│     ├─ README.en.md           Frame notes and cross-batch references
│     ├─ point/ letter/ shape/  Selected point sources, letters and shapes
│     ├─ psf/                   G1 kernels as 320 × 400 float64 NPY arrays
│     ├─ background/psf/        52 calibration background frames
│     ├─ background/scene/      20 scene-specific background frames
│     ├─ calibration/           23 extra point frames for calibration averages
│     └─ companion/             4 extra pattern frames for v3 series averages
├─ index/
│  ├─ pairings.en.csv           Pairings for IDs 001–094
│  ├─ frames.en.csv             Selected frame settings, sources and checksums in English
│  ├─ frames.csv                Original selected frame index used by the scripts
│  ├─ references.csv            Settings, sources and checksums for 99 auxiliary frames
│  ├─ optics.json               PSFs, backgrounds, measurements and calculation details
│  ├─ path_map.json             Anonymous source IDs mapped to capture files
│  ├─ verification.json         Offline check results
│  └─ verification.en.md        Selection and verification methods
├─ firmware/
│  ├─ Raw8Probe/src/rawcam/     Local ESP32 RAW8 driver. The main sketch is in Raw8Probe/
│  ├─ XIAO_UART_Bridge/         USB-to-UART bridge firmware
│  └─ legacy/nano_led/          Early light source controller
├─ tools/                       Capture, build, driver checks, quality analysis, PSFs and pairings
├─ licenses/                    CC-BY-4.0.txt and OpenMV-MIT.txt
├─ reference/                   Reference code for esp32-camera and esp-video-components
├─ evidence/                    BGGR test settings, RAW8 patch, driver and build manifests
├─ tests/                       Frame pairing, MATLAB bundle, camera identity and serial replay tests
├─ runs/                        Local output, created when needed
└─ backup/                      Device backups, created when needed
~~~

Git ignores locally built firmware, serial logs, new captures and device backups by default. For distribution, use the reviewed Git file list to keep local files out of the archive.

## Pairing limitations

- **001–035** are point sources. Frame 004 is a held-out test of a lateral shift using h0 and h1. Each of the other 34 points corresponds to one PSF. Frames 001, 002, 003, 032, 034 and 035 each represent only one frame in a calibration series. To reproduce those PSFs, use all the specified frames.
- **036–039 and 075–087** use the two PSFs from batch 02. Frame 037 uses B3 from the same session. Frames 038, 039 and 075–087 use the earlier mean of black-screen frames B1–B5. Exposure codes for 085–087 were 120, 240 and 320. The reference data used code 60 throughout, with no rescaling.
- **040–066** show the letter E. The replay records specify earlier PSFs and backgrounds. The screen may have turned off at P20–P27 (059–066). Treat these as low-signal controls only. The point calibrations in 005–031 come from a different batch. The three-plane reconstruction for 089 uses P09, P10 and P27, with black-screen frame 83 from P27 as the scene background.
- **033, 073, 088 and 090 have no paired background.** The original Rect45 calculation used 033 and 073 without background subtraction. Frame 088 has no confirmed PSF, so only the raw measurement is available. Frame 090 reuses the P14 PSF and includes ambient light.
- **091–094** each use the mean of two pattern frames minus the mean of two background frames at the same exposure. The sensor readbacks for 093 and 094 are 60 and 80, respectively. An earlier report incorrectly listed both as 10. The setup moved before 094, so the validity of the earlier v3 PSF remains unconfirmed.

## G1 extraction and PSF normalization

G1 is the first green plane of the BGGR mosaic. With zero-based indexing, select even rows and odd columns. In MATLAB, select `raw(1:2:end,2:2:end)`. The original Bayer frames also retain the other channels.

Of the 34 kernels, 30 retain signed values in digital numbers (DN). The remaining 4 are normalized by dividing each kernel by its signed sum. Rect45 uses no background subtraction. The three-frame calibrations Flash14 and RectV4 compute means and differences in `float32`, then convert to `float64` before normalization. All other calculations use `float64`.

The pairings document how the original data were processed. A numerical match confirms that the calculation is reproducible. It cannot establish whether an earlier PSF still represents a changed optical setup.
