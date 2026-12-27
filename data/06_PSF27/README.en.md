**English** · [简体中文](README.md)

# 06_PSF27 · New point source at 27 positions and digit 8

[Home](../../README.md) · [Data index](../../docs/data.en.md) · [Frame pairings (CSV)](../../index/pairings.en.csv)

At exposure code 60, each point measurement has a black-screen frame from the same position. The digit 8 uses black-screen frame 83. The three-plane method uses P09, P10 and P27. A separate dictionary includes all 27 PSFs. The stored arrays retain signed digital numbers (DN). The three-plane method divides each PSF by the sum of its signed values.

This folder contains 28 selected frames, 27 G1 kernels, 27 background frames and 0 additional input frames. Links to other sets point to the original files.

| ID | Selected RAW | Exposure code | PSF | Background | Status |
|---|---|---:|---|---|---|
| 005 | [Point source at P01](point/005_PSF_P01_e060.raw) | 60 | [P01](psf/P01_G1_signed.npy) | Black_P01 | Calibration |
| 006 | [Point source at P02](point/006_PSF_P02_e060.raw) | 60 | [P02](psf/P02_G1_signed.npy) | Black_P02 | Calibration |
| 007 | [Point source at P03](point/007_PSF_P03_e060.raw) | 60 | [P03](psf/P03_G1_signed.npy) | Black_P03 | Calibration |
| 008 | [Point source at P04](point/008_PSF_P04_e060.raw) | 60 | [P04](psf/P04_G1_signed.npy) | Black_P04 | Calibration |
| 009 | [Point source at P05](point/009_PSF_P05_e060.raw) | 60 | [P05](psf/P05_G1_signed.npy) | Black_P05 | Calibration |
| 010 | [Point source at P06](point/010_PSF_P06_e060.raw) | 60 | [P06](psf/P06_G1_signed.npy) | Black_P06 | Calibration |
| 011 | [Point source at P07](point/011_PSF_P07_e060.raw) | 60 | [P07](psf/P07_G1_signed.npy) | Black_P07 | Calibration |
| 012 | [Point source at P08](point/012_PSF_P08_e060.raw) | 60 | [P08](psf/P08_G1_signed.npy) | Black_P08 | Calibration |
| 013 | [Point source at P09](point/013_PSF_P09_e060.raw) | 60 | [P09](psf/P09_G1_signed.npy) | Black_P09 | Calibration |
| 014 | [Point source at P10](point/014_PSF_P10_e060.raw) | 60 | [P10](psf/P10_G1_signed.npy) | Black_P10 | Calibration |
| 015 | [Point source at P11](point/015_PSF_P11_e060.raw) | 60 | [P11](psf/P11_G1_signed.npy) | Black_P11 | Calibration |
| 016 | [Point source at P12](point/016_PSF_P12_e060.raw) | 60 | [P12](psf/P12_G1_signed.npy) | Black_P12 | Calibration |
| 017 | [Point source at P13](point/017_PSF_P13_e060.raw) | 60 | [P13](psf/P13_G1_signed.npy) | Black_P13 | Calibration |
| 018 | [Point source at P14](point/018_PSF_P14_e060.raw) | 60 | [P14](psf/P14_G1_signed.npy) | Black_P14 | Calibration |
| 019 | [Point source at P15](point/019_PSF_P15_e060.raw) | 60 | [P15](psf/P15_G1_signed.npy) | Black_P15 | Calibration |
| 020 | [Point source at P16](point/020_PSF_P16_e060.raw) | 60 | [P16](psf/P16_G1_signed.npy) | Black_P16 | Calibration |
| 021 | [Point source at P17](point/021_PSF_P17_e060.raw) | 60 | [P17](psf/P17_G1_signed.npy) | Black_P17 | Calibration |
| 022 | [Point source at P18](point/022_PSF_P18_e060.raw) | 60 | [P18](psf/P18_G1_signed.npy) | Black_P18 | Calibration |
| 023 | [Point source at P19](point/023_PSF_P19_e060.raw) | 60 | [P19](psf/P19_G1_signed.npy) | Black_P19 | Calibration |
| 024 | [Point source at P20](point/024_PSF_P20_e060.raw) | 60 | [P20](psf/P20_G1_signed.npy) | Black_P20 | Calibration |
| 025 | [Point source at P21](point/025_PSF_P21_e060.raw) | 60 | [P21](psf/P21_G1_signed.npy) | Black_P21 | Calibration |
| 026 | [Point source at P22](point/026_PSF_P22_e060.raw) | 60 | [P22](psf/P22_G1_signed.npy) | Black_P22 | Calibration |
| 027 | [Point source at P23](point/027_PSF_P23_e060.raw) | 60 | [P23](psf/P23_G1_signed.npy) | Black_P23 | Calibration |
| 028 | [Point source at P24](point/028_PSF_P24_e060.raw) | 60 | [P24](psf/P24_G1_signed.npy) | Black_P24 | Calibration |
| 029 | [Point source at P25](point/029_PSF_P25_e060.raw) | 60 | [P25](psf/P25_G1_signed.npy) | Black_P25 | Calibration |
| 030 | [Point source at P26](point/030_PSF_P26_e060.raw) | 60 | [P26](psf/P26_G1_signed.npy) | Black_P26 | Calibration |
| 031 | [Point source at P27](point/031_PSF_P27_e060.raw) | 60 | [P27](psf/P27_G1_signed.npy) | Black_P27 | Calibration |
| 089 | [Digit 8, depth test](shape/089_digit8_depth_e060.raw) | 60 | [P09](psf/P09_G1_signed.npy), [P10](psf/P10_G1_signed.npy), [P27](psf/P27_G1_signed.npy) | Black_P27 | Borrowed black-screen frame |

## Pairing notes

- **089** · Camera frame 84 uses P27 background frame 83. Normalize each of the three PSFs by its signed sum for the three-plane method. The full dictionary contains 27 PSFs. The P01 storage slot does not identify a matching point position.
- **005–031** · Pair P01–P27 with black-screen frames 57–83 in order. Each PSF is the floating-point difference between the G1 point image and its own background.

## PSF inputs

The table lists camera frame numbers in calculation order. `signed` retains signed digital numbers (DN). `sum1` divides each value by the sum of all signed values. `uncorrected_sum1` applies the same normalization without subtracting a background.

| PSF | Point-source frame numbers | Calibration background | Storage |
|---|---|---|---|
| [P01](psf/P01_G1_signed.npy) | [#30](point/005_PSF_P01_e060.raw) | Black_P01 | signed |
| [P02](psf/P02_G1_signed.npy) | [#31](point/006_PSF_P02_e060.raw) | Black_P02 | signed |
| [P03](psf/P03_G1_signed.npy) | [#32](point/007_PSF_P03_e060.raw) | Black_P03 | signed |
| [P04](psf/P04_G1_signed.npy) | [#33](point/008_PSF_P04_e060.raw) | Black_P04 | signed |
| [P05](psf/P05_G1_signed.npy) | [#34](point/009_PSF_P05_e060.raw) | Black_P05 | signed |
| [P06](psf/P06_G1_signed.npy) | [#35](point/010_PSF_P06_e060.raw) | Black_P06 | signed |
| [P07](psf/P07_G1_signed.npy) | [#36](point/011_PSF_P07_e060.raw) | Black_P07 | signed |
| [P08](psf/P08_G1_signed.npy) | [#37](point/012_PSF_P08_e060.raw) | Black_P08 | signed |
| [P09](psf/P09_G1_signed.npy) | [#38](point/013_PSF_P09_e060.raw) | Black_P09 | signed |
| [P10](psf/P10_G1_signed.npy) | [#39](point/014_PSF_P10_e060.raw) | Black_P10 | signed |
| [P11](psf/P11_G1_signed.npy) | [#40](point/015_PSF_P11_e060.raw) | Black_P11 | signed |
| [P12](psf/P12_G1_signed.npy) | [#41](point/016_PSF_P12_e060.raw) | Black_P12 | signed |
| [P13](psf/P13_G1_signed.npy) | [#42](point/017_PSF_P13_e060.raw) | Black_P13 | signed |
| [P14](psf/P14_G1_signed.npy) | [#43](point/018_PSF_P14_e060.raw) | Black_P14 | signed |
| [P15](psf/P15_G1_signed.npy) | [#44](point/019_PSF_P15_e060.raw) | Black_P15 | signed |
| [P16](psf/P16_G1_signed.npy) | [#45](point/020_PSF_P16_e060.raw) | Black_P16 | signed |
| [P17](psf/P17_G1_signed.npy) | [#46](point/021_PSF_P17_e060.raw) | Black_P17 | signed |
| [P18](psf/P18_G1_signed.npy) | [#47](point/022_PSF_P18_e060.raw) | Black_P18 | signed |
| [P19](psf/P19_G1_signed.npy) | [#48](point/023_PSF_P19_e060.raw) | Black_P19 | signed |
| [P20](psf/P20_G1_signed.npy) | [#49](point/024_PSF_P20_e060.raw) | Black_P20 | signed |
| [P21](psf/P21_G1_signed.npy) | [#50](point/025_PSF_P21_e060.raw) | Black_P21 | signed |
| [P22](psf/P22_G1_signed.npy) | [#51](point/026_PSF_P22_e060.raw) | Black_P22 | signed |
| [P23](psf/P23_G1_signed.npy) | [#52](point/027_PSF_P23_e060.raw) | Black_P23 | signed |
| [P24](psf/P24_G1_signed.npy) | [#53](point/028_PSF_P24_e060.raw) | Black_P24 | signed |
| [P25](psf/P25_G1_signed.npy) | [#54](point/029_PSF_P25_e060.raw) | Black_P25 | signed |
| [P26](psf/P26_G1_signed.npy) | [#55](point/030_PSF_P26_e060.raw) | Black_P26 | signed |
| [P27](psf/P27_G1_signed.npy) | [#56](point/031_PSF_P27_e060.raw) | Black_P27 | signed |

## Background frames

Camera frame numbers are local to each capture batch. The RAW8 files below retain the original pixel values.

| Group | Description | Exposure code | Camera frame numbers |
|---|---|---:|---|
| Black_P01 | Black screen at P01 | 60 | [#57](background/psf/Black_P01_e060_f057.raw) |
| Black_P02 | Black screen at P02 | 60 | [#58](background/psf/Black_P02_e060_f058.raw) |
| Black_P03 | Black screen at P03 | 60 | [#59](background/psf/Black_P03_e060_f059.raw) |
| Black_P04 | Black screen at P04 | 60 | [#60](background/psf/Black_P04_e060_f060.raw) |
| Black_P05 | Black screen at P05 | 60 | [#61](background/psf/Black_P05_e060_f061.raw) |
| Black_P06 | Black screen at P06 | 60 | [#62](background/psf/Black_P06_e060_f062.raw) |
| Black_P07 | Black screen at P07 | 60 | [#63](background/psf/Black_P07_e060_f063.raw) |
| Black_P08 | Black screen at P08 | 60 | [#64](background/psf/Black_P08_e060_f064.raw) |
| Black_P09 | Black screen at P09 | 60 | [#65](background/psf/Black_P09_e060_f065.raw) |
| Black_P10 | Black screen at P10 | 60 | [#66](background/psf/Black_P10_e060_f066.raw) |
| Black_P11 | Black screen at P11 | 60 | [#67](background/psf/Black_P11_e060_f067.raw) |
| Black_P12 | Black screen at P12 | 60 | [#68](background/psf/Black_P12_e060_f068.raw) |
| Black_P13 | Black screen at P13 | 60 | [#69](background/psf/Black_P13_e060_f069.raw) |
| Black_P14 | Black screen at P14 | 60 | [#70](background/psf/Black_P14_e060_f070.raw) |
| Black_P15 | Black screen at P15 | 60 | [#71](background/psf/Black_P15_e060_f071.raw) |
| Black_P16 | Black screen at P16 | 60 | [#72](background/psf/Black_P16_e060_f072.raw) |
| Black_P17 | Black screen at P17 | 60 | [#73](background/psf/Black_P17_e060_f073.raw) |
| Black_P18 | Black screen at P18 | 60 | [#74](background/psf/Black_P18_e060_f074.raw) |
| Black_P19 | Black screen at P19 | 60 | [#75](background/psf/Black_P19_e060_f075.raw) |
| Black_P20 | Black screen at P20 | 60 | [#76](background/psf/Black_P20_e060_f076.raw) |
| Black_P21 | Black screen at P21 | 60 | [#77](background/psf/Black_P21_e060_f077.raw) |
| Black_P22 | Black screen at P22 | 60 | [#78](background/psf/Black_P22_e060_f078.raw) |
| Black_P23 | Black screen at P23 | 60 | [#79](background/psf/Black_P23_e060_f079.raw) |
| Black_P24 | Black screen at P24 | 60 | [#80](background/psf/Black_P24_e060_f080.raw) |
| Black_P25 | Black screen at P25 | 60 | [#81](background/psf/Black_P25_e060_f081.raw) |
| Black_P26 | Black screen at P26 | 60 | [#82](background/psf/Black_P26_e060_f082.raw) |
| Black_P27 | Black screen at P27 | 60 | [#83](background/psf/Black_P27_e060_f083.raw) |
