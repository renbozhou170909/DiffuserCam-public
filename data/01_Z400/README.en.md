**English** · [简体中文](README.md)

# 01_Z400 · Pinhole source at 400 mm

[Home](../../README.md) · [Data index](../../docs/data.en.md) · [Frame pairings (CSV)](../../index/pairings.en.csv)

A phone flashlight illuminated a pinhole about 400 mm from the sensor at exposure code 80. Background subtraction uses five valid frames taken before calibration and five taken afterward. All ten point exposures contribute to the candidate PSF, which has only been evaluated at this distance.

This folder contains 1 selected frame, 1 G1 kernel, 10 background frames and 9 additional input frames. Links to other sets point to the original files.

| ID | Selected RAW | Exposure code | PSF | Background | Status |
|---|---|---:|---|---|---|
| 001 | [Point source at 400 mm](point/001_z400_e080.raw) | 80 | [Z400](psf/Z400_G1_signed.npy) | Z10 | Calibration |

## Pairing notes

- **001** · Subtract the mean of the ten background frames bracketing calibration from the mean of the ten point-source frames. This gives a candidate PSF at 400 mm.

## PSF inputs

The table lists camera frame numbers in calculation order. `signed` retains signed digital numbers (DN). `sum1` divides each value by the sum of all signed values. `uncorrected_sum1` applies the same normalization without subtracting a background.

| PSF | Point-source frame numbers | Calibration background | Storage |
|---|---|---|---|
| [Z400](psf/Z400_G1_signed.npy) | [#24](calibration/Z400_e080_f024.raw), [#25](calibration/Z400_e080_f025.raw), [#26](calibration/Z400_e080_f026.raw), [#27](calibration/Z400_e080_f027.raw), [#28](calibration/Z400_e080_f028.raw), [#29](point/001_z400_e080.raw), [#30](calibration/Z400_e080_f030.raw), [#31](calibration/Z400_e080_f031.raw), [#32](calibration/Z400_e080_f032.raw), [#33](calibration/Z400_e080_f033.raw) | Z10 | signed |

## Background frames

Camera frame numbers are local to each capture batch. The RAW8 files below retain the original pixel values.

| Group | Description | Exposure code | Camera frame numbers |
|---|---|---:|---|
| Z10 | Five frames before calibration and five after, excluding the invalid earlier batch | 80 | [#19](background/psf/Z_before_e080_f019.raw), [#20](background/psf/Z_before_e080_f020.raw), [#21](background/psf/Z_before_e080_f021.raw), [#22](background/psf/Z_before_e080_f022.raw), [#23](background/psf/Z_before_e080_f023.raw), [#34](background/psf/Z_after_e080_f034.raw), [#35](background/psf/Z_after_e080_f035.raw), [#36](background/psf/Z_after_e080_f036.raw), [#37](background/psf/Z_after_e080_f037.raw), [#38](background/psf/Z_after_e080_f038.raw) |
