[English](README.en.md) · **简体中文**

# 12_V3d_shift · v3d 位置调整后

[返回工程总览](../../README.zh-CN.md) · [实测数据索引](../../docs/data.md) · [全部配对清单](../../index/光路与配对清单.csv)

采集前调过位置。曝光码 80，图案与背景各两帧。历史计算沿用 11_V3 的码 20 核，光路匹配未验证。

本组 1 张精选，目录内有 0 份 G1 核、2 帧背景和 1 帧额外计算输入。跨组引用直接指向原件。

| 编号 | 精选 RAW | 曝光码 | 使用的 PSF | 本帧背景组 | 状态 |
|---|---|---:|---|---|---|
| 094 | [测试图案 v3d](shape/094_pattern_v3d_e080.raw) | 80 | [V3](../11_V3/psf/V3_G1_sum1.npy) | V3d_scene | 调位待复核 |

## 配对说明

- 094　两帧图案均值减本组两帧背景均值。回读码 80，纠正旧报告的 10。调位后借用 v3 核，光路待复核。

## PSF 来源

点源列按计算顺序列出相机帧号。signed 保留有符号 DN，sum1 按代数和归一化，uncorrected_sum1 未扣背景。

| 核 | 点源帧号 | 标定背景 | 数值形式 |
|---|---|---|---|
| [V3](../11_V3/psf/V3_G1_sum1.npy) | [#655](../11_V3/calibration/V3_e020_f655.raw)、[#656](../11_V3/point/035_PSF_v3_e020.raw)、[#657](../11_V3/calibration/V3_e020_f657.raw) | V3cal | sum1 |

## 背景原帧

相机帧号只在所在批次内有效。下列链接指向未修改像素的 RAW8。

| 背景组 | 内容 | 曝光码 | 相机帧号 |
|---|---|---:|---|
| V3cal | v3 遮挡标定背景 | 20 | [#658](../11_V3/background/psf/V3cal_e020_f658.raw)、[#659](../11_V3/background/psf/V3cal_e020_f659.raw)、[#660](../11_V3/background/psf/V3cal_e020_f660.raw) |
| V3d_scene | V3d 图案专用背景 | 80 | [#274](background/scene/V3d_scene_e080_f274.raw)、[#275](background/scene/V3d_scene_e080_f275.raw) |

094 的第二帧为 [#273](companion/pair_094_e080_f273.raw)，仅用于原测量均值。
