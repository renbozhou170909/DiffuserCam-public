[English](hardware.en.md) · **简体中文**

# 用 ESP32-CAM 搭建无透镜相机

[项目首页](../README.zh-CN.md) · [MATLAB 复现](../matlab/README.md) · [采集工具](../tools/README.md) · [Rect45 实测结果](../examples/rect45/README.md)

这套装置用双面胶扩散片将一个亮点编码成一片有纹理的光斑。先在屏幕中心显示一个小亮点，测得点扩散函数（PSF），再在同一平面显示字母 E，利用标定结果重建图案。**从标定到拍摄 E，只改变屏幕内容，保持相机、掩膜和屏幕的位置不变。**

<p align="center">
  <img src="./images/setup.jpg" width="42%" alt="暗环境中相机正对显示字母 E 的屏幕">
  <img src="./images/mount.jpg" width="23.6%" alt="固定在支架上的相机">
  <img src="./images/camera-board.png" width="30.3%" alt="ESP32-CAM 特写，可见 OV2640 镜筒前端的双面胶扩散片和供电接线">
</p>

只想复算原实验时，直接使用 [033 点源与 073 场景](../data/09_Rect45/README.md)。以下步骤面向自行搭建和采集。

## 1　装配与对准

![点光源标定光路。显示屏亮点发出的光经过矩形光阑和双面胶扩散片，到达 ESP32-CAM 上的 OV2640 传感器](./images/optical-path.svg)

图中将矩形光阑和扩散片分开绘制，便于观察光路。实物中，构成光阑的电工胶带直接贴在扩散片上。

| 部件 | 装配要点 |
|---|---|
| ESP32-CAM 与 OV2640 | 使用经典 AI Thinker 引脚配置。断电后取出镜片，保留镜筒、传感器和排线，避免碰触感光面 |
| 双面胶扩散片与矩形光阑 | 将一层透明双面胶平整地贴在镜筒口，避免接触感光面。用电工胶带在朝向屏幕的一面围出矩形开口 |
| 显示屏与支架 | 屏幕正对相机，固定亮度和物距，关闭自动调光，减少环境反射。备好小亮点、[E 靶图](../matlab/assets/waller_simulation/groundtruth/e_target.png)和全黑画面 |
| XIAO ESP32-S3、USB 数据线与相机电源 | XIAO 作 USB 串口桥。相机独立供电，按所用板卡的电源规格接线，两板共地 |

Rect45 归档未记录开口尺寸、胶层厚度、扩散片到传感器的距离及物距。记录实际尺寸、胶带类型和屏幕上的亮点大小。试拍时先确认光斑纹理清晰、亮部未出现大片饱和。调整过光阑或更换过胶带后应重新标定。

## 2　连接串口桥与检查固件

断电接线。下表对应[串口桥源码](../firmware/XIAO_UART_Bridge/XIAO_UART_Bridge.ino)和 [Seeed 官方引脚表](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/)，使用 115200 波特、8N1。

| XIAO ESP32-S3 | ESP32-CAM | 方向 |
|---|---|---|
| D7 / GPIO44，RX | U0T | 相机 → 电脑 |
| D6 / GPIO43，TX | U0R | 电脑 → 相机 |
| GND | GND | 共地 |

在仓库根目录打开 PowerShell，按[工具指南](../tools/README.md#environment)配置 Python 3.11 并激活虚拟环境。后续采集在同一窗口中运行。两块板已装好固件时，可直接进入串口自检。

<details>
<summary>首次配置固件时展开</summary>

参考环境使用 Arduino ESP32 内核 3.3.12。配置 Arduino CLI 后，下面两条命令分别编译两个目标、对照项目内驱动，均不会写入设备。

```powershell
& .\tools\build_firmware.ps1 -Target all
python -B tools/prepare_driver.py
```

1. 在 Arduino IDE 中为 XIAO ESP32-S3 选择 Hardware CDC + JTAG 并启用 USB CDC On Boot，向 XIAO 写入串口桥程序。启动时可用串口监视器确认 `[READY]`，随后关闭监视器，释放端口。
2. 相机运行 [Raw8Probe](firmware.md)。项目的[应用更新工具](../tools/program_camera.py)仅适用于已核对身份、现有 4 MiB Flash 布局与项目[分区表](../firmware/Raw8Probe/partitions.csv)相同的相机。它保留原引导和分区，仅更新应用。空白板或不同分区的板须按对应板型单独配置引导和分区，遇到校验失败应停止。
3. 桥没有接相机的 DTR/RTS 自动复位线。应用更新后解除相机 IO0 与 GND 的下载连接，重新上电进入正常运行模式。两套固件分别用于各自板卡。

</details>

先核实**相机主控**的 MAC。当前[身份检查](../tools/camera_identity.py)针对 `ESP32-D0WDQ6-V3`。串口号取 XIAO 在电脑上枚举出的端口，MAC 填相机地址。归档代号 `camera-01` 仅用于离线复算。

```powershell
python -m serial.tools.list_ports -v
$port = Read-Host 'XIAO serial port'
$env:DIFFUSERCAM_CAMERA_MAC = Read-Host 'Verified ESP32-CAM MAC'
python -B tools/capture.py --port $port --mode info --label device
```

确认返回 `success: true` 后继续。若无法识别，先检查串口占用、收发交叉、共地和相机启动模式。

## 3　验证像素排列

Rect45 使用曝光码 **45**、增益索引 **0**。两者均为驱动参数，不能直接换算为毫秒和 dB。可用这组值试拍，按实际亮度调整后固定。下例为每种状态采两帧。每帧传输约 46 秒，采集完成前保持画面稳定。

```powershell
$batch = 'data/inbox/demo01'
$code = 45
function Save-DiffuserCamPair([string]$label) {
    $out = Join-Path $batch $label
    python -B tools/capture.py --port $port --mode raw --frames 2 --exposure-code $code --gain-index 0 --label $label --out $out
    if ($LASTEXITCODE -ne 0) { throw "Capture failed for $label" }
    python -B tools/check_data.py --folder $out
    if ($LASTEXITCODE -ne 0) { throw "RAW check failed for $label" }
}
```

**逐行采集，切换好画面后再运行对应的一行。** 重做实验时更换 `demo01`，已有输出目录不会被覆盖。

```powershell
Save-DiffuserCamPair red       # 红色满屏
Save-DiffuserCamPair green     # 绿色满屏
Save-DiffuserCamPair blue      # 蓝色满屏
Save-DiffuserCamPair dark      # 完全遮光，采传感器暗场
```

在同一会话中运行像素排列核验。若亮度不足或颜色靶饱和，调整亮度或曝光后重采整组。

```powershell
$proof = "$batch/bggr.json"
python -B tools/verify_bayer.py --red "$batch/red" --green "$batch/green" --blue "$batch/blue" --dark "$batch/dark" --out $proof
```

仅当输出为 `verified: true`、`candidate: BGGR` 时沿用下面的 G1 读法。切换窗口、镜像或翻转后重新验证。每帧 RAW8 有 800 列、640 行，共 512000 字节。在 MATLAB 中取 `raw(1:2:end,2:2:end)` 得到 320 行、400 列的 G1。

## 4　采集配对的 PSF 和 E

恢复正常通光。点源用黑底中心小亮点近似，尽量缩小亮点并保留可测信号。按下表逐行运行，拍黑屏时保持屏幕背光及环境照明不变。

| 当前屏幕 | 在 PowerShell 中执行 | 用途 |
|---|---|---|
| 黑底中心亮点 | `Save-DiffuserCamPair point` | 标定帧 |
| 全黑 | `Save-DiffuserCamPair point_bg` | 标定背景 |
| 黑底白色 E | `Save-DiffuserCamPair scene` | 实测帧 |
| 全黑 | `Save-DiffuserCamPair scene_bg` | 场景背景 |

查看点源直方图和场景检查报告。每个批次应有两份完整的 RAW 与同名 JSON，`session.json` 中 `success` 应为真。检查曝光回读、异常行、接收错误和 255 饱和像素。显示预览经过拉伸，定量计算使用 RAW。

```powershell
$env:DIFFUSERCAM_BAYER_REPORT = (Resolve-Path -LiteralPath $proof).Path
python -B tools/psf_pilot.py "$batch/point/frame_0000.json" --out "$batch/pilot"
python -B tools/analyze_raw8.py "$batch/scene" --out "$batch/quality.json"
```

<a name="new-captures"></a>

## 5　把新数据交给 MATLAB

**历史 Rect45 的 033 和 073 无匹配背景，原实验保留偏置。** 复算历史结果请按 [MATLAB 指南中的实测步骤](../matlab/README.md#measured)操作。以下示例只针对上一步的新数据，分别减去配套的黑屏均值。完全遮光的暗场用于像素排列验证，不再重复扣除。

将 MATLAB 当前文件夹设为仓库根目录。若采集时更改了 `demo01`，请在下方代码中填入同一批次名。示例沿用 Rect45 的扩展网格，使用[统一求解器](../matlab/reconstruct_lensless.m)，不改动原实验清单。

```matlab
addpath('matlab')
batch = fullfile('data', 'inbox', 'demo01');
geo = struct('format','BGGR RAW8','height',640,'width',800,'row_stride_bytes',800);
labels = {'point','point_bg','scene','scene_bg'};
avg = cell(1,4);
for k = 1:4
    folder = fullfile(batch, labels{k});
    frames = zeros(320,400,2);
    for j = 1:2
        name = sprintf('frame_%04d.json', j-1);
        meta = jsondecode(fileread(fullfile(folder,name)));
        frames(:,:,j) = read_raw8_g1(fullfile(folder,meta.raw_file),geo,meta.sha256);
    end
    avg{k} = mean(frames,3);
end
h = max(avg{1} - avg{2}, 0);
assert(sum(h(:)) > 0, 'Check the point and its background.')
h = h / sum(h(:));
y = avg{3} - avg{4};
gridSpec = struct('objectSize',[640 800],'fftSize',[960 1200],'cropStart',[321 401]);
fit = reconstruct_lensless(h, y, 1e-8, 5000, gridSpec);
disp([fit.converged, fit.relativeGradientMapping, fit.relativePrimalDualGap])
imagesc(fit.coefficient(161:480,201:600))
axis image off
colormap gray
```

这里将扣背景后 PSF 的负值置零再归一化，场景保留有符号读数。图像显示重建中心区域。若 `fit.converged` 为假，当前图像只是迭代中间结果。若已收敛但字形仍失真，先核对背景配对、亮部饱和及掩膜位移，再检查视场边缘的 PSF 是否近似中心 PSF 的平移。

新批次的串口记录、设备标识及本机路径留在 `data/inbox/`。公开数据前请单独检查并匿名化，参见[数据核验说明](../index/核验.md)。

[返回项目首页](../README.zh-CN.md) · [复现四项实验](../matlab/README.md#reproduce) · [核对结果](../matlab/README.md#results)
