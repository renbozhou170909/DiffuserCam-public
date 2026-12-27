**English** · [简体中文](README.md)

# 03_Tablet · Tablet L and test targets

[Home](../../README.md) · [Data index](../../docs/data.en.md) · [Frame pairings (CSV)](../../index/pairings.en.csv)

This set covers the L captured after a power cycle and subsequent tablet tests. The original reconstructions reused h1 and h0 from 02_Cross60. The tablet displayed a black image with the screen on for B1–B5. These frames include light from the screen. The earlier PSF calibration distance does not establish the distance to the tablet.

This folder contains 17 selected frames, 0 G1 kernels, 5 background frames and 0 additional input frames. Links to other sets point to the original files.

| ID | Selected RAW | Exposure code | PSF | Background | Status |
|---|---|---:|---|---|---|
| 036 | [Tablet L](letter/036_L_tablet_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | Cross6 | Earlier calibration reused |
| 037 | [Controlled L](letter/037_L_controlled_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | TabletB3 | Earlier PSF with same-session background |
| 038 | [Natural white L](letter/038_L_natural_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | Earlier calibration reused |
| 039 | [Mirrored L](letter/039_L_mirrored_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | Earlier calibration reused |
| 075 | [Test chart A](shape/075_shape_A_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | Earlier calibration reused |
| 076 | [Test chart B](shape/076_shape_B_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | Earlier calibration reused |
| 077 | [Test chart C](shape/077_shape_C_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | Earlier calibration reused |
| 078 | [Test chart A1](shape/078_shape_A1_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | Earlier calibration reused |
| 079 | [Test chart A2](shape/079_shape_A2_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | Earlier calibration reused |
| 080 | [Test chart B1](shape/080_shape_B1_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | Earlier calibration reused |
| 081 | [Test chart B2](shape/081_shape_B2_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | Earlier calibration reused |
| 082 | [Test chart B3](shape/082_shape_B3_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | Earlier calibration reused |
| 083 | [Test chart C1](shape/083_shape_C1_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | Earlier calibration reused |
| 084 | [Test chart C2](shape/084_shape_C2_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | Earlier calibration reused |
| 085 | [Test chart A1](shape/085_shape_A1_e120.raw) | 120 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | Exposure mismatch |
| 086 | [Test chart A2](shape/086_shape_A2_e240.raw) | 240 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | Exposure mismatch |
| 087 | [Test chart A2](shape/087_shape_A2_e320.raw) | 320 | [h1](../02_Cross60/psf/h1_G1_signed.npy), [h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | Exposure mismatch |

## Pairing notes

- **036** · This L was captured after the power cycle. Both kernels and the background came from an earlier session.
- **037** · Pair L3 with B3, camera frame 7. Cross6 serves only as a historical comparison. Later captures use the five-frame black-screen mean.
- **038–039, 075–084** · The original calculation reused h1 and h0 along with the mean of the five earlier tablet backgrounds B1–B5.
- **085** · The sensor reported exposure code 120. The original calculation used code-60 PSFs and black-screen frames without rescaling.
- **086** · The sensor reported exposure code 240. The original calculation used code-60 PSFs and black-screen frames without rescaling.
- **087** · The sensor reported exposure code 320. The original calculation used code-60 PSFs and black-screen frames without rescaling.

## PSF inputs

The table lists camera frame numbers in calculation order. `signed` retains signed digital numbers (DN). `sum1` divides each value by the sum of all signed values. `uncorrected_sum1` applies the same normalization without subtracting a background.

| PSF | Point-source frame numbers | Calibration background | Storage |
|---|---|---|---|
| [h1](../02_Cross60/psf/h1_G1_signed.npy) | [#34](../02_Cross60/calibration/h1_e060_f034.raw), [#35](../02_Cross60/calibration/h1_e060_f035.raw), [#36](../02_Cross60/calibration/h1_e060_f036.raw), [#37](../02_Cross60/point/003_cross_P1_minus20_e060.raw), [#38](../02_Cross60/calibration/h1_e060_f038.raw) | Cross6 | signed |
| [h0](../02_Cross60/psf/h0_G1_signed.npy) | [#13](../02_Cross60/calibration/h0_e060_f013.raw), [#14](../02_Cross60/calibration/h0_e060_f014.raw), [#15](../02_Cross60/point/002_cross_P0_e060.raw), [#16](../02_Cross60/calibration/h0_e060_f016.raw), [#17](../02_Cross60/calibration/h0_e060_f017.raw) | Cross6 | signed |

## Background frames

Camera frame numbers are local to each capture batch. The RAW8 files below retain the original pixel values.

| Group | Description | Exposure code | Camera frame numbers |
|---|---|---:|---|
| Cross6 | Three frames before the lateral scan and three after | 60 | [#10](../02_Cross60/background/psf/Cross_before_e060_f010.raw), [#11](../02_Cross60/background/psf/Cross_before_e060_f011.raw), [#12](../02_Cross60/background/psf/Cross_before_e060_f012.raw), [#47](../02_Cross60/background/psf/Cross_after_e060_f047.raw), [#48](../02_Cross60/background/psf/Cross_after_e060_f048.raw), [#49](../02_Cross60/background/psf/Cross_after_e060_f049.raw) |
| Tablet5 | Black image on a lit tablet, B1–B5 | 60 | [#3](background/scene/Tablet_B1_e060_f003.raw), [#5](background/scene/Tablet_B2_e060_f005.raw), [#7](background/scene/Tablet_B3_e060_f007.raw), [#9](background/scene/Tablet_B4_e060_f009.raw), [#11](background/scene/Tablet_B5_e060_f011.raw) |
| TabletB3 | Black-screen frame B3 immediately after L3 | 60 | [#7](background/scene/Tablet_B3_e060_f007.raw) |
