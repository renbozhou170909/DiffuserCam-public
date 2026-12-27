[English](README.en.md) · **简体中文**

# 09_Rect45 · 扩散片前矩形光阑

[返回工程总览](../../README.zh-CN.md) · [实测数据索引](../../docs/data.md) · [全部配对清单](../../index/光路与配对清单.csv)

曝光码 45。历史实验明确未扣背景，点源 G1 直接除以代数和，作临时核。与后来的 v4 分开。

本组 2 张精选，目录内有 1 份 G1 核、0 帧背景和 0 帧额外计算输入。跨组引用直接指向原件。

| 编号 | 精选 RAW | 曝光码 | 使用的 PSF | 本帧背景组 | 状态 |
|---|---|---:|---|---|---|
| 033 | [矩形光阑点源](point/033_rect_e045.raw) | 45 | [Rect45](psf/Rect45_G1_uncorrected_sum1.npy) | 无 | 未扣背景 |
| 073 | [矩形光阑 E](letter/073_E_rect_e045.raw) | 45 | [Rect45](psf/Rect45_G1_uncorrected_sum1.npy) | 无 | 未扣背景 |

## 配对说明

- 033、073　点源直接归一化，场景直接取 G1，均未扣背景。临时核。

## PSF 来源

点源列按计算顺序列出相机帧号。signed 保留有符号 DN，sum1 按代数和归一化，uncorrected_sum1 未扣背景。

| 核 | 点源帧号 | 标定背景 | 数值形式 |
|---|---|---|---|
| [Rect45](psf/Rect45_G1_uncorrected_sum1.npy) | [#2](point/033_rect_e045.raw) | 无 | uncorrected_sum1 |

[实测 E 与残差](../../examples/rect45/README.md) · [在 MATLAB 中复现](../../matlab/README.md#measured)
