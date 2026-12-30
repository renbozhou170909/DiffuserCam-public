[English](LICENSE-SCOPE.md) · **简体中文**

# 许可范围

[项目首页](README.zh-CN.md) · [第三方声明](THIRD_PARTY_NOTICES.md) · [软件许可正文](LICENSE) · [内容许可正文](licenses/CC-BY-4.0.txt)

版权所有 © 2026 DiffuserCam-public contributors

请按所用材料查找对应许可。两种许可分别适用于不同内容。已有的第三方声明对其标明的材料优先适用。

## 软件 · Apache-2.0

项目贡献者以 [Apache License 2.0](LICENSE) 授权自编软件，包括 `matlab/` 下的 MATLAB 程序、`tools/` 和 `tests/` 下的程序与测试、自编固件及构建配置、仓库配置和文档中的代码示例。

[相机驱动](firmware/Raw8Probe/src/rawcam/)含有上游代码。项目自行编写的修改部分采用 Apache-2.0。复用原有材料时须保留适用的 Espressif 和 OpenMV 声明，包括[补丁](evidence/raw8-driver.patch)中的上游内容。再次分发经过修改的 Apache 文件时，请注明变更并保留必要的声明和许可正文。

## 文档、图像与数据 · CC BY 4.0

贡献者以[知识共享署名 4.0 国际许可协议](https://creativecommons.org/licenses/by/4.0/deed.zh-hans)授权下表中自己享有权利的部分。仓库附有[许可法律文本](licenses/CC-BY-4.0.txt)。

| 材料 | 适用范围 |
|---|---|
| 文档 | Markdown 中的原创正文、表格和示意图。代码示例与第三方材料另按各自许可使用 |
| 相机数据 | `data/` 中的 193 帧自采 RAW8、配套匿名化 JSON 和 34 份实测 PSF 数组，以及[索引](index/)、项目数据清单和实验记录 |
| 照片与靶图 | 项目拍摄的[装置全景](docs/images/setup.jpg)、[支架](docs/images/mount.jpg)、[相机](docs/images/camera-board.png)及自行制作的 [E 靶图](matlab/assets/waller_simulation/groundtruth/e_target.png) |
| 实验结果 | `examples/` 和 `docs/images/` 中本项目制作的测量图、重建图、图示与表格。仿真标定的边界见下节 |

许可仅涉及贡献者有权授予的权利，不给本来就可自由使用的事实和单个测量值增加限制。可分享、改编和商用受许可内容。复用时请标明创作者，保留相关声明，在可行时提供来源与许可链接，并说明所作修改。以下示例适用于未经修改的测量帧。

> Rect45 第 073 帧，来自 DiffuserCam-public contributors 的 *DiffuserCam-public* 项目。[原始帧](data/09_Rect45/letter/073_E_rect_e045.raw) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.zh-hans)。

在其他地方使用时，请将来源链接指向实际使用的副本或版本。如修改了图件，可补充“已裁剪并调整显示范围”等说明。

## 外部材料与仿真

- [上游参考源码](reference/)、随附的许可文本及第三方贡献沿用原条款。另行安装的依赖遵循各自的许可。
- E 靶图为项目自制。仿真 PSF 来自 [DiffuserCam Lensless Mirflickr Dataset](https://waller-lab.github.io/LenslessLearning/dataset.html)，**未随仓库分发**。项目两种许可均不授予该输入、数据集场景照片或已发表论文插图的使用权。
- [仿真 E 示例](examples/simulation/README.md)与 `docs/images/simulation*.png` 展示了使用外部 PSF 计算的结果。CC BY 4.0 仅覆盖项目对这些结果的原创贡献，不授权转发外部 PSF、标定裁剪图或本地运行包。详见[标定来源和研究引文](THIRD_PARTY_NOTICES.md#calibration)。
- 本项目独立实现，与 Waller Lab、Espressif 和 OpenMV 无隶属或背书关系。项目许可不授予对这些名称和商标的权利。
