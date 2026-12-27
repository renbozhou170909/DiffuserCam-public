**English** · [简体中文](README.md)

# Rect45 · Reconstructing a measured E in MATLAB

[Home](../../README.md) · [Data](../../docs/data.en.md) · [Run in MATLAB](../../matlab/README.en.md#measured) · [Simulation](../simulation/README.en.md)

We removed the lens from an ESP32-CAM with an OV2640 sensor and mounted a rectangular aperture in front of a double-sided tape diffuser. [Frames 033 and 073](../../data/09_Rect45/README.en.md) are the second point source exposure and the third scene exposure at exposure code 45. The reconstruction code calls this run `T0045`. The exposure code is a register value. It has no direct conversion to milliseconds.

| Reference | Sensor | Recovered |
|:---:|:---:|:---:|
| ![Illustration of a centered point source](real_point_target.png) | ![Measured point spread function](real_point_psf.png) | ![Reconstructed point at the center](real_point_reconstruction.png) |
| ![E target for visual comparison](real_e_reference.png) | ![First green plane of the measured E](real_e_measurement.png) | ![Central crop of the reconstructed E](real_e_reconstruction.png) |

**Point source check.** In the top row, MATLAB averages 4 × 4 blocks of the first green plane (G1). We use the same frame for calibration and reconstruction. The peak returns to the center, confirming the coordinate convention.

**Measured E.** The bottom row uses the full G1 array from the point source, normalized to sum to one. The solver estimates the scene intensity on an extended grid. We display the measurement from 0 to 60 digital numbers (DN) and show the central 320 rows × 400 columns of the reconstruction. White corresponds to the 99.8th percentile of the coefficients across the full grid. The E target is a visual reference only. The solver starts from zero, and the experiment has no aligned ground truth.

## How well does the model predict the measurement?

| Predicted sensor image | Prediction minus measurement |
|:---:|:---:|
| ![Reconstruction projected onto the sensor](real_e_prediction.png) | ![Residual from −6 to 6 DN with zero in mid-gray](real_e_residual.png) |

The residual panel spans −6 to 6 DN, with zero in mid-gray. Neither the point source nor the scene has a paired black-screen exposure, so both retain their original offsets. The relative residual measures agreement on the sensor. It cannot tell us the error in the reconstructed scene.

[Compare the simulated E](../simulation/README.en.md) · [See the optical layout and camera photos](../../docs/hardware.en.md)

## Reference results for the four experiments

The archived MATLAB Online R2026b Update 2 run completed in one segment. The simulations use the external DLMD calibration. The measured reconstructions use the point spread function (PSF) recorded with this Rect45 camera.

| Experiment | Iterations | Result |
|---|---:|---|
| Simulated point | 200 | Zero relative error between the centered impulse response and the PSF |
| Simulated E | 600 | PSNR 31.50 dB, RMSE 0.0266, foreground IoU 0.9917 |
| Measured point | 400 | Peak at row 41, column 51 |
| Measured E | 4,700 | Relative sensor residual 5.319%, RMS residual 1.323 DN |

Starting from zero, the measured E reached a relative projected gradient mapping of **4.27 × 10⁻⁸** and a relative primal–dual gap of **8.54 × 10⁻⁸**. Both fell below 10⁻⁷. The solver checks both values to decide when to stop. The iteration count can vary between runs.

[Simulation metrics](model_metrics.csv) · [Measured metrics](measured_metrics.csv) · [Independent checks](verification.txt) · [MATLAB guide](../../matlab/README.en.md) · [Home](../../README.md)

## Reuse the measured data

Credit **DiffuserCam-public contributors** under [CC BY 4.0](../../LICENSE-SCOPE.md). Cite the setup and frame IDs, for example “Rect45, point 033 and scene 073”. Both frames and this calibration come from our camera. They require no external PSF.
