[English](data.en.md) · **简体中文**

# 实测数据与标定索引

[项目首页](../README.zh-CN.md) · [实测 E 示例](../examples/rect45/README.md) · [MATLAB 复现](../matlab/README.md) · [搭建与采集](hardware.md)

保留 94 张精选实测图，含 35 张点源、39 张字母、20 张测试形状。编号 001–094 为固定索引。另有 72 帧背景、23 帧标定点源和 4 帧参与原测量均值的图案。193 份 RAW8 均有同名 JSON，像素内容无重复。每帧 800 × 640，BGGR，512000 字节。曝光码为寄存器读回值，未换算为秒。

复现实测 E 时，先看 [Rect45](../data/09_Rect45/README.md) 的点源 033 和场景 073。在[光路与配对清单](../index/光路与配对清单.csv)中按编号查本帧背景、PSF、标定背景与原始点源。各组 README 直接链接到对应文件。跨组共用的核和背景各存一份，清单以工程根目录为基准。逐帧参数与校验值见[精选帧索引](../index/frames.csv)和[辅助帧索引](../index/references.csv)。

[数据说明](../index/核验.md) 记录匿名化原则和配对限制。[采集指南](../tools/README.md) 介绍实机配置和编译。公开帧使用设备代号 camera-01，已移除主机时间、端口和本地路径，保留曝光、增益、设备相对计时和原始像素。共用的校准文件只保存一份。编号 088 缺少已确认的核，查阅清单时请注意各批次的适用条件。

## 光路与采集批次

| 数据目录 | 光路或批次 | 精选编号 | 精选帧 | G1 核 | 背景帧 | 其他输入 |
|---|---|---|---:|---:|---:|---:|
| [01_Z400](../data/01_Z400/README.md) | 400 mm 小孔点源 | 001 | 1 | 1 | 10 | 9 |
| [02_Cross60](../data/02_Cross60/README.md) | 400 mm 横移点源 | 002–004 | 3 | 2 | 6 | 8 |
| [03_Tablet](../data/03_Tablet/README.md) | 平板 L 与测试靶 | 036–039、075–087 | 17 | 0 | 5 | 0 |
| [04_A2_unmatched](../data/04_A2_unmatched/README.md) | 新版 8 单帧 | 088 | 1 | 0 | 0 | 0 |
| [05_E27](../data/05_E27/README.md) | 27 点 E 回放 | 040–066 | 27 | 0 | 0 | 0 |
| [06_PSF27](../data/06_PSF27/README.md) | 新点源 27 点与数字 8 | 005–031、089 | 28 | 27 | 27 | 0 |
| [07_P14](../data/07_P14/README.md) | P14 手机闪光灯 | 032、067–072 | 7 | 1 | 9 | 2 |
| [08_House](../data/08_House/README.md) | 房形单帧（推定） | 090 | 1 | 0 | 0 | 0 |
| [09_Rect45](../data/09_Rect45/README.md) | 扩散片前矩形光阑 | 033、073 | 2 | 1 | 0 | 0 |
| [10_RectV4](../data/10_RectV4/README.md) | 矩形光阑 v4 | 034、074 | 2 | 1 | 4 | 2 |
| [11_V3](../data/11_V3/README.md) | 第三版编码元件 | 035、091–093 | 4 | 1 | 9 | 5 |
| [12_V3d_shift](../data/12_V3d_shift/README.md) | v3d 位置调整后 | 094 | 1 | 0 | 2 | 1 |
| 合计 | | | 94 | 34 | 72 | 27 |

表中数量按实体所在目录计算。某组核或背景数为 0 时，请查逐帧说明，可能是跨组引用，也可能是原实验未采集。12 组按光路和需要分开处理的批次划分，不代表验证了 12 套独立光学系统。

## 离线复核数据

在 Python 3.11 虚拟环境中，从仓库根目录运行以下命令。Windows 环境配置见[工具指南](../tools/README.md#environment)。安装依赖后可离线复核。

```sh
python -m pip install -r tools/requirements.txt
python -B tools/check_data.py
python -B tools/optics.py 073
python -B tests/check_matlab_bundle.py
python -B tests/replay_wire.py
```

`073` 是本文示例的 Rect45。相邻的 `074` 属于另一组带背景的 RectV4，不能互换。

## 仓库层次

自采数据适用 [CC BY 4.0](../licenses/CC-BY-4.0.txt)，项目自编代码适用 [Apache-2.0](../LICENSE)。具体署名和例外见[许可范围](../LICENSE-SCOPE.zh-CN.md)。

~~~text
DiffuserCam-public/
├─ README.md                    项目入口和重建示例
├─ LICENSE                      原创代码的 Apache-2.0 许可
├─ LICENSE-SCOPE.md             英文许可范围
├─ LICENSE-SCOPE.zh-CN.md       授权范围、例外和署名
├─ matlab/                      成像模型、FFT 反演、实验入口、输入清单与 E 靶图
├─ docs/                        搭建教程、数据索引与项目图片
├─ examples/                    仿真与实测示例、参考指标和复核记录
├─ data/                        12 组实测数据，inbox/ 在首次采集时自动创建
│  └─ 各组按需包含
│     ├─ README.md              逐帧说明和跨组引用
│     ├─ point/ letter/ shape/  精选点源、字母、形状
│     ├─ psf/                   G1 核，320 × 400，float64 NPY
│     ├─ background/psf/        标定背景 52 帧
│     ├─ background/scene/      场景专用背景 20 帧
│     ├─ calibration/           补足标定均值所需的点源 23 帧
│     └─ companion/             v3 系列均值所需的第二帧 4 张
├─ index/
│  ├─ 光路与配对清单.csv         按 001–094 查询全部配对
│  ├─ frames.csv                精选帧参数、来源与校验值
│  ├─ references.csv            99 张辅助帧的参数、来源与校验值
│  ├─ optics.json               PSF、背景、测量及复算依据
│  ├─ path_map.json             匿名来源编号到实测文件的映射
│  ├─ verification.json         离线校验结果
│  └─ 核验.md                   筛选和复算方法
├─ firmware/
│  ├─ Raw8Probe/src/rawcam/     本地 ESP32 RAW8 相机驱动，主程序在 Raw8Probe/
│  ├─ XIAO_UART_Bridge/         USB 串口桥固件
│  └─ legacy/nano_led/          早期光源控制
├─ tools/                       采集、编译、驱动对照、质量分析、PSF 处理和配对查询
├─ licenses/                    CC-BY-4.0.txt 与 OpenMV-MIT.txt
├─ reference/                   esp32-camera 与 esp-video-components 驱动参考源码
├─ evidence/                    BGGR 验证配置、RAW8 补丁、局部驱动和编译源文件清单
├─ tests/                       实测配对、MATLAB 输入包、相机身份和串口回放测试
├─ runs/                        本地产物，按需创建
└─ backup/                      实机备份，按需创建
~~~

本地生成的固件、串口记录、新采集和设备备份均默认忽略。分发时请使用已审核的 Git 文件集，避免直接打包工作目录。

## 配对限制

- 004 是横移留出测试，使用 h0 与 h1 做对照。035 及以前的其余 34 张点源各对应一份 PSF。001、002、003、032、034、035 只是各标定组中的一帧，复算须使用全部指定帧。
- 036–039、075–087 沿用第 02 组的双核。037 配同场 B3，038、039、075–087 使用较早的 B1–B5 黑屏均值。085–087 的目标曝光码为 120、240、320，旧参考均为 60，未经缩放。
- 040–066 的 E 只按当时回放记录引用旧核和旧背景。059–066 对应 P20–P27，有熄屏疑点，仅作低信号对照。005–031 是另一批的逐点标定。089 的三平面方案用 P09、P10、P27，场景背景借用 P27，第 83 帧。
- **033、073、088、090 均无本帧背景。** 033 与 073 按原实验不扣背景。088 未找到配套 PSF，只保留原始观测。090 复用 P14 核，采集时保留环境光。
- 091–094 的原计算分别用两帧图案均值减两帧同档背景均值。093、094 以传感器读回的 60、80 为准，旧报告误写 10。094 调整过位置，沿用 v3 旧核的有效性待复核。

## G1 提取与 PSF 归一化

G1 为 RAW8 的偶数行、奇数列，从 0 计数。30 份核保留有符号 DN，另 4 份按代数和归一化，其中 Rect45 未扣背景。两套三帧标定 Flash14、RectV4 先用 float32 求均值并相减，转 float64 后归一化，其余按 float64 计算。保留原始 Bayer 数据，可提取其他通道。配对状态描述历史处理方式，数值相符不能证明光路仍然适配。
