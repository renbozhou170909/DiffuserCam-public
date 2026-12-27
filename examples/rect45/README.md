[English](README.en.md) · **简体中文**

# Rect45 实测与 MATLAB 参考结果

[项目首页](../../README.zh-CN.md) · [实测数据](../../docs/data.md) · [MATLAB 复现](../../matlab/README.md#measured) · [仿真示例](../simulation/README.md)

使用卸下镜头的 ESP32-CAM / OV2640、矩形光阑和双面胶扩散片。此示例使用编号 [033 和 073](../../data/09_Rect45/README.md)，分别为曝光码 45 的第 2 帧点源和第 3 帧场景。它们与重建程序中的 T0045 对应，曝光码不能直接解释为毫秒。

| 输入示意或参考 | 实测编码 | 反演结果 |
|:---:|:---:|:---:|
| ![中心点示意](real_point_target.png) | ![实测点扩散函数](real_point_psf.png) | ![闭环重建点源](real_point_reconstruction.png) |
| ![E 形靶图](real_e_reference.png) | ![G1 场景](real_e_measurement.png) | ![E 重建窗口](real_e_reconstruction.png) |

**点源检验**　上排把点源 G1 按 4 × 4 块取均值，同帧用于标定与反演。重建峰值返回中心，验证了坐标约定。

**实测 E**　下排用未降采样的点源 G1 做单位和归一化，求解扩展物体网格上的强度分布。测量图显示 0–60 DN，重建图取中心 320 × 400 窗口，显示上限为全域系数的 99.8 百分位数。E 靶图仅供形态对照，未作为实测真值或求解初值。

## 模型能否解释实测信号

| 模型预测 | 预测减实测 |
|:---:|:---:|
| ![预测](real_e_prediction.png) | ![残差](real_e_residual.png) |

残差图按 −6 至 6 DN 显示，灰色中值表示零。场景与点源均无配对黑屏，原始偏置保留。相对残差比较预测与观测，无法代表物体域误差。

[对照同一 E 靶图的仿真结果](../simulation/README.md) · [查看实际光路与样机照片](../../docs/hardware.md)

## 四项实验的参考值

这些图和指标来自归档的 MathWorks MATLAB Online R2026b Update 2 单段运行。仿真采用外部 DLMD 标定，实测采用本机采集的 Rect45 点源。两者的 PSF 不共用。

| 实验 | 迭代次数 | 结果 |
|---|---:|---|
| 仿真点源 | 200 | 中心单位脉冲与 PSF 的相对响应误差为 0 |
| 仿真 E | 600 | PSNR 31.50 dB，RMSE 0.0266，前景 IoU 0.9917 |
| 实测点源 | 400 | 峰值位于第 41 行、第 51 列 |
| 实测 E | 4700 | 传感器域相对残差 5.319%，均方根残差 1.323 DN |

实测 E 以零系数起步，相对投影梯度映射为 4.27 × 10⁻⁸，相对原始—对偶间隙为 8.54 × 10⁻⁸，均小于 10⁻⁷。程序用两项判据决定停止，4700 是这次运行的结果。

[仿真指标](model_metrics.csv) · [实测指标](measured_metrics.csv) · [独立复核记录](verification.txt) · [MATLAB 复现说明](../../matlab/README.md) · [返回首页](../../README.zh-CN.md)

## 实测数据复用

本组数据采用 [CC BY 4.0](../../LICENSE-SCOPE.zh-CN.md)，请署名 **DiffuserCam-public contributors**。建议注明光路和帧号，例如“Rect45，点源 033、场景 073”。这两帧及相应标定均来自本项目相机，复现无需外部 PSF。
