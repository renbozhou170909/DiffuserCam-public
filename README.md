**English** · [简体中文](README.zh-CN.md)

# DiffuserCam · Lensless imaging with an ESP32-CAM

[Hardware](docs/hardware.en.md) · [MATLAB](matlab/README.en.md) · [Data](docs/data.en.md) · [Capture](tools/README.en.md) · [Simulation](examples/simulation/README.en.md) · [Measured E](examples/rect45/README.en.md)

When I first came across [Waller Lab’s DiffuserCam](https://waller-lab.github.io/DiffuserCam/), I was fascinated by the idea of taking a picture without a lens. As an undergraduate, I had no darkroom, no access to a precision optical bench, and no budget for a ready-made kit.

So I set out to build my first lensless camera with an **ESP32-CAM** module that cost a few tens of yuan and a small piece of ordinary double-sided tape.

I’ve shared [the code I wrote](matlab/README.en.md), [the raw frames I captured](docs/data.en.md), and [what I learned building the camera](docs/hardware.en.md). If you’re a student who’s curious about computational imaging but unsure where to start, I’ve been there. I hope this project makes your first step a little easier.

[![A screen displaying the letter E, the diffuse pattern recorded by the OV2640 sensor, and the E reconstructed in MATLAB](docs/images/rect45-en.png)](examples/rect45/README.en.md)

I removed the lens elements from the OV2640 and fitted the barrel with a tape diffuser and a rectangular aperture. When I pointed the camera at the letter E, the sensor recorded the patch of light in the middle panel. After calibrating the camera with a point source, I used MATLAB to recover the strokes on the right from that single exposure.

## Recover the E from two frames

Both RAW8 frames are included, so you can run this example without a camera or extra downloads. [Frame 033](data/09_Rect45/point/033_rect_e045.raw) records the camera’s response to a point source, known as the point spread function (PSF). [Frame 073](data/09_Rect45/letter/073_E_rect_e045.raw) records the E.

In MATLAB, set the current folder to the repository root and run these commands.

```matlab
cd matlab
smoke_test
r = run_diffusercam_measured();
imagesc(r.scene.centerCoefficient)
axis image off
colormap(gray(256))
```

The smoke test checks that the reconstructed point peaks at row 41, column 51. The full run saves images, residuals and metrics under `matlab/results/`. The figure above shows the exported center crop. Its brightness may differ slightly from the automatic scaling in `imagesc`.

In the [MATLAB Online R2026b reference run](examples/rect45/verification.txt), the solver met both convergence criteria after **4,700 iterations**. Projecting the reconstruction back onto the sensor gave a **5.319% relative residual**. This measures how closely the prediction matches the sensor data. We retained the sensor offset because the capture has no paired dark frame. Without aligned ground truth, we cannot compute PSNR for the reconstructed E.

[Reconstruct the measured E and inspect residuals](matlab/README.en.md#measured) · [Reference images](examples/rect45/README.en.md)

## Simulate and reconstruct the E

For the simulation, MATLAB convolves a known [E target](matlab/assets/waller_simulation/groundtruth/e_target.png) with a PSF from Waller Lab, crops the result to the sensor area, then adds a constant background and Gaussian noise. The [solver](matlab/reconstruct_lensless.m) takes the PSF and the background-subtracted measurement. We keep the original E for scoring.

[![The E target, a noisy simulated measurement, and reconstruction crops at iterations 1, 40 and 600](docs/images/simulation-en.png)](examples/simulation/README.en.md)

By iteration 40, the three horizontal strokes are distinct. At iteration 600, the edges are sharper and the reconstruction reaches **31.50 dB PSNR** and **0.9917 foreground IoU**. The three reconstruction panels share the same crop and grayscale range. [See full images and simulation settings](examples/simulation/README.en.md).

Download the original `psf.png` from the [DLMD mirror](https://huggingface.co/datasets/bezzam/DiffuserCam-Lensless-Mirflickr-Dataset/tree/main). Save it at `matlab/assets/waller_simulation/psf/psf.png`, creating the `psf/` folder if needed. Run these commands from the `matlab/` folder.

```matlab
s = run_diffusercam_model();
disp(s.metrics)
```

[PSF setup](matlab/README.en.md#simulation) · [MATLAB Online setup](matlab/README.en.md#online) · [Run all four experiments](matlab/README.en.md#reproduce) · [Check the results](matlab/README.en.md#results)

## Build the camera

![Light from a point on the display passes through a rectangular aperture and a tape diffuser to the OV2640 sensor on the ESP32-CAM](docs/images/optical-path-en.svg)

1. Remove the OV2640 lens elements and keep the barrel. Stretch one layer of clear double-sided tape across the rim. Use electrical tape on the screen-facing side to leave a rectangular opening.
2. Display a small bright dot at the center of the screen and capture its PSF. Check that the pattern has visible texture and that the highlights are not saturated.
3. **Keep the camera, diffuser and screen fixed.** Switch the display to the letter E and capture a second frame. Repeat the calibration if you move the aperture, replace the tape or change the object distance.

<p align="center">
  <img src="docs/images/setup.jpg" width="42%" alt="Camera facing a screen displaying the letter E in a darkened room">
  <img src="docs/images/mount.jpg" width="23.6%" alt="Camera on its mounting bracket">
  <img src="docs/images/camera-board.png" width="30.3%" alt="Close-up of the ESP32-CAM, the tape over the OV2640 lens barrel and the power leads">
</p>

The [hardware guide](docs/hardware.en.md) covers the parts, wiring, calibration and capture steps, including how to reconstruct your own data in MATLAB. See the [camera firmware notes](docs/firmware.en.md) for the board configuration and the [capture tool reference](tools/README.en.md) for command examples.

## Data and code

The [12 capture sets](docs/data.en.md) contain **193 RAW8 frames** (94 selected and 99 auxiliary). Each frame stores an 800 × 640 BGGR mosaic and comes with a matching JSON file. Check the [frame pairing table](index/pairings.en.csv) before reusing a PSF. The Rect45 example uses `033 / 073`. The adjacent pair `034 / 074` belongs to a different optical setup.

| Task | Resources |
|---|---|
| Browse 34 PSFs and capture limitations | [Capture index](docs/data.en.md) · [Validation notes](index/verification.en.md) |
| Inspect the imaging model | [Convolution and crop](matlab/diffusercam_forward.m) · [FFT solver](matlab/reconstruct_lensless.m) · [Independent checks](matlab/verify_matlab_run.m) |
| Check data and transport | [Data checks](tools/check_data.py) · [Serial replay](tests/replay_wire.py) · [MATLAB bundle tests](tests/check_matlab_bundle.py) |

## References and licensing

[Waller Lab’s DiffuserCam](https://waller-lab.github.io/DiffuserCam/) reconstructs a 3D volume from a single exposure. See the [original paper](https://doi.org/10.1364/OPTICA.5.000001) and [MATLAB implementation](https://github.com/Waller-Lab/DiffuserCam). Our camera recovers a 2D scene at a fixed distance. The iterative solver uses zero-padded FFTs, a nonnegativity constraint and L2 regularization.

The simulation uses a separately obtained calibration from the [DiffuserCam Lensless Mirflickr Dataset](https://waller-lab.github.io/LenslessLearning/dataset.html). If you use this calibration in research, cite [Monakhova et al. (2019)](https://doi.org/10.1364/OE.27.028075).

| Reusing | License |
|---|---|
| Original software, firmware contributions and code examples | [Apache-2.0](LICENSE) |
| Project documentation, photos, E target, measured data and original figures | [CC BY 4.0](licenses/CC-BY-4.0.txt) · Credit **DiffuserCam-public contributors** |
| Upstream drivers and external calibration | [Third-party notices](THIRD_PARTY_NOTICES.en.md) |

Check the [license scope](LICENSE-SCOPE.md) for mixed files and simulation outputs. The external PSF and local run archives are excluded. [Cite this project](CITATION.cff).
