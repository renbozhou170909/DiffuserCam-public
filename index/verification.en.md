**English** · [简体中文](核验.md)

# Frame selection and verification

[Home](../README.md) · [Data index](../docs/data.en.md) · [Frame pairings](pairings.en.csv) · [Capture tools](../tools/README.en.md)

The [94 selected RAW frames](frames.en.csv) include 35 point sources, 39 letters and 20 test shapes. Each is an original capture. The stored frames have undergone no interpolation, background subtraction or averaging. The English index mirrors the settings and checksums in `frames.csv`, which the scripts use as their input.

## Frame selection

For bursts with the same optics, target, position and exposure, the archive retains one representative frame. Selection favors formal runs and captures with recorded pairings. Among equivalent candidates, compare the number of saturated pixels first, then choose the frame with the smallest mean absolute deviation from the pixelwise median of its group. If the original experiment specified a particular point source frame, that frame takes priority.

Changes in position, optics, exposure or target version count as distinct conditions. Each of the 27 positions has a point source capture and an E capture. Check the batch before pairing them.

The archive includes only the additional inputs required to reproduce calibration and measurement calculations. Backgrounds are grouped by calibration or scene use. Some earlier measurements also used calibration backgrounds for the scene. The archive excludes JPEG captures, general scenes, generic dark and flat fields and unrelated test shots.

## Labels and anonymization

- A, B, C and A1 are examples of test chart labels. The original capture list identifies both frames at exposure codes 240 and 320 as A2, correcting the labels. The digit 8 in frames 088 and 089 comes from separate batches. The house in 090 and the E in 073 were inferred from recognizable reconstructions.
- Frame names encode the ID, target or purpose, exposure code and frame number as applicable. The alias `camera-01` replaces device identifiers. The host field `host_received_at` is `null`, the index field `time` is blank and host serial port names have been removed. The device counters `sensor_frame_timestamp_us` and `uptime_us` preserve relative timing for comparisons within a run.
- The `session` field identifies the batch and capture type. The `source` field holds a stable anonymous reference that resolves within this repository through `index/path_map.json`. The **Verification basis** column identifies the original calculation method. Historical reports and private directories are excluded. The anonymous references do not reveal local file paths.
- Every frame retains its byte count, sender and receiver CRC32 values, register readbacks and the SHA-256 digest of the RAW data. The `metadata_sha256` fields in the [selected frame index](frames.en.csv) and the [auxiliary frame index](references.csv) correspond to the exact bytes of the public JSON files. The receiver status describes the original transfer. The [serial replay test](../tests/replay_wire.py) builds test packets from the public metadata.
- The repository retains the RAW8 driver, camera program and partition table. The file `evidence/compiled-source-manifest.json` lists the SHA-256 digests of files in the published firmware directory, including the release README. The third-party sources retain their upstream credits and licenses.

## Numerical verification

Recompute the 34 G1 kernels from the measured point sources and backgrounds, then compare them pixel by pixel with the original arrays. For 59 G1 measurements, serialize the arrays in row-major order as little-endian `float64` values and compare their SHA-256 digests with the archived digests. These measurements include Q, the two scenes without background subtraction and four patterns averaged within their groups. Frame 088 has no archived array for comparison. The original RAW and NPY files remain byte-for-byte unchanged.

## Pairing limitations

- **001–035** are point sources. Frame 004 is a held-out test of a lateral shift using h0 and h1. Each of the other 34 points corresponds to one PSF. Frames 001, 002, 003, 032, 034 and 035 each represent only one frame in a calibration series. To reproduce those PSFs, use all the specified frames.
- **036–039 and 075–087** use the two PSFs from batch 02. Frame 037 uses B3 from the same session. Frames 038, 039 and 075–087 use the earlier mean of black-screen frames B1–B5. Exposure codes for 085–087 were 120, 240 and 320. The reference data used code 60 throughout, with no rescaling.
- **040–066** show the letter E. The replay records specify earlier PSFs and backgrounds. The screen may have turned off at P20–P27 (059–066). Treat these as low-signal controls only. The point calibrations in 005–031 come from a different batch. The three-plane reconstruction for 089 uses P09, P10 and P27, with black-screen frame 83 from P27 as the scene background.
- **033, 073, 088 and 090 have no paired background.** The original Rect45 calculation used 033 and 073 without background subtraction. Frame 088 has no confirmed PSF, so only the raw measurement is available. Frame 090 reuses the P14 PSF and includes ambient light.
- **091–094** each use the mean of two pattern frames minus the mean of two background frames at the same exposure. The sensor readbacks for 093 and 094 are 60 and 80, respectively. An earlier report incorrectly listed both as 10. The setup moved before 094, so the validity of the earlier v3 PSF remains unconfirmed.

## Data conventions and offline checks

G1 is the first green plane of the BGGR mosaic. With zero-based indexing, select even rows and odd columns. In MATLAB, select `raw(1:2:end,2:2:end)`. The original Bayer frames also retain the other channels.

Of the 34 kernels, 30 retain signed values in digital numbers (DN). The remaining 4 are normalized by dividing each kernel by its signed sum. Rect45 uses no background subtraction. The three-frame calibrations Flash14 and RectV4 compute means and differences in `float32`, then convert to `float64` before normalization. All other calculations use `float64`.

The pairings document how the original data were processed. A numerical match confirms that the calculation is reproducible. It cannot establish whether an earlier PSF still represents a changed optical setup.

Run these commands from the repository root in the [Python 3.11 environment](../tools/README.en.md#environment). They query a frame by ID, recompute the data and check digests, then test the serial receiver. See the [capture tools guide](../tools/README.en.md) for installation, new captures and calculation examples.

~~~powershell
python -B tools/optics.py 074
python -B tools/check_data.py
python -B tests/replay_wire.py
~~~
