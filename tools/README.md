[English](README.en.md) · **简体中文**

# 采集与复核 RAW8 帧

[项目首页](../README.zh-CN.md) · [硬件搭建](../docs/hardware.md) · [相机固件](../docs/firmware.md) · [实测数据](../docs/data.md) · [MATLAB 复现](../matlab/README.md)

<a name="environment"></a>

## 配置 Python 3.11

在仓库根目录打开 PowerShell，使用已更新的 Python 3.11 和独立虚拟环境安装[采集工具依赖](requirements.txt)。本机直接运行 MATLAB 实验无需 Python。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r tools/requirements.txt
python -m pip check
```

后续命令在同一窗口运行。新开窗口时重新激活环境即可。若无法激活，可将每条命令中的 `python` 换成 `.\.venv\Scripts\python.exe`。[Python 3.9 已结束维护](https://peps.python.org/pep-0596/)，[旧版依赖清单](requirements-legacy-py39.txt)仅供对照历史环境。

## 离线检查

```powershell
python -B tools/check_data.py
python -B tests/replay_wire.py
python -B tools/psf_pilot.py data/06_PSF27/point/005_PSF_P01_e060.json --out runs/P01
```

三项检查均无需连接串口或相机。

1. [数据核验](check_data.py)核对帧清单、双端 CRC、文件散列和点位，复算 34 份点扩散函数（PSF）与 59 份 G1 测量值。
2. [串口回放](../tests/replay_wire.py)使用 P01 原始负载组装本地传输包，测试接收逻辑。
3. [点源检查](psf_pilot.py)查看 P01 的 G1、G2 两个绿色子平面。重复执行请换新输出目录。

## 查找配套文件

~~~powershell
python -B tools/optics.py 074
~~~

向 [optics.py](optics.py) 输入 `001–094` 的任意编号，返回相对于工程根目录的路径。结果中 `frame.background` 是该编号使用的背景组，`psfs` 中每项的 `background` 用于生成对应 PSF。两个字段各自独立。遇到 `null` 请保留原实验的空缺。

编号 `089` 的 `frame.psf` 列出三平面方案，`frame.dictionary` 提供全部点位。可查阅[光路与配对清单](../index/光路与配对清单.csv)，或按 [frames.csv](../index/frames.csv) 的 `category` 列筛选。配对条件见[数据核验说明](../index/核验.md)。

在 Python 中调用时将 `tools` 加入模块搜索路径。以下例子读取 `074` 的测量和 RectV4 参考核，返回两个 320 × 400 的数组。

~~~python
import sys
sys.path.insert(0, "tools")
from optics import catalogue, measurement, rebuild
catalog = catalogue()
y = measurement(catalog, 74)
h = rebuild(catalog, "RectV4")
~~~

`measurement` 仅对有原测量记录的 59 张开放。`091–094` 按原记录连同附帧一起求均值，再减去配套背景。`073` 和 `090` 保留原始 G1，不扣背景。`rebuild` 以原始点源和标定背景复算核，保留原记录的数值精度和归一化方式。

## 直接连接电脑采集

相机使用经典 AI Thinker 引脚的 ESP32-CAM 与 OV2640。XIAO ESP32-S3 作为 USB 串口桥，D7/GPIO44 接相机 U0T，D6/GPIO43 接相机 U0R，双方共地，相机独立供电。串口为 115200 8N1。详见[装配与接线](../docs/hardware.md)。

先用板卡资料或本机设备工具核实**相机的实际 MAC 地址**。串口号取 XIAO 在电脑上枚举出的端口，MAC 填相机地址。输入六组十六进制字节，分隔符统一使用冒号或短横线。未设置有效地址或身份不符时，采集和烧录脚本会中止。`camera-01` 仅用于离线数据，不能授权实机操作。离线检查无需设备环境变量。

```powershell
python -m serial.tools.list_ports -v
$port = Read-Host 'XIAO serial port'
$env:DIFFUSERCAM_CAMERA_MAC = Read-Host 'Verified camera MAC'
python -B tools/capture.py --port $port --mode info --label device
```

身份检查返回 `"success": true` 后，在同一会话中继续采集。示例采用曝光码 20、增益索引 0，记录三帧点源。Rect45 的参数见[硬件搭建教程](../docs/hardware.md)。

```powershell
python -B tools/capture.py --port $port --mode raw --frames 3 --exposure-code 20 --gain-index 0 --label point_v3
```

- [capture.py](capture.py) 默认将 RAW 会话写入 `data/inbox/时间戳_标签/`，含 `session.json`、`wire.bin`、逐帧 JSON、RAW 和显示预览。每帧约 46 秒。保留现场条件、光路版本、物距、目标和背景说明。
- 采点源后固定安装、曝光码和增益，遮挡光源再用相同参数、不同标签采背景。图案也应有对应背景。传感器暗场与场景背景分开记录。
- 检查 `session.json` 和各帧元数据中的 `success`、帧数、曝光和增益回读。下方命令会提示输入刚生成的 RAW 批次目录路径。先看零值、饱和、亮度变化和异常行，再决定是否归入正式数据。精选清单仅包含当前 94 张，不随新采集自动变化。

```powershell
$batch = Read-Host 'RAW session folder under data/inbox, including path'
python -B tools/check_data.py --folder "$batch"
python -B tools/analyze_raw8.py "$batch" --out runs/quality.json
```

## 开发板和驱动

本工程验证过的 Arduino ESP32 内核版本为 3.3.12。[编译脚本](build_firmware.ps1)先查 `ARDUINO_CLI` 环境变量和 `PATH`，再查本机 Arduino IDE。下面两条只执行编译和本地驱动对照，不写入设备。

```powershell
& .\tools\build_firmware.ps1 -Target all
python -B tools/prepare_driver.py
```

相机和串口桥的产物分别写入 `build/raw8/` 和 `build/bridge/`。不要把相机固件写到桥上。[prepare_driver.py](prepare_driver.py) 在 `runs/` 下重建驱动并与编译用源码逐文件对照。

相机分区、备份和串口协议见 [Raw8Probe 说明](../docs/firmware.md)。[program_camera.py](program_camera.py) 使用本机 Arduino15 下的 esptool，可用 `ESPTOOL` 环境变量指定程序。

## 核验 Bayer 排列与处理 PSF

公开样本使用[已记录的 BGGR 配置](../evidence/bggr.json)。处理本机新拍的 PSF 时，先用 [verify_bayer.py](verify_bayer.py) 在同一块板上验证。保持控制参数一致，准备红、绿、蓝靶和匹配暗场，每种颜色至少两帧。下列目录名需替换为实际批次目录。

~~~powershell
python -B tools/verify_bayer.py --red data/inbox/red --green data/inbox/green --blue data/inbox/blue --dark data/inbox/dark --out runs/bggr.local.json
$env:DIFFUSERCAM_BAYER_REPORT = (Resolve-Path -LiteralPath runs/bggr.local.json).Path
~~~

确认输出为 `"verified": true` 和 `"candidate": "BGGR"` 后，使用当前设备新拍的点源作试采检查。[psf_capture_group.py](psf_capture_group.py) 用于分组采集，[process_psf_batch.py](process_psf_batch.py) 用于处理记录完整的批次。其他支持 `--bayer-report` 或 `--bayer-proof` 的命令应显式指定本机报告。使用 `--help` 可查看参数。

### 其他实验工具

亮度响应、光子转移曲线（PTC）和扣暗工具需要各自完整的实验输入。[analyze_stability_response.py](analyze_stability_response.py) 与 [preprocess_raw8.py](preprocess_raw8.py) 需要 `--dark40`、`--dark20`、`--dark10` 指定三个暗场目录，后者还需匹配的分析和分段记录。[ptc_analysis.py](ptc_analysis.py) 用 `--data` 指定含 `dark` 和 `flat` 的完整批次。本次整理只纳入与这 94 帧相关的标定，未纳入 PTC、平场及通用扣暗实验输入。

## 本地隐私

需要精简包时，参照 [MATLAB 打包说明](../matlab/README.md#online)。`--psf` 会将外部标定图装入完整 ZIP。运行包、外部标定文件及导出日志留在个人工作区。

采集和烧录会生成带设备标识、端口、路径和时间的记录。新采集写入 `data/inbox/`，报告通常写入 `runs/`。[.gitignore](../.gitignore) 也已排除本地烧录记录、`backup/`、`build/`、临时环境与串口记录。自定义输出时请选用这些目录，提交前检查 Git 文件列表。结束后可关闭当前 PowerShell 窗口以释放本次会话的环境变量。

[硬件搭建](../docs/hardware.md) · [用 MATLAB 重建新采集数据](../docs/hardware.md#new-captures) · [复现实测结果](../matlab/README.md#measured)
