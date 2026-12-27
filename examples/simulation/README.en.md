**English** · [简体中文](README.md)

# Simulating and reconstructing the letter E

[Home](../../README.md) · [Run in MATLAB](../../matlab/README.en.md#simulation) · [Measured E](../rect45/README.en.md)

We use the same calibrated point spread function (PSF) to generate the measurement and reconstruct the image. The known E target lets us measure the error pixel by pixel. This simulation leaves out sensor offset drift and calibration mismatch.

## Full frames

| Ground truth | Noisy data | Recovered E |
|:---:|:---:|:---:|
| ![E target on a 90 by 160 grid](sim_e_target.png) | ![Sensor measurement with background and noise](sim_e_measurement.png) | ![Full reconstruction after 600 iterations](sim_e_reconstruction.png) |

All three images have 90 rows and 160 columns. The target and reconstruction share a grayscale range of 0 to 1. We scale the measurement to its own maximum for display and compute the metrics from the floating-point arrays.

## How the strokes emerge

![Target, noisy measurement and reconstructions after 1, 40 and 600 iterations](../../docs/images/simulation-en.png)

The first two panels show a [crop of the original target](model_e_focus.png) and the [center of the noisy measurement](model_measurement_focus.png). The last three panels show rows 23–70 and columns 59–106 of the reconstruction, all on the same 0–1 scale.

- [Iteration 1](model_iter1_focus.png) is nearly black.
- By [iteration 40](model_iter40_focus.png), the three horizontal strokes are distinct.
- At [iteration 600](model_reconstruction_focus.png), the outline is closer to the target, with some error along the edges.

## Model settings and error

| Stage | Method | Source |
|---|---|---|
| Target and calibration | Use the supplied E target. Average the RGB channels of the DLMD point source image, average each 12 × 12 block and normalize the PSF to sum to one. | [Model](../../matlab/run_diffusercam_model.m) |
| Measurement | Keep rows 46–135 and columns 81–240 of the 179 × 319 linear convolution. Add a background of 0.01 and zero-mean Gaussian noise with standard deviation 0.001 and seed 42. | [Forward operator](../../matlab/diffusercam_forward.m) |
| Reconstruction | Subtract the known background. Zero-pad to 180 × 320 using the same center convention. Use FFTs for convolution and its adjoint with a relative regularization weight of 10⁻⁴. | [Nonnegative solver](../../matlab/reconstruct_lensless.m) |
| Evaluation | Use a peak value of 1 for PSNR. Threshold the target and reconstruction at 0.5 to compute foreground intersection over union (IoU). | [Metrics CSV](../rect45/model_metrics.csv) |

The reference run gave a root mean square error of **0.0266**, a peak signal-to-noise ratio of **31.50 dB** and a foreground IoU of **0.9917**. The relative residual on the sensor grid was 1.996%. In a separate alignment check, the noise-free response to a centered unit impulse matched the calibrated PSF with zero relative error.

## Reproduce the figures

Follow the [MATLAB guide](../../matlab/README.en.md#simulation) to obtain the external PSF. From the `matlab/` folder, run these commands to compare the full frames.

```matlab
s = run_diffusercam_model();
figure
tiledlayout(1,3)
nexttile
imagesc(s.truth,[0 1])
axis image off
title('Target')
nexttile
imagesc(s.measurement,[0 max(s.measurement(:))])
axis image off
title('Measurement')
nexttile
imagesc(s.reconstruction,[0 1])
axis image off
title('Reconstruction')
colormap(gray(256))
```

After you [run and export all four experiments](../../matlab/README.en.md#reproduce), the archive contains the full frames and iteration crops in `matlab_results/figures/`. The [figure exporter](../../matlab/publish_diffusercam_results.m) starts from zero twice with the same inputs, stopping after 1 and 40 iterations respectively. Cropping here affects only the displayed images.

## Calibration and reuse

The E chart is by DiffuserCam-public contributors. The PSF is from the [DiffuserCam Lensless Mirflickr Dataset](https://waller-lab.github.io/LenslessLearning/dataset.html). For research using this calibration, cite Monakhova et al., [Learned reconstructions for practical mask-based lensless imaging](https://doi.org/10.1364/OE.27.028075), *Optics Express* **27**, 28075–28090 (2019).

The [project license](../../LICENSE-SCOPE.md) covers our contributions to the panels and results. Obtain the [external input](../../THIRD_PARTY_NOTICES.en.md#calibration) separately. Keep complete input and export archives private. They can include the original PSF, cropped copies, intermediate arrays or logs.
