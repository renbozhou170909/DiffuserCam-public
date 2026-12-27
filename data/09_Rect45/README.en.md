**English** · [简体中文](README.md)

# 09_Rect45 · Rectangular aperture in front of the diffuser

[Home](../../README.md) · [Data index](../../docs/data.en.md) · [Frame pairings (CSV)](../../index/pairings.en.csv)

At exposure code 45, the original experiment retained the sensor offset in both frames. Dividing the G1 point-source image by its sum gave a provisional PSF. The later v4 aperture has a separate calibration.

This folder contains 2 selected frames, 1 G1 kernel, 0 background frames and 0 additional input frames. Links to other sets point to the original files.

| ID | Selected RAW | Exposure code | PSF | Background | Status |
|---|---|---:|---|---|---|
| 033 | [Point source with rectangular aperture](point/033_rect_e045.raw) | 45 | [Rect45](psf/Rect45_G1_uncorrected_sum1.npy) | None | No background subtraction |
| 073 | [E with rectangular aperture](letter/073_E_rect_e045.raw) | 45 | [Rect45](psf/Rect45_G1_uncorrected_sum1.npy) | None | No background subtraction |

## Pairing notes

- **033, 073** · Normalize the point image directly and use the scene G1 values as recorded. Both frames retain the background. The PSF is provisional.

## PSF inputs

The table lists camera frame numbers in calculation order. `signed` retains signed digital numbers (DN). `sum1` divides each value by the sum of all signed values. `uncorrected_sum1` applies the same normalization without subtracting a background.

| PSF | Point-source frame numbers | Calibration background | Storage |
|---|---|---|---|
| [Rect45](psf/Rect45_G1_uncorrected_sum1.npy) | [#2](point/033_rect_e045.raw) | None | uncorrected_sum1 |

[Measured E and residual](../../examples/rect45/README.en.md) · [Reproduce in MATLAB](../../matlab/README.en.md#measured)
