[English](README.en.md) · **简体中文**

# 02_Cross60 · 400 mm 横移点源

[返回工程总览](../../README.zh-CN.md) · [实测数据索引](../../docs/data.md) · [全部配对清单](../../index/光路与配对清单.csv)

圆形支架上固定双面胶扩散片，手电筒与小孔整体横移，曝光码 60。P0 和 P1 各取前五张，统一扣前后三帧的合并均值。Q 只做测试。回位复现未通过，不能据此假定全视场有效。

本组 3 张精选，目录内有 2 份 G1 核、6 帧背景和 8 帧额外计算输入。跨组引用直接指向原件。

| 编号 | 精选 RAW | 曝光码 | 使用的 PSF | 本帧背景组 | 状态 |
|---|---|---:|---|---|---|
| 002 | [横移点源 P0](point/002_cross_P0_e060.raw) | 60 | [h0](psf/h0_G1_signed.npy) | Cross6 | 标定 |
| 003 | [横移点源 P1_minus20](point/003_cross_P1_minus20_e060.raw) | 60 | [h1](psf/h1_G1_signed.npy) | Cross6 | 标定 |
| 004 | [横移点源 Q](point/004_cross_Q_e060.raw) | 60 | [h0](psf/h0_G1_signed.npy)、[h1](psf/h1_G1_signed.npy) | Cross6 | 同批对照 |

## 配对说明

- 002　X = 0 mm。只用前 5 张点源，扣 6 张合并背景。
- 003　X = -20 mm。只用前 5 张点源，扣 6 张合并背景。
- 004　Q 位于 X = −10 mm。单帧留出测试，分别用两核对照，未用 Q 训练新核。

## PSF 来源

点源列按计算顺序列出相机帧号。signed 保留有符号 DN，sum1 按代数和归一化，uncorrected_sum1 未扣背景。

| 核 | 点源帧号 | 标定背景 | 数值形式 |
|---|---|---|---|
| [h0](psf/h0_G1_signed.npy) | [#13](calibration/h0_e060_f013.raw)、[#14](calibration/h0_e060_f014.raw)、[#15](point/002_cross_P0_e060.raw)、[#16](calibration/h0_e060_f016.raw)、[#17](calibration/h0_e060_f017.raw) | Cross6 | signed |
| [h1](psf/h1_G1_signed.npy) | [#34](calibration/h1_e060_f034.raw)、[#35](calibration/h1_e060_f035.raw)、[#36](calibration/h1_e060_f036.raw)、[#37](point/003_cross_P1_minus20_e060.raw)、[#38](calibration/h1_e060_f038.raw) | Cross6 | signed |

## 背景原帧

相机帧号只在所在批次内有效。下列链接指向未修改像素的 RAW8。

| 背景组 | 内容 | 曝光码 | 相机帧号 |
|---|---|---:|---|
| Cross6 | 横移前后各 3 帧 | 60 | [#10](background/psf/Cross_before_e060_f010.raw)、[#11](background/psf/Cross_before_e060_f011.raw)、[#12](background/psf/Cross_before_e060_f012.raw)、[#47](background/psf/Cross_after_e060_f047.raw)、[#48](background/psf/Cross_after_e060_f048.raw)、[#49](background/psf/Cross_after_e060_f049.raw) |
