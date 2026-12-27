[English](README.en.md) · **简体中文**

# 11_V3 · 第三版编码元件

[返回工程总览](../../README.zh-CN.md) · [实测数据索引](../../docs/data.md) · [全部配对清单](../../index/光路与配对清单.csv)

码 20 的三帧点源、三帧遮挡背景，全程 float64。v3、v3b、v3c 图案各用两帧均值减去本组两帧背景均值。v3b 和 v3c 跨曝光用核。

本组 4 张精选，目录内有 1 份 G1 核、9 帧背景和 5 帧额外计算输入。跨组引用直接指向原件。

| 编号 | 精选 RAW | 曝光码 | 使用的 PSF | 本帧背景组 | 状态 |
|---|---|---:|---|---|---|
| 035 | [v3 点源](point/035_PSF_v3_e020.raw) | 20 | [V3](psf/V3_G1_sum1.npy) | V3cal | 标定 |
| 091 | [测试图案 v3](shape/091_pattern_v3_e020.raw) | 20 | [V3](psf/V3_G1_sum1.npy) | V3_scene | 同组标定与同档背景 |
| 092 | [测试图案 v3b](shape/092_pattern_v3b_e010.raw) | 10 | [V3](psf/V3_G1_sum1.npy) | V3b_scene | 跨曝光复用 |
| 093 | [测试图案 v3c](shape/093_pattern_v3c_e060.raw) | 60 | [V3](psf/V3_G1_sum1.npy) | V3c_scene | 跨曝光复用 |

## 配对说明

- 035　标定点源 655–657，遮挡背景 658–660。
- 091　两帧图案均值减本组两帧背景均值。同档核。
- 092　两帧图案均值减本组两帧背景均值。沿用码 20 核，精选帧有 2 个满值像素。
- 093　两帧图案均值减本组两帧背景均值。沿用码 20 核。回读码 60，纠正旧报告的 10。

## PSF 来源

点源列按计算顺序列出相机帧号。signed 保留有符号 DN，sum1 按代数和归一化，uncorrected_sum1 未扣背景。

| 核 | 点源帧号 | 标定背景 | 数值形式 |
|---|---|---|---|
| [V3](psf/V3_G1_sum1.npy) | [#655](calibration/V3_e020_f655.raw)、[#656](point/035_PSF_v3_e020.raw)、[#657](calibration/V3_e020_f657.raw) | V3cal | sum1 |

## 背景原帧

相机帧号只在所在批次内有效。下列链接指向未修改像素的 RAW8。

| 背景组 | 内容 | 曝光码 | 相机帧号 |
|---|---|---:|---|
| V3_scene | V3 图案专用背景 | 20 | [#663](background/scene/V3_scene_e020_f663.raw)、[#664](background/scene/V3_scene_e020_f664.raw) |
| V3b_scene | V3b 图案专用背景 | 10 | [#5](background/scene/V3b_scene_e010_f005.raw)、[#6](background/scene/V3b_scene_e010_f006.raw) |
| V3c_scene | V3c 图案专用背景 | 60 | [#15](background/scene/V3c_scene_e060_f015.raw)、[#16](background/scene/V3c_scene_e060_f016.raw) |
| V3cal | v3 遮挡标定背景 | 20 | [#658](background/psf/V3cal_e020_f658.raw)、[#659](background/psf/V3cal_e020_f659.raw)、[#660](background/psf/V3cal_e020_f660.raw) |

091 的第二帧为 [#662](companion/pair_091_e020_f662.raw)，仅用于原测量均值。

092 的第二帧为 [#4](companion/pair_092_e010_f004.raw)，仅用于原测量均值。

093 的第二帧为 [#14](companion/pair_093_e060_f014.raw)，仅用于原测量均值。
