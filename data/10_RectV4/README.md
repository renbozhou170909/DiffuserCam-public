[English](README.en.md) · **简体中文**

# 10_RectV4 · 矩形光阑 v4

[返回工程总览](../../README.zh-CN.md) · [实测数据索引](../../docs/data.md) · [全部配对清单](../../index/光路与配对清单.csv)

矩形光阑第 4 次改尺寸，曝光码 60。平板 E 物距约 160 mm，采集后补拍专用黑屏。另有三帧遮挡背景仅供标定。

本组 2 张精选，目录内有 1 份 G1 核、4 帧背景和 2 帧额外计算输入。跨组引用直接指向原件。

| 编号 | 精选 RAW | 曝光码 | 使用的 PSF | 本帧背景组 | 状态 |
|---|---|---:|---|---|---|
| 034 | [矩形光阑 v4 点源](point/034_rect_v4_e060.raw) | 60 | [RectV4](psf/RectV4_G1_sum1.npy) | V4cal | 标定 |
| 074 | [平板 E · 约 160 mm](letter/074_E_tablet_160mm_e060.raw) | 60 | [RectV4](psf/RectV4_G1_sum1.npy) | V4E | 同组标定与同档背景 |

## 配对说明

- 034　标定点源 7–9，遮挡背景 10–12。
- 074　第 13 帧平板 E 单独扣第 14 帧黑屏，约 160 mm。

## PSF 来源

点源列按计算顺序列出相机帧号。signed 保留有符号 DN，sum1 按代数和归一化，uncorrected_sum1 未扣背景。

| 核 | 点源帧号 | 标定背景 | 数值形式 |
|---|---|---|---|
| [RectV4](psf/RectV4_G1_sum1.npy) | [#7](calibration/RectV4_e060_f007.raw)、[#8](point/034_rect_v4_e060.raw)、[#9](calibration/RectV4_e060_f009.raw) | V4cal | sum1 |

## 背景原帧

相机帧号只在所在批次内有效。下列链接指向未修改像素的 RAW8。

| 背景组 | 内容 | 曝光码 | 相机帧号 |
|---|---|---:|---|
| V4E | 约 160 mm 平板 E 黑屏 | 60 | [#14](background/scene/V4E_e060_f014.raw) |
| V4cal | v4 遮挡标定背景 | 60 | [#10](background/psf/V4cal_e060_f010.raw)、[#11](background/psf/V4cal_e060_f011.raw)、[#12](background/psf/V4cal_e060_f012.raw) |
