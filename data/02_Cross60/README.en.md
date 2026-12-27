**English** · [简体中文](README.md)

# 02_Cross60 · Laterally shifted point source at 400 mm

[Home](../../README.md) · [Data index](../../docs/data.en.md) · [Frame pairings (CSV)](../../index/pairings.en.csv)

A circular mount held the double-sided tape diffuser fixed while the flashlight and pinhole moved together laterally. At exposure code 60, calibration used the first five frames at each of P0 and P1. Both positions share the mean of three background frames before the scan and three after. Q was held out for testing. Returning to the original position did not reproduce the earlier response, so the calibration may only hold locally.

This folder contains 3 selected frames, 2 G1 kernels, 6 background frames and 8 additional input frames. Links to other sets point to the original files.

| ID | Selected RAW | Exposure code | PSF | Background | Status |
|---|---|---:|---|---|---|
| 002 | [Laterally shifted point source P0](point/002_cross_P0_e060.raw) | 60 | [h0](psf/h0_G1_signed.npy) | Cross6 | Calibration |
| 003 | [Laterally shifted point source P1_minus20](point/003_cross_P1_minus20_e060.raw) | 60 | [h1](psf/h1_G1_signed.npy) | Cross6 | Calibration |
| 004 | [Laterally shifted point source Q](point/004_cross_Q_e060.raw) | 60 | [h0](psf/h0_G1_signed.npy), [h1](psf/h1_G1_signed.npy) | Cross6 | Same-batch comparison |

## Pairing notes

- **002** · At X = 0 mm, average the first five point exposures and subtract the mean of all six backgrounds.
- **003** · At X = −20 mm, average the first five point exposures and subtract the mean of all six backgrounds.
- **004** · Q at X = −10 mm is a single held-out test frame. Compare the two PSFs separately. Q did not contribute to either calibration.

## PSF inputs

The table lists camera frame numbers in calculation order. `signed` retains signed digital numbers (DN). `sum1` divides each value by the sum of all signed values. `uncorrected_sum1` applies the same normalization without subtracting a background.

| PSF | Point-source frame numbers | Calibration background | Storage |
|---|---|---|---|
| [h0](psf/h0_G1_signed.npy) | [#13](calibration/h0_e060_f013.raw), [#14](calibration/h0_e060_f014.raw), [#15](point/002_cross_P0_e060.raw), [#16](calibration/h0_e060_f016.raw), [#17](calibration/h0_e060_f017.raw) | Cross6 | signed |
| [h1](psf/h1_G1_signed.npy) | [#34](calibration/h1_e060_f034.raw), [#35](calibration/h1_e060_f035.raw), [#36](calibration/h1_e060_f036.raw), [#37](point/003_cross_P1_minus20_e060.raw), [#38](calibration/h1_e060_f038.raw) | Cross6 | signed |

## Background frames

Camera frame numbers are local to each capture batch. The RAW8 files below retain the original pixel values.

| Group | Description | Exposure code | Camera frame numbers |
|---|---|---:|---|
| Cross6 | Three frames before the lateral scan and three after | 60 | [#10](background/psf/Cross_before_e060_f010.raw), [#11](background/psf/Cross_before_e060_f011.raw), [#12](background/psf/Cross_before_e060_f012.raw), [#47](background/psf/Cross_after_e060_f047.raw), [#48](background/psf/Cross_after_e060_f048.raw), [#49](background/psf/Cross_after_e060_f049.raw) |
