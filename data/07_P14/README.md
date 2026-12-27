[English](README.en.md) · **简体中文**

# 07_P14 · P14 手机闪光灯

[返回工程总览](../../README.zh-CN.md) · [实测数据索引](../../docs/data.md) · [全部配对清单](../../index/光路与配对清单.csv)

P14 手机闪光灯，曝光码 60 标定。三帧点源和三帧背景分别以 float32 求均值再相减。E 曝光梯度各有一张同档平板黑屏，码 60 的黑屏最后采集。

本组 7 张精选，目录内有 1 份 G1 核、9 帧背景和 2 帧额外计算输入。跨组引用直接指向原件。

| 编号 | 精选 RAW | 曝光码 | 使用的 PSF | 本帧背景组 | 状态 |
|---|---|---:|---|---|---|
| 032 | [P14 闪光灯点源](point/032_P14_flash_e060.raw) | 60 | [Flash14](psf/Flash14_G1_sum1.npy) | Flash3 | 标定 |
| 067 | [字母 E · P14](letter/067_E_P14_e030.raw) | 30 | [Flash14](psf/Flash14_G1_sum1.npy) | E030 | 同组标定与同档背景 |
| 068 | [字母 E · P14](letter/068_E_P14_e040.raw) | 40 | [Flash14](psf/Flash14_G1_sum1.npy) | E040 | 同组标定与同档背景 |
| 069 | [字母 E · P14](letter/069_E_P14_e045.raw) | 45 | [Flash14](psf/Flash14_G1_sum1.npy) | E045 | 同组标定与同档背景 |
| 070 | [字母 E · P14](letter/070_E_P14_e060.raw) | 60 | [Flash14](psf/Flash14_G1_sum1.npy) | E060 | 同组标定与同档背景 |
| 071 | [字母 E · P14](letter/071_E_P14_e090.raw) | 90 | [Flash14](psf/Flash14_G1_sum1.npy) | E090 | 同组标定与同档背景 |
| 072 | [字母 E · P14](letter/072_E_P14_e120.raw) | 120 | [Flash14](psf/Flash14_G1_sum1.npy) | E120 | 同组标定与同档背景 |

## 配对说明

- 032　三帧手机闪光灯点源和三帧标定背景。
- 067–072　按 30、40、45、60、90、120 的曝光码顺序，分别对应相机帧号 24、25、26、29、27、28 的黑屏。

## PSF 来源

点源列按计算顺序列出相机帧号。signed 保留有符号 DN，sum1 按代数和归一化，uncorrected_sum1 未扣背景。

| 核 | 点源帧号 | 标定背景 | 数值形式 |
|---|---|---|---|
| [Flash14](psf/Flash14_G1_sum1.npy) | [#11](calibration/Flash14_e060_f011.raw)、[#12](point/032_P14_flash_e060.raw)、[#13](calibration/Flash14_e060_f013.raw) | Flash3 | sum1 |

## 背景原帧

相机帧号只在所在批次内有效。下列链接指向未修改像素的 RAW8。

| 背景组 | 内容 | 曝光码 | 相机帧号 |
|---|---|---:|---|
| E030 | P14 平板 E 码 30 黑屏 | 30 | [#24](background/scene/E030_e030_f024.raw) |
| E040 | P14 平板 E 码 40 黑屏 | 40 | [#25](background/scene/E040_e040_f025.raw) |
| E045 | P14 平板 E 码 45 黑屏 | 45 | [#26](background/scene/E045_e045_f026.raw) |
| E060 | P14 平板 E 码 60 黑屏 | 60 | [#29](background/scene/E060_e060_f029.raw) |
| E090 | P14 平板 E 码 90 黑屏 | 90 | [#27](background/scene/E090_e090_f027.raw) |
| E120 | P14 平板 E 码 120 黑屏 | 120 | [#28](background/scene/E120_e120_f028.raw) |
| Flash3 | P14 标定背景 B01–B03 | 60 | [#14](background/psf/Flash3_e060_f014.raw)、[#15](background/psf/Flash3_e060_f015.raw)、[#16](background/psf/Flash3_e060_f016.raw) |
