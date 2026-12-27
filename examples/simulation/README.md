[English](README.en.md) · **简体中文**

# 从已知 E 靶图到模拟测量

[项目首页](../../README.zh-CN.md) · [MATLAB 复现步骤](../../matlab/README.md#simulation) · [对照实测 E](../rect45/README.md)

这组实验用同一张标定 PSF 生成测量和反演图像。已知 E 靶图可以逐像素比较，所以能直接评估恢复误差。它不包含真实相机的偏置漂移和标定失配。

## 全幅结果

| 输入真值 | 传感器模拟读数 | 重建图 |
|:---:|:---:|:---:|
| ![90 行 160 列的 E 真值](sim_e_target.png) | ![含背景和噪声的测量](sim_e_measurement.png) | ![第 600 次迭代的全幅结果](sim_e_reconstruction.png) |

三图均为 90 行 × 160 列。左图和右图使用相同的 0–1 灰度范围，测量图按自身最大值显示。数值指标由浮点数组计算。

## 迭代如何恢复笔画

![仿真的输入、含噪测量与算法迭代结果](../../docs/images/simulation.png)

首幅是[原靶图局部](model_e_focus.png)，第二幅是[含噪测量的中央区域](model_measurement_focus.png)。后面三幅取重建网格第 23–70 行、第 59–106 列，显示范围均为 0–1。[第 1 次](model_iter1_focus.png)接近全黑。[第 40 次](model_iter40_focus.png)三条横画分开。[第 600 次](model_reconstruction_focus.png)轮廓更接近输入，边缘仍有误差。

## 模型参数与误差

| 步骤 | 标定与参数 | 源码 |
|---|---|---|
| 目标与标定 | 作者提供的 E 靶图。DLMD 的 RGB 点源图先取通道均值，再对 12 × 12 的块取均值，归一化为单位和 | [模型入口](../../matlab/run_diffusercam_model.m) |
| 生成测量 | 完整卷积为 179 × 319，保留第 46–135 行、第 81–240 列。加常量背景 0.01 和标准差 0.001 的零均值高斯噪声，种子 42 | [前向算子](../../matlab/diffusercam_forward.m) |
| 恢复图像 | 扣除已知背景。按中心索引补零到 180 × 320，使用 FFT 实现卷积和伴随。相对正则权重为 10⁻⁴ | [非负重建](../../matlab/reconstruct_lensless.m) |
| 评价 | 真值峰值为 1。以 0.5 为阈值分割真值与重建前景，计算交并比 | [原始指标 CSV](../rect45/model_metrics.csv) |

参考运行的均方根误差为 **0.0266**，峰值信噪比为 **31.50 dB**，前景交并比为 **0.9917**。测量域相对残差为 1.996%。同一程序还用无噪中心点源做坐标检验，单位脉冲响应与标定 PSF 的相对差异为 0。

## 复现图件

在 [MATLAB 仿真说明](../../matlab/README.md#simulation) 中准备外部 PSF。进入 `matlab/`，运行下面的命令即可比较全幅图。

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

[运行四项实验并导出](../../matlab/README.md#reproduce)后，压缩包的 `matlab_results/figures/` 包含以上全幅图和各次迭代的局部图。[图件生成程序](../../matlab/publish_diffusercam_results.m)用同一组输入从零分别计算第 1 和第 40 次迭代，裁剪只用于展示。

## 标定来源与复用

E 靶图由 DiffuserCam-public contributors 制作。PSF 来自 [DiffuserCam Lensless Mirflickr Dataset](https://waller-lab.github.io/LenslessLearning/dataset.html)。使用该标定开展研究时，请引用 Monakhova 等的 [Learned reconstructions for practical mask-based lensless imaging](https://doi.org/10.1364/OE.27.028075)，*Optics Express* **27**，28075–28090（2019）。

[项目许可](../../LICENSE-SCOPE.zh-CN.md)覆盖项目对图件与结果的原创贡献。[外部标定](../../THIRD_PARTY_NOTICES.md#calibration)需单独获取。完整输入包和导出包可能含原始 PSF、裁剪图、中间数组或日志，请仅在本地留存。
