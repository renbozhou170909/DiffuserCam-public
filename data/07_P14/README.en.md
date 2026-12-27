**English** · [简体中文](README.md)

# 07_P14 · Phone flash at P14

[Home](../../README.md) · [Data index](../../docs/data.en.md) · [Frame pairings (CSV)](../../index/pairings.en.csv)

Calibration at P14 used the phone flash at exposure code 60. The calculation averages the three point-source frames and the three background frames separately in float32, then subtracts the means. Each E exposure has a matching black-screen capture from the tablet. The background for code 60 was captured last.

This folder contains 7 selected frames, 1 G1 kernel, 9 background frames and 2 additional input frames. Links to other sets point to the original files.

| ID | Selected RAW | Exposure code | PSF | Background | Status |
|---|---|---:|---|---|---|
| 032 | [Flash point source at P14](point/032_P14_flash_e060.raw) | 60 | [Flash14](psf/Flash14_G1_sum1.npy) | Flash3 | Calibration |
| 067 | [Letter E at P14](letter/067_E_P14_e030.raw) | 30 | [Flash14](psf/Flash14_G1_sum1.npy) | E030 | Same-batch PSF and exposure-matched background |
| 068 | [Letter E at P14](letter/068_E_P14_e040.raw) | 40 | [Flash14](psf/Flash14_G1_sum1.npy) | E040 | Same-batch PSF and exposure-matched background |
| 069 | [Letter E at P14](letter/069_E_P14_e045.raw) | 45 | [Flash14](psf/Flash14_G1_sum1.npy) | E045 | Same-batch PSF and exposure-matched background |
| 070 | [Letter E at P14](letter/070_E_P14_e060.raw) | 60 | [Flash14](psf/Flash14_G1_sum1.npy) | E060 | Same-batch PSF and exposure-matched background |
| 071 | [Letter E at P14](letter/071_E_P14_e090.raw) | 90 | [Flash14](psf/Flash14_G1_sum1.npy) | E090 | Same-batch PSF and exposure-matched background |
| 072 | [Letter E at P14](letter/072_E_P14_e120.raw) | 120 | [Flash14](psf/Flash14_G1_sum1.npy) | E120 | Same-batch PSF and exposure-matched background |

## Pairing notes

- **032** · Calibration combines three phone-flash point exposures with three calibration backgrounds.
- **067–072** · For exposure codes 30, 40, 45, 60, 90 and 120, the corresponding black-screen frame numbers are 24, 25, 26, 29, 27 and 28, respectively.

## PSF inputs

The table lists camera frame numbers in calculation order. `signed` retains signed digital numbers (DN). `sum1` divides each value by the sum of all signed values. `uncorrected_sum1` applies the same normalization without subtracting a background.

| PSF | Point-source frame numbers | Calibration background | Storage |
|---|---|---|---|
| [Flash14](psf/Flash14_G1_sum1.npy) | [#11](calibration/Flash14_e060_f011.raw), [#12](point/032_P14_flash_e060.raw), [#13](calibration/Flash14_e060_f013.raw) | Flash3 | sum1 |

## Background frames

Camera frame numbers are local to each capture batch. The RAW8 files below retain the original pixel values.

| Group | Description | Exposure code | Camera frame numbers |
|---|---|---:|---|
| E030 | P14 tablet black screen for E at code 30 | 30 | [#24](background/scene/E030_e030_f024.raw) |
| E040 | P14 tablet black screen for E at code 40 | 40 | [#25](background/scene/E040_e040_f025.raw) |
| E045 | P14 tablet black screen for E at code 45 | 45 | [#26](background/scene/E045_e045_f026.raw) |
| E060 | P14 tablet black screen for E at code 60 | 60 | [#29](background/scene/E060_e060_f029.raw) |
| E090 | P14 tablet black screen for E at code 90 | 90 | [#27](background/scene/E090_e090_f027.raw) |
| E120 | P14 tablet black screen for E at code 120 | 120 | [#28](background/scene/E120_e120_f028.raw) |
| Flash3 | P14 calibration backgrounds B01–B03 | 60 | [#14](background/psf/Flash3_e060_f014.raw), [#15](background/psf/Flash3_e060_f015.raw), [#16](background/psf/Flash3_e060_f016.raw) |
