**English** · [简体中文](README.md)

# Reproduce the DiffuserCam experiments in MATLAB

[Home](../README.md) · [Hardware](../docs/hardware.en.md) · [Measured E](#measured) · [Simulation](#simulation) · [MATLAB Online](#online) · [Full run](#reproduce) · [Results](#results)

Start by recovering the letter E from the two RAW8 frames in this repository. You can do this in MATLAB without a camera, Python or any additional calibration files. To run the simulations as well, you’ll need a point spread function (PSF) image from Waller Lab.

If you captured your own frames with matching black-screen backgrounds, follow the [reconstruction steps for new captures](../docs/hardware.en.md#new-captures).

### Choose a starting point

- [`smoke_test`](smoke_test.m) checks the bundled inputs, convolution alignment and point source peak.
- [`run_diffusercam_measured`](run_diffusercam_measured.m) reconstructs the point and the E from the included RAW8 frames.
- [`run_diffusercam_model`](run_diffusercam_model.m) simulates a point source and a noisy measurement of the E. Download [`psf.png`](#simulation) first.
- [`run_online_segment`](run_online_segment.m) runs all four experiments in MathWorks MATLAB with both sets of inputs. Once both stopping criteria are met, [`export_online_results`](export_online_results.m) verifies and packages the results.

The reference run used MATLAB Online R2026b Update 2. The scripts use base MATLAB functions. On Windows, enable the JVM so MATLAB can verify the input files.

Run the MATLAB commands below from the folder containing `smoke_test.m`. If you have the full repository, open the repository root in MATLAB and run `cd matlab` once. For MATLAB Online, you can jump to [preparing a smaller bundle](#online).

<a name="measured"></a>

## 1. Recover the E from two RAW8 frames

Run the following check in the Command Window. Look for `OK: RAW 033 + 073` and a point source peak at `(41,51)`. This check writes no files.

```matlab
smoke_test
```

Now run the full reconstruction on the measured data. The code below displays the sensor measurement, the central crop of the reconstruction and the residual. For the center panel, `imagesc` scales the brightness to the range of values in the crop.

```matlab
r = run_diffusercam_measured();
disp([r.scene.iterations, r.scene.relativeGradientMapping, r.scene.relativePrimalDualGap])

figure
tiledlayout(1,3)
nexttile
imagesc(r.scene.measurementDN,[0 60])
axis image off
title('G1 (DN)')
nexttile
imagesc(r.scene.centerCoefficient)
axis image off
title('Reconstruction')
nexttile
imagesc(r.scene.residualDN,[-6 6])
axis image off
title('Residual (DN)')
colormap(gray(256))
```

The script creates a folder named `results/diffusercam_measured_<timestamp>/` containing `measured_results.mat`, `measured_metrics.csv` and `panels/`. It allows up to 5,000 iterations for the E by default. Check `r.scene.converged` when it finishes. If the solver needs more iterations, set `previousDir` to the output folder printed by the previous run and execute `r = run_diffusercam_measured([],5000,fullfile(previousDir,'measured_results.mat'))`. The new run writes to a separate folder, preserving the previous results.

**How to read the panels**

| G1 measurement | Reconstructed E | Residual |
|:---:|:---:|:---:|
| ![Green sensor plane, 0 to 60 DN](../examples/rect45/real_e_measurement.png) | ![Center crop of the reconstructed E](../examples/rect45/real_e_reconstruction.png) | ![Prediction minus measurement, −6 to 6 DN](../examples/rect45/real_e_residual.png) |

[Frame 033](../data/09_Rect45/point/033_rect_e045.raw) records the calibration point and [frame 073](../data/09_Rect45/letter/073_E_rect_e045.raw) records the E. Neither has a paired dark frame, so the reconstruction retains the sensor offset.

- **Left** shows the first green channel (G1) in digital numbers (DN).
- **Center** should show the vertical stroke and three horizontal strokes of the E.
- **Right** shows the model prediction minus the measurement. Mid-gray represents zero.

For a direct comparison with the [reference panels](../examples/rect45/README.en.md), open `panels/real_e_reconstruction.png`. The exported image sets white to the 99.8th percentile of the coefficients across the entire reconstruction.

<a name="simulation"></a>

## 2. Simulate the point source and the E

For research using the calibration, please cite [Monakhova et al., *Learned reconstructions for practical mask-based lensless imaging*, Optics Express 27, 28075–28090 (2019)](https://doi.org/10.1364/OE.27.028075). Waller Lab supplies the calibration. The [project licenses](../LICENSE-SCOPE.md) cover the original MATLAB code and E target and exclude the external PSF.

1. See [Waller Lab’s dataset description](https://waller-lab.github.io/LenslessLearning/dataset.html) for the calibration source. From the root of the [DiffuserCam Lensless Mirflickr Dataset (DLMD) mirror](https://huggingface.co/datasets/bezzam/DiffuserCam-Lensless-Mirflickr-Dataset/tree/main), download only the **original `psf.png`**. You can skip the TIFF files and the rest of the dataset.
2. Under `matlab/`, create `assets/waller_simulation/psf/` and save the image as `assets/waller_simulation/psf/psf.png`. The original is a 1920 × 1080 RGB image of 726,382 bytes. MATLAB checks its SHA-256 hash against the [simulation manifest](assets/waller_simulation/manifest.json). The repository includes the [E target](assets/waller_simulation/groundtruth/e_target.png).
3. To run just the two simulations, use the commands below. If you plan to run all four experiments together, skip to [Section 4](#reproduce) to avoid running the simulations twice.

```matlab
s = run_diffusercam_model();
disp(s.metrics)
disp(s.pointTest.responseRelativeError)
```

The model averages the RGB channels and then averages each 12 × 12 pixel block of the PSF. It normalizes the PSF to sum to one, applies [linear convolution and cropping](diffusercam_forward.m) to the E target and returns a 90 × 160 measurement. The model adds a constant background of 0.01 and Gaussian noise with a standard deviation of 0.001, using `rng(42,'twister')`. It subtracts the known background before reconstruction. The point source test uses the noise-free response to check that a centered unit impulse reproduces the PSF.

![Crops of the target, noisy measurement and the E after 1, 40 and 600 iterations](../docs/images/simulation-en.png)

The figure shows crops from the reference run. In `results/diffusercam_e_model_<timestamp>/panels/`, compare the full frames in `sim_e_target.png`, `sim_e_measurement.png` and `sim_e_reconstruction.png`. The parent folder contains `model_results.mat` and `model_metrics.csv`. See the [full images and iteration details](../examples/simulation/README.en.md) for display ranges and dimensions.

<a name="online"></a>

## 3. Prepare a small bundle for MATLAB Online

Open a **local terminal at the repository root** and run one of the commands below. The [packaging script](../tools/pack_matlab.py) uses only the Python standard library (tested on Python 3.11) and writes files locally. The first command uses the included inputs. The second requires the PSF from [Section 2](#simulation).

```sh
python tools/pack_matlab.py
python tools/pack_matlab.py --psf matlab/assets/waller_simulation/psf/psf.png
```

| Archive in `runs/` | What you can run |
|---|---|
| `DiffuserCam_MATLAB_measured.zip` | The smoke test and both measured reconstructions |
| `DiffuserCam_MATLAB_full.zip` | All of the above, both simulations and the full checkpointed workflow. This bundle contains the PSF you obtained separately. Keep it for your own computations. |

Both bundles contain `LICENSE`, `licenses/CC-BY-4.0.txt` and bilingual `USAGE.txt` with attribution and input sources. The full bundle includes the external PSF and displays a privacy warning when built. **Use the full ZIP only in your own private workspace. Do not attach it to a release.**

Place the selected ZIP in an empty folder in MATLAB Online and run the commands below from that folder. If you chose the measured bundle, replace `full` with `measured` in the first line. Both archives extract to a folder with the same name, so use a separate empty folder for each bundle.

```matlab
unzip('DiffuserCam_MATLAB_full.zip')
cd DiffuserCam_MATLAB
smoke_test
```

With the measured bundle, continue with `r = run_diffusercam_measured();` in [Section 1](#measured). With the full bundle, continue to [Section 4](#reproduce).

<a name="reproduce"></a>

## 4. Run all four experiments from scratch and export the results

In the folder containing `smoke_test.m`, make sure the PSF is in place and start with a fresh copy of the project or bundle. The first command runs the two simulations and starts the two measured reconstructions. It saves progress in `online_run/`, independent of the `results/` folder used by the standalone commands.

```matlab
run_online_segment
```

- If you see `Checkpoint saved`, wait for the command to finish, then run `run_online_segment` again. Each segment allows 620 seconds and up to 12,000 iterations for the measured E by default. Allow extra time for the simulations, point source reconstruction and file output. Use `run_online_segment(300,12000)` for a shorter segment. Each restart preserves the image coefficients and resets the acceleration momentum.
- When you see `Both criteria met` or `already met both criteria`, run the export command below. The [verification script](verify_matlab_run.m) independently recomputes both convergence metrics. The exporter also checks that the reconstruction started from zero and that the checkpoints form a continuous sequence.

```matlab
export_online_results
```

Extract `DiffuserCam_MATLAB_Online_results.zip` and review `measured/verification.txt` for the final metrics. The file `segments.csv` lists the initial and final iteration counts for each segment. The numerical arrays are in `simulation/` and `measured/`. The figures are in `matlab_results/figures/`.

Keep `run.log` and the results ZIP private. The log can contain workspace paths. `model_results.mat` stores the external PSF array, while `sim_point_psf.png` and `model_psf_focus.png` show the calibration or a crop. Do not publish these files directly. Check attribution and metadata before sharing individual outputs.

<a name="results"></a>

## 5. Check the results

| Experiment | Reference iterations | Expected result |
|---|---:|---|
| Simulated point source | 200 | Zero relative error between the unit impulse response and the PSF |
| Simulated E | 600 | PSNR 31.50 dB, RMSE 0.0266, foreground IoU 0.9917 at a threshold of 0.5 |
| Measured point source | 400 | Peak at row 41, column 51 |
| Measured E | 4,700 | Relative sensor residual 5.319%, RMS residual 1.323 DN |

The [reference run](../examples/rect45/verification.txt) finished in one segment. For the measured E, the relative projected gradient mapping was `4.27e-8` and the relative primal–dual gap was `8.54e-8`. **Both metrics must be at or below `1e-7` for the solver to declare convergence.** Segment lengths, MATLAB versions and floating-point arithmetic can affect the iteration count.

The measured E has no aligned ground truth, so the sensor residual cannot tell us the PSNR of the reconstructed image. The measured point source test uses the same frame for calibration and reconstruction. It checks the coordinate convention and the calculation itself.

<details>
<summary>How the code maps sensor inputs to reconstructed images</summary>

- The [measurement manifest](assets/measured_t0045/manifest.json) identifies two 800-column × 640-row BGGR RAW8 frames. The [reader](read_raw8_g1.m) extracts green pixels from odd rows and even columns using MATLAB indexing to form a 320 × 400 G1 array.
- The [measured reconstruction](run_diffusercam_measured.m) normalizes the full G1 point source array to calibrate the E reconstruction. It uses a 640 × 800 object grid and a 960 × 1200 FFT grid. The crop starts at row 321, column 401. The point source consistency check separately averages 4 × 4 pixel blocks.
- The [shared solver](reconstruct_lensless.m) uses zero-padded FFTs, the adjoint operator and projected iterations with momentum restarts to enforce nonnegativity. The relative L2 regularization weights are `1e-4` for the simulated E, `1e-8` for the simulated point, `1e-8` for the measured E and `1e-7` for the measured point.
- The [figure exporter](publish_diffusercam_results.m) runs as part of Section 4. The optional [paper integration script](run_diffusercam_paper.m) requires a separate folder containing `main.tex`. All four experiments run without the paper sources.

</details>

### Troubleshooting

| Symptom | What to do |
|---|---|
| MATLAB cannot find `smoke_test` or the RAW files | Check that the current folder contains `smoke_test.m`. In a full checkout, keep `data/09_Rect45/` under the repository root alongside the `matlab/` folder. For a portable copy, use the bundle in Section 3. |
| `SHA-256 mismatch` | Compare the file with its manifest. Re-saving a PNG can change its hash. The packaging script accepts both the original mirror file and the archived PNG with identical pixel values. |
| Incompatible checkpoint or a fresh run needed | Keep the MATLAB version, inputs and parameters consistent. To start over, use a clean copy or move `online_run/` and the previous results ZIP to a different folder first. |
| `Result archive already exists` | Keep the checkpoints. Move only the old ZIP and run `export_online_results` again. |
| Slightly different simulation metrics in Octave | Random sequences can differ across environments. The checkpointed workflow and independent verification require MathWorks MATLAB. |

[Project home](../README.md) · [Hardware setup and calibration](../docs/hardware.en.md) · [Measured images and reference data](../examples/rect45/README.en.md)
