[English](README.md) · **简体中文**

# DiffuserCam · 无透镜成像

[硬件搭建](docs/hardware.md) · [MATLAB 复现](matlab/README.md) · [实测数据](docs/data.md) · [采集工具](tools/README.md) · [仿真示例](examples/simulation/README.md) · [实测示例](examples/rect45/README.md)

最初接触无透镜成像时，我被 [DiffuserCam](https://waller-lab.github.io/DiffuserCam/) 的工作深深吸引。然而，作为一名本科生，我没有暗室、精密光学平台，也缺少购买现有实验套件的预算。

于是，我开始尝试用一块几十元的 **ESP32-CAM** 和一片随处可见的双面胶，搭建自己的第一台无透镜相机。

如今，我将这个过程中积累的[代码](matlab/README.md)、[实测数据](docs/data.md)和[实验经验](docs/hardware.md)全部开源。希望下一位和当初的我一样，对计算成像充满好奇却无从下手的同学，能够更容易地迈出第一步。

[![Rect45 实验现场、原始 G1 测量与 MATLAB 重建的字母 E](docs/images/rect45.png)](examples/rect45/README.md)

我取出 OV2640 的镜片，在镜筒前端装上双面胶扩散片和矩形光阑。相机对准屏幕上的字母 E 时，传感器只记录了中间那团光斑。用点光源标定相机的点扩散函数（PSF）后，我用 MATLAB 从这一帧测量中恢复了 E 的笔画，结果见右图。

## 用两帧 RAW8 重建 E

将 MATLAB 当前文件夹设为仓库根目录。仓库已包含[标定点源 033](data/09_Rect45/point/033_rect_e045.raw) 和[实测场景 073](data/09_Rect45/letter/073_E_rect_e045.raw)，无需相机或外部数据。

```matlab
cd matlab
smoke_test
r = run_diffusercam_measured();
imagesc(r.scene.centerCoefficient)
axis image off
colormap(gray(256))
```

快速检查会确认点源峰值回到中心 `(41, 51)`。完整重建的图像、残差与指标保存在 `matlab/results/`。上图取自导出的中心窗口。`imagesc` 会自动调整显示范围，亮度可能略有不同。

MATLAB Online R2026b 的参考运行在第 **4700** 次迭代同时满足两个收敛判据。将重建图重新投影到传感器上，相对残差为 **5.319%**。这组数据没有配对黑屏，也没有与重建网格配准的真值，因此只能用残差评价测量拟合程度。

[实测重建步骤与残差分析](matlab/README.md#measured) · [查看实测点源、E、预测和残差](examples/rect45/README.md)

## 在 MATLAB 中模拟成像与重建

仿真使用已知的 E 靶图和 Waller Lab 的标定 PSF。在 MATLAB 中先做二维线性卷积，裁剪到传感器窗口，再加上背景与高斯噪声。反演时只把标定核与扣背景测量交给[重建程序](matlab/reconstruct_lensless.m)，保留原图用于计算误差。

[![仿真 E、含噪测量和第 1、40、600 次迭代的局部图像](docs/images/simulation.png)](examples/simulation/README.md)

第 40 次迭代时，三条横画已经分开。第 600 次迭代时，笔画边缘更清晰，重建 PSNR 为 **31.50 dB**，前景 IoU 为 **0.9917**。最后三幅采用同一局部窗口和灰度标尺。[查看全幅图和参数](examples/simulation/README.md)

按[仿真说明](matlab/README.md#simulation)放好外部 `psf.png`，在 `matlab/` 目录执行下方命令。

```matlab
s = run_diffusercam_model();
disp(s.metrics)
```

[为 MATLAB Online 准备精简包](matlab/README.md#online) · [从零运行四项实验](matlab/README.md#reproduce) · [核对参考指标](matlab/README.md#results)

## 搭建无透镜相机

![点光源标定光路。显示屏亮点发出的光经过矩形光阑和双面胶扩散片，到达 ESP32-CAM 上的 OV2640 传感器](docs/images/optical-path.svg)

1. 取出 OV2640 镜片，保留镜筒。在筒口贴一层透明双面胶，用电工胶带在朝向屏幕的一面围出矩形开口。
2. 在屏幕中心显示一个小亮点，采集点扩散函数（PSF）。检查光斑纹理是否清晰、亮部是否饱和。
3. **固定相机、扩散片和屏幕。** 切换到字母 E，采集场景帧。移动光阑、更换胶带或改变物距后需重新标定。

<p align="center">
  <img src="docs/images/setup.jpg" width="42%" alt="暗环境中相机正对显示字母 E 的屏幕">
  <img src="docs/images/mount.jpg" width="23.6%" alt="固定在支架上的相机">
  <img src="docs/images/camera-board.png" width="30.3%" alt="ESP32-CAM 特写，可见 OV2640 镜筒前端的双面胶扩散片和供电接线">
</p>

[硬件搭建教程](docs/hardware.md)涵盖材料、装配、串口连接、固件检查和点源采集。已有硬件可直接查阅[相机固件](docs/firmware.md)与[采集命令](tools/README.md)。

## 数据与代码

[12 组实测数据](docs/data.md)共 193 帧 RAW8，包含 94 张精选帧和 99 张辅助帧。每帧为 800 × 640 的 BGGR 数据，并配有同名 JSON。复用标定时请先查[逐帧配对清单](index/光路与配对清单.csv)。本页使用 Rect45 的 `033 / 073`，相邻的 `034 / 074` 是另一套光路。

| 任务 | 入口 |
|---|---|
| 浏览 34 份 PSF 和各批次限制 | [光路索引](docs/data.md) · [核验方法](index/核验.md) |
| 阅读成像模型和求解器 | [卷积与裁剪](matlab/diffusercam_forward.m) · [FFT 迭代](matlab/reconstruct_lensless.m) · [独立核验](matlab/verify_matlab_run.m) |
| 检查数据和传输 | [数据复算](tools/check_data.py) · [串口回放](tests/replay_wire.py) · [输入包测试](tests/check_matlab_bundle.py) |

## 参考与许可

[Waller Lab 原项目](https://waller-lab.github.io/DiffuserCam/)提供了从单帧测量重建三维体数据的[论文](https://doi.org/10.1364/OPTICA.5.000001)和 [MATLAB 实现](https://github.com/Waller-Lab/DiffuserCam)。本项目限定在固定物距的二维平面，用补零 FFT 加速带非负约束和二范数正则项的迭代反演。

仿真标定来自 [Waller Lab DLMD](https://waller-lab.github.io/LenslessLearning/dataset.html)，原始 PSF 单独获取。使用这一标定开展研究时，请引用 [Monakhova 等（2019）](https://doi.org/10.1364/OE.27.028075)。

| 复用内容 | 适用许可 |
|---|---|
| 自编程序、固件中的项目贡献、代码示例 | [Apache-2.0](LICENSE) |
| 项目文档、照片、E 靶图、实测数据及原创图件 | [CC BY 4.0](licenses/CC-BY-4.0.txt)，署名 **DiffuserCam-public contributors** |
| 上游驱动和外部标定 | [第三方声明](THIRD_PARTY_NOTICES.md) |

混合来源的文件和仿真结果详见[许可范围](LICENSE-SCOPE.zh-CN.md)。外部 PSF 和本地运行包不随项目发布。[引用本项目](CITATION.cff)。
