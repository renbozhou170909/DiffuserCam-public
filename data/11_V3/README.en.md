**English** · [简体中文](README.md)

# 11_V3 · Third-generation coding element

[Home](../../README.md) · [Data index](../../docs/data.en.md) · [Frame pairings (CSV)](../../index/pairings.en.csv)

Calibration used three point-source frames and three light-blocked backgrounds at exposure code 20. All calculations used float64. For each of v3, v3b and v3c, the measurement is the mean of two pattern frames minus the mean of two matching backgrounds. The v3b and v3c exposures differ from the PSF calibration exposure.

This folder contains 4 selected frames, 1 G1 kernel, 9 background frames and 5 additional input frames. Links to other sets point to the original files.

| ID | Selected RAW | Exposure code | PSF | Background | Status |
|---|---|---:|---|---|---|
| 035 | [v3 point source](point/035_PSF_v3_e020.raw) | 20 | [V3](psf/V3_G1_sum1.npy) | V3cal | Calibration |
| 091 | [Test pattern v3](shape/091_pattern_v3_e020.raw) | 20 | [V3](psf/V3_G1_sum1.npy) | V3_scene | Same-batch PSF and exposure-matched background |
| 092 | [Test pattern v3b](shape/092_pattern_v3b_e010.raw) | 10 | [V3](psf/V3_G1_sum1.npy) | V3b_scene | PSF reused across exposures |
| 093 | [Test pattern v3c](shape/093_pattern_v3c_e060.raw) | 60 | [V3](psf/V3_G1_sum1.npy) | V3c_scene | PSF reused across exposures |

## Pairing notes

- **035** · Calibration uses point frames 655–657 and light-blocked backgrounds 658–660.
- **091** · Subtract the mean of both matching backgrounds from the mean of the two pattern frames. The PSF has the same exposure code.
- **092** · Subtract the mean of both matching backgrounds from the mean of the two pattern frames. The reconstruction reused the code-20 PSF. The selected frame has two saturated pixels.
- **093** · Subtract the mean of both matching backgrounds from the mean of the two pattern frames. The reconstruction reused the code-20 PSF. Sensor readback gives code 60, correcting the earlier report of 10.

## PSF inputs

The table lists camera frame numbers in calculation order. `signed` retains signed digital numbers (DN). `sum1` divides each value by the sum of all signed values. `uncorrected_sum1` applies the same normalization without subtracting a background.

| PSF | Point-source frame numbers | Calibration background | Storage |
|---|---|---|---|
| [V3](psf/V3_G1_sum1.npy) | [#655](calibration/V3_e020_f655.raw), [#656](point/035_PSF_v3_e020.raw), [#657](calibration/V3_e020_f657.raw) | V3cal | sum1 |

## Background frames

Camera frame numbers are local to each capture batch. The RAW8 files below retain the original pixel values.

| Group | Description | Exposure code | Camera frame numbers |
|---|---|---:|---|
| V3_scene | Background for the V3 pattern | 20 | [#663](background/scene/V3_scene_e020_f663.raw), [#664](background/scene/V3_scene_e020_f664.raw) |
| V3b_scene | Background for the V3b pattern | 10 | [#5](background/scene/V3b_scene_e010_f005.raw), [#6](background/scene/V3b_scene_e010_f006.raw) |
| V3c_scene | Background for the V3c pattern | 60 | [#15](background/scene/V3c_scene_e060_f015.raw), [#16](background/scene/V3c_scene_e060_f016.raw) |
| V3cal | v3 calibration with light blocked | 20 | [#658](background/psf/V3cal_e020_f658.raw), [#659](background/psf/V3cal_e020_f659.raw), [#660](background/psf/V3cal_e020_f660.raw) |

For 091, the second frame [#662](companion/pair_091_e020_f662.raw) contributes only to the original two-frame average.

For 092, the second frame [#4](companion/pair_092_e010_f004.raw) contributes only to the original two-frame average.

For 093, the second frame [#14](companion/pair_093_e060_f014.raw) contributes only to the original two-frame average.
