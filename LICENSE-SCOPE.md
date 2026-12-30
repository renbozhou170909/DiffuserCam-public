**English** · [简体中文](LICENSE-SCOPE.zh-CN.md)

# License scope

[Home](README.md) · [Third-party notices](THIRD_PARTY_NOTICES.en.md) · [Software license](LICENSE) · [Content license](licenses/CC-BY-4.0.txt)

Copyright © 2026 DiffuserCam-public contributors

Choose the license by the material you reuse. The two licenses apply to different parts of the repository. Existing third-party notices take precedence for the material they identify.

## Software · Apache-2.0

The contributors license their original software under the [Apache License, Version 2.0](LICENSE). This covers the MATLAB programs in `matlab/`, programs and tests in `tools/` and `tests/`, project-authored firmware and build configuration, repository configuration and code examples in the documentation.

The [camera driver](firmware/Raw8Probe/src/rawcam/) contains upstream code. Apache-2.0 covers the project's own modifications. Keep applicable Espressif and OpenMV notices with the original material, including upstream portions in the [patch](evidence/raw8-driver.patch). When redistributing modified Apache files, mark your changes and retain the required notices and license text.

## Documentation, images and data · CC BY 4.0

The contributors license their rights in the following materials under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). The [full legal text](licenses/CC-BY-4.0.txt) is included.

| Material | Files covered |
|---|---|
| Documentation | Original prose, tables and diagrams in the Markdown files, excluding code examples and third-party material |
| Camera data | The 193 project RAW8 captures, their anonymized JSON records, 34 measured PSF arrays in `data/`, the [indexes](index/), project data manifests and experimental records |
| Photographs and target | The [setup](docs/images/setup.jpg), [mount](docs/images/mount.jpg) and [camera](docs/images/camera-board.png) photographs, and the [E chart](matlab/assets/waller_simulation/groundtruth/e_target.png) made for this project |
| Results | The project's measurements, reconstructions, original graphics and tables under `examples/` and `docs/images/`, subject to the calibration distinction below |

The license applies only where the contributors have rights to grant. Facts and individual readings that are free of applicable rights remain free to use. You may share or adapt covered content, including commercially. Credit the creator, retain relevant notices, link to the source and license where practicable, and indicate changes. A suitable credit for an unchanged measurement is

> Rect45, frame 073, from *DiffuserCam-public* by DiffuserCam-public contributors. [Source frame](data/09_Rect45/letter/073_E_rect_e045.raw) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

When reusing this credit elsewhere, link to the copy or release you used. For a modified figure, add a description such as “cropped and rescaled”.

## External materials and simulation

- [Reference sources](reference/), bundled license texts and existing third-party contributions retain their original terms. Dependencies you install separately are governed by their own licenses.
- The E chart is a project asset. The simulation PSF comes from the [DiffuserCam Lensless Mirflickr Dataset](https://waller-lab.github.io/LenslessLearning/dataset.html) and is **not included**. Neither project license grants rights in that input, the dataset's scene photographs or figures from published papers.
- The [simulated E panels](examples/simulation/README.en.md) and `docs/images/simulation*.png` show calculations using the external PSF. CC BY 4.0 covers the project's own contributions to these results only. It does not authorize redistribution of the PSF, a calibration crop or the local run bundles. See the [calibration credit and research citation](THIRD_PARTY_NOTICES.en.md#calibration).
- This independent implementation has no affiliation with or endorsement from Waller Lab, Espressif or OpenMV. No rights in their names or marks are granted here.
