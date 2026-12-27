**English** · [简体中文](README.md)

# 12_V3d_shift · v3d after repositioning

[Home](../../README.md) · [Data index](../../docs/data.en.md) · [Frame pairings (CSV)](../../index/pairings.en.csv)

The setup was repositioned before capture. Two pattern frames and two backgrounds were recorded at exposure code 80. The original calculation reused the code-20 PSF from 11_V3. Its validity after repositioning remains unverified.

This folder contains 1 selected frame, 0 G1 kernels, 2 background frames and 1 additional input frame. Links to other sets point to the original files.

| ID | Selected RAW | Exposure code | PSF | Background | Status |
|---|---|---:|---|---|---|
| 094 | [Test pattern v3d](shape/094_pattern_v3d_e080.raw) | 80 | [V3](../11_V3/psf/V3_G1_sum1.npy) | V3d_scene | Recheck after repositioning |

## Pairing notes

- **094** · Subtract the mean of both matching backgrounds from the mean of the two pattern frames. Sensor readback gives code 80, correcting the earlier report of 10. The original calculation reused the v3 PSF after the position change. Check the alignment before relying on it.

## PSF inputs

The table lists camera frame numbers in calculation order. `signed` retains signed digital numbers (DN). `sum1` divides each value by the sum of all signed values. `uncorrected_sum1` applies the same normalization without subtracting a background.

| PSF | Point-source frame numbers | Calibration background | Storage |
|---|---|---|---|
| [V3](../11_V3/psf/V3_G1_sum1.npy) | [#655](../11_V3/calibration/V3_e020_f655.raw), [#656](../11_V3/point/035_PSF_v3_e020.raw), [#657](../11_V3/calibration/V3_e020_f657.raw) | V3cal | sum1 |

## Background frames

Camera frame numbers are local to each capture batch. The RAW8 files below retain the original pixel values.

| Group | Description | Exposure code | Camera frame numbers |
|---|---|---:|---|
| V3cal | v3 calibration with light blocked | 20 | [#658](../11_V3/background/psf/V3cal_e020_f658.raw), [#659](../11_V3/background/psf/V3cal_e020_f659.raw), [#660](../11_V3/background/psf/V3cal_e020_f660.raw) |
| V3d_scene | Background for the V3d pattern | 80 | [#274](background/scene/V3d_scene_e080_f274.raw), [#275](background/scene/V3d_scene_e080_f275.raw) |

For 094, the second frame [#273](companion/pair_094_e080_f273.raw) contributes only to the original two-frame average.
