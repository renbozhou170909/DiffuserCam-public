[English](README.en.md) · **简体中文**

# 03_Tablet · 平板 L 与测试靶

[返回工程总览](../../README.zh-CN.md) · [实测数据索引](../../docs/data.md) · [全部配对清单](../../index/光路与配对清单.csv)

断电重启后与后续平板测试。历史重建使用 02_Cross60 的 h1 与 h0。受控实验的 B1–B5 是亮屏显示黑图，不是传感器暗场。旧 PSF 的距离不能当作平板物距。

本组 17 张精选，目录内有 0 份 G1 核、5 帧背景和 0 帧额外计算输入。跨组引用直接指向原件。

| 编号 | 精选 RAW | 曝光码 | 使用的 PSF | 本帧背景组 | 状态 |
|---|---|---:|---|---|---|
| 036 | [平板 L](letter/036_L_tablet_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | Cross6 | 历史复用 |
| 037 | [受控 L](letter/037_L_controlled_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | TabletB3 | 旧核配同场背景 |
| 038 | [自然白 L](letter/038_L_natural_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | 历史复用 |
| 039 | [镜像 L](letter/039_L_mirrored_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | 历史复用 |
| 075 | [测试图 A](shape/075_shape_A_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | 历史复用 |
| 076 | [测试图 B](shape/076_shape_B_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | 历史复用 |
| 077 | [测试图 C](shape/077_shape_C_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | 历史复用 |
| 078 | [测试图 A1](shape/078_shape_A1_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | 历史复用 |
| 079 | [测试图 A2](shape/079_shape_A2_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | 历史复用 |
| 080 | [测试图 B1](shape/080_shape_B1_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | 历史复用 |
| 081 | [测试图 B2](shape/081_shape_B2_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | 历史复用 |
| 082 | [测试图 B3](shape/082_shape_B3_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | 历史复用 |
| 083 | [测试图 C1](shape/083_shape_C1_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | 历史复用 |
| 084 | [测试图 C2](shape/084_shape_C2_e060.raw) | 60 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | 历史复用 |
| 085 | [测试图 A1](shape/085_shape_A1_e120.raw) | 120 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | 曝光失配 |
| 086 | [测试图 A2](shape/086_shape_A2_e240.raw) | 240 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | 曝光失配 |
| 087 | [测试图 A2](shape/087_shape_A2_e320.raw) | 320 | [h1](../02_Cross60/psf/h1_G1_signed.npy)、[h0](../02_Cross60/psf/h0_G1_signed.npy) | Tablet5 | 曝光失配 |

## 配对说明

- 036　断电后 L，采用旧核与旧背景，非同场。
- 037　L3 配第 7 帧 B3。旧 Cross6 仅作历史对照，五张黑屏均值另用于后续批次。
- 038–039、075–084　沿用 h1、h0 及 历史平板 B1–B5 的平均黑屏。非同期。
- 085　实际曝光码 120。历史 PSF 与黑屏均为码 60，原计算未缩放。
- 086　实际曝光码 240。历史 PSF 与黑屏均为码 60，原计算未缩放。
- 087　实际曝光码 320。历史 PSF 与黑屏均为码 60，原计算未缩放。

## PSF 来源

点源列按计算顺序列出相机帧号。signed 保留有符号 DN，sum1 按代数和归一化，uncorrected_sum1 未扣背景。

| 核 | 点源帧号 | 标定背景 | 数值形式 |
|---|---|---|---|
| [h1](../02_Cross60/psf/h1_G1_signed.npy) | [#34](../02_Cross60/calibration/h1_e060_f034.raw)、[#35](../02_Cross60/calibration/h1_e060_f035.raw)、[#36](../02_Cross60/calibration/h1_e060_f036.raw)、[#37](../02_Cross60/point/003_cross_P1_minus20_e060.raw)、[#38](../02_Cross60/calibration/h1_e060_f038.raw) | Cross6 | signed |
| [h0](../02_Cross60/psf/h0_G1_signed.npy) | [#13](../02_Cross60/calibration/h0_e060_f013.raw)、[#14](../02_Cross60/calibration/h0_e060_f014.raw)、[#15](../02_Cross60/point/002_cross_P0_e060.raw)、[#16](../02_Cross60/calibration/h0_e060_f016.raw)、[#17](../02_Cross60/calibration/h0_e060_f017.raw) | Cross6 | signed |

## 背景原帧

相机帧号只在所在批次内有效。下列链接指向未修改像素的 RAW8。

| 背景组 | 内容 | 曝光码 | 相机帧号 |
|---|---|---:|---|
| Cross6 | 横移前后各 3 帧 | 60 | [#10](../02_Cross60/background/psf/Cross_before_e060_f010.raw)、[#11](../02_Cross60/background/psf/Cross_before_e060_f011.raw)、[#12](../02_Cross60/background/psf/Cross_before_e060_f012.raw)、[#47](../02_Cross60/background/psf/Cross_after_e060_f047.raw)、[#48](../02_Cross60/background/psf/Cross_after_e060_f048.raw)、[#49](../02_Cross60/background/psf/Cross_after_e060_f049.raw) |
| Tablet5 | 平板亮屏显示黑图，B1–B5 | 60 | [#3](background/scene/Tablet_B1_e060_f003.raw)、[#5](background/scene/Tablet_B2_e060_f005.raw)、[#7](background/scene/Tablet_B3_e060_f007.raw)、[#9](background/scene/Tablet_B4_e060_f009.raw)、[#11](background/scene/Tablet_B5_e060_f011.raw) |
| TabletB3 | L3 紧随的 B3 黑屏 | 60 | [#7](background/scene/Tablet_B3_e060_f007.raw) |
