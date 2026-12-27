[English](README.en.md) · **简体中文**

# 01_Z400 · 400 mm 小孔点源

[返回工程总览](../../README.zh-CN.md) · [实测数据索引](../../docs/data.md) · [全部配对清单](../../index/光路与配对清单.csv)

手机手电筒加小孔，距传感器约 400 mm，曝光码 80。只取标定前有效批次 5 帧和标定后 5 帧。10 张点源共同生成候选核，未推广到其他距离。

本组 1 张精选，目录内有 1 份 G1 核、10 帧背景和 9 帧额外计算输入。跨组引用直接指向原件。

| 编号 | 精选 RAW | 曝光码 | 使用的 PSF | 本帧背景组 | 状态 |
|---|---|---:|---|---|---|
| 001 | [400 mm 点源](point/001_z400_e080.raw) | 80 | [Z400](psf/Z400_G1_signed.npy) | Z10 | 标定 |

## 配对说明

- 001　10 帧点源均值减去前后 10 帧背景均值。400 mm 候选核。

## PSF 来源

点源列按计算顺序列出相机帧号。signed 保留有符号 DN，sum1 按代数和归一化，uncorrected_sum1 未扣背景。

| 核 | 点源帧号 | 标定背景 | 数值形式 |
|---|---|---|---|
| [Z400](psf/Z400_G1_signed.npy) | [#24](calibration/Z400_e080_f024.raw)、[#25](calibration/Z400_e080_f025.raw)、[#26](calibration/Z400_e080_f026.raw)、[#27](calibration/Z400_e080_f027.raw)、[#28](calibration/Z400_e080_f028.raw)、[#29](point/001_z400_e080.raw)、[#30](calibration/Z400_e080_f030.raw)、[#31](calibration/Z400_e080_f031.raw)、[#32](calibration/Z400_e080_f032.raw)、[#33](calibration/Z400_e080_f033.raw) | Z10 | signed |

## 背景原帧

相机帧号只在所在批次内有效。下列链接指向未修改像素的 RAW8。

| 背景组 | 内容 | 曝光码 | 相机帧号 |
|---|---|---:|---|
| Z10 | 前后各 5 帧，剔除无效前批 | 80 | [#19](background/psf/Z_before_e080_f019.raw)、[#20](background/psf/Z_before_e080_f020.raw)、[#21](background/psf/Z_before_e080_f021.raw)、[#22](background/psf/Z_before_e080_f022.raw)、[#23](background/psf/Z_before_e080_f023.raw)、[#34](background/psf/Z_after_e080_f034.raw)、[#35](background/psf/Z_after_e080_f035.raw)、[#36](background/psf/Z_after_e080_f036.raw)、[#37](background/psf/Z_after_e080_f037.raw)、[#38](background/psf/Z_after_e080_f038.raw) |
