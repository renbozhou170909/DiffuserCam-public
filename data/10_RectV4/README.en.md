**English** · [简体中文](README.md)

# 10_RectV4 · Rectangular aperture v4

[Home](../../README.md) · [Data index](../../docs/data.en.md) · [Frame pairings (CSV)](../../index/pairings.en.csv)

This set uses the fourth aperture size revision and exposure code 60. The tablet displayed an E about 160 mm from the camera, followed by a black screen for the scene background. Three additional frames taken with the light blocked serve only for PSF calibration.

This folder contains 2 selected frames, 1 G1 kernel, 4 background frames and 2 additional input frames. Links to other sets point to the original files.

| ID | Selected RAW | Exposure code | PSF | Background | Status |
|---|---|---:|---|---|---|
| 034 | [Point source with rectangular aperture v4](point/034_rect_v4_e060.raw) | 60 | [RectV4](psf/RectV4_G1_sum1.npy) | V4cal | Calibration |
| 074 | [Tablet E at about 160 mm](letter/074_E_tablet_160mm_e060.raw) | 60 | [RectV4](psf/RectV4_G1_sum1.npy) | V4E | Same-batch PSF and exposure-matched background |

## Pairing notes

- **034** · Calibration uses point frames 7–9 and light-blocked backgrounds 10–12.
- **074** · Subtract black-screen frame 14 from tablet E frame 13. The tablet was about 160 mm from the camera.

## PSF inputs

The table lists camera frame numbers in calculation order. `signed` retains signed digital numbers (DN). `sum1` divides each value by the sum of all signed values. `uncorrected_sum1` applies the same normalization without subtracting a background.

| PSF | Point-source frame numbers | Calibration background | Storage |
|---|---|---|---|
| [RectV4](psf/RectV4_G1_sum1.npy) | [#7](calibration/RectV4_e060_f007.raw), [#8](point/034_rect_v4_e060.raw), [#9](calibration/RectV4_e060_f009.raw) | V4cal | sum1 |

## Background frames

Camera frame numbers are local to each capture batch. The RAW8 files below retain the original pixel values.

| Group | Description | Exposure code | Camera frame numbers |
|---|---|---:|---|
| V4E | Tablet black screen for the E at ~160 mm | 60 | [#14](background/scene/V4E_e060_f014.raw) |
| V4cal | v4 calibration with light blocked | 60 | [#10](background/psf/V4cal_e060_f010.raw), [#11](background/psf/V4cal_e060_f011.raw), [#12](background/psf/V4cal_e060_f012.raw) |
