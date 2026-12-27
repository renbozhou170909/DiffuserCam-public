**English** · [简体中文](README.md)

# 08_House · Single house pattern frame (inferred)

[Home](../../README.md) · [Data index](../../docs/data.en.md) · [Frame pairings (CSV)](../../index/pairings.en.csv)

The original reconstruction at exposure code 45 reused the earlier P14 kernel without checking the optical alignment. Ambient light remained in the measurement and there was no paired background. The earlier E background at the same exposure is unsuitable for this frame.

This folder contains 1 selected frame, 0 G1 kernels, 0 background frames and 0 additional input frames. Links to other sets point to the original files.

| ID | Selected RAW | Exposure code | PSF | Background | Status |
|---|---|---:|---|---|---|
| 090 | [House pattern (inferred)](shape/090_house_like_e045.raw) | 45 | [Flash14](../07_P14/psf/Flash14_G1_sum1.npy) | None | Earlier PSF without background |

## Pairing notes

- **090** · The original reconstruction reused the P14 PSF from set 07 without checking alignment. It retained ambient light. Do not subtract the E background.

## PSF inputs

The table lists camera frame numbers in calculation order. `signed` retains signed digital numbers (DN). `sum1` divides each value by the sum of all signed values. `uncorrected_sum1` applies the same normalization without subtracting a background.

| PSF | Point-source frame numbers | Calibration background | Storage |
|---|---|---|---|
| [Flash14](../07_P14/psf/Flash14_G1_sum1.npy) | [#11](../07_P14/calibration/Flash14_e060_f011.raw), [#12](../07_P14/point/032_P14_flash_e060.raw), [#13](../07_P14/calibration/Flash14_e060_f013.raw) | Flash3 | sum1 |

## Background frames

Camera frame numbers are local to each capture batch. The RAW8 files below retain the original pixel values.

| Group | Description | Exposure code | Camera frame numbers |
|---|---|---:|---|
| Flash3 | P14 calibration backgrounds B01–B03 | 60 | [#14](../07_P14/background/psf/Flash3_e060_f014.raw), [#15](../07_P14/background/psf/Flash3_e060_f015.raw), [#16](../07_P14/background/psf/Flash3_e060_f016.raw) |
