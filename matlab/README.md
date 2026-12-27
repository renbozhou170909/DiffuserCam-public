[English](README.en.md) · **简体中文**

# 用 MATLAB 复现 DiffuserCam

[项目首页](../README.zh-CN.md) · [硬件搭建](../docs/hardware.md) · [实测重建](#measured) · [仿真](#simulation) · [MATLAB Online](#online) · [四项实验](#reproduce) · [核对结果](#results)

第一次运行，建议先用仓库中的两张 RAW8 恢复字母 E。无需相机、Python 或外部标定文件。想复现全部实验，再准备一张 Waller Lab 的点扩散函数（PSF）图。

如果你已自行采集点源、场景和各自配对的黑屏背景，请按[新采集数据的重建步骤](../docs/hardware.md#new-captures)处理。

### 选择运行入口

- [`smoke_test`](smoke_test.m) 核对仓库自带输入、卷积中心和点源峰值。
- [`run_diffusercam_measured`](run_diffusercam_measured.m) 用仓库自带的两帧 RAW8 重建实测点源和 E。
- [`run_diffusercam_model`](run_diffusercam_model.m) 仿真点源和含噪 E 测量。运行前先准备 [`psf.png`](#simulation)。
- [`run_online_segment`](run_online_segment.m) 在 MathWorks MATLAB 中使用实测和仿真两组输入运行四项实验。两个收敛判据都满足后，用 [`export_online_results`](export_online_results.m) 核验并打包结果。

参考运行环境为 MATLAB Online R2026b Update 2。代码使用基础 MATLAB 函数，Windows 下校验输入需启用 JVM。下方 MATLAB 命令均在含有 `smoke_test.m` 的目录执行。使用完整仓库时，在 MATLAB 中打开仓库根目录，先执行一次 `cd matlab`。使用网页版可直接跳到[精简包说明](#online)。

<a name="measured"></a>

## 1　从两张 RAW8 恢复实测 E

先在命令窗口运行快速检查。看到 `OK: RAW 033 + 073` 和峰值坐标 `(41,51)` 即通过。此步骤不写文件。

```matlab
smoke_test
```

再启动完整实测重建。此处用 `imagesc` 直接显示测量、重建中心区域和残差，重建图按窗口内的数据范围自动拉伸。

```matlab
r = run_diffusercam_measured();
disp([r.scene.iterations, r.scene.relativeGradientMapping, r.scene.relativePrimalDualGap])

figure
tiledlayout(1,3)
nexttile
imagesc(r.scene.measurementDN,[0 60])
axis image off
title('G1 (DN)')
nexttile
imagesc(r.scene.centerCoefficient)
axis image off
title('Reconstruction')
nexttile
imagesc(r.scene.residualDN,[-6 6])
axis image off
title('Residual (DN)')
colormap(gray(256))
```

程序在 `results/diffusercam_measured_时间戳/` 保存 `measured_results.mat`、`measured_metrics.csv` 和 `panels/`。默认最多迭代 5000 次，运行结束后检查 `r.scene.converged`。如需续算，将上次显示的输出目录赋给 `previousDir`，执行 `r = run_diffusercam_measured([],5000,fullfile(previousDir,'measured_results.mat'))`。程序会新建目录并保留上次结果。

**如何读图**

| G1 实测 | 重建 E | 残差 |
|:---:|:---:|:---:|
| ![绿色通道测量，0 至 60 DN](../examples/rect45/real_e_measurement.png) | ![重建 E 的中心窗口](../examples/rect45/real_e_reconstruction.png) | ![预测减实测，−6 至 6 DN](../examples/rect45/real_e_residual.png) |

[点源 033](../data/09_Rect45/point/033_rect_e045.raw) 用于标定，[场景 073](../data/09_Rect45/letter/073_E_rect_e045.raw) 是传感器记录的 E。两帧均无配对黑屏，保留原始偏置。左图显示 G1 强度，中图应能辨认竖画和三条横画，右图显示模型预测减实测，灰色中值代表零。

要对照仓库的[实测图组](../examples/rect45/README.md)，请使用 `panels/real_e_reconstruction.png`，该图的显示上限取全域重建系数的 99.8 百分位数。

<a name="simulation"></a>

## 2　仿真点源和 E

科研中使用此标定图时，请引用 [Monakhova 等，*Learned reconstructions for practical mask-based lensless imaging*，Optics Express 27，28075–28090（2019）](https://doi.org/10.1364/OE.27.028075)。标定图来自 Waller Lab。[项目许可](../LICENSE-SCOPE.zh-CN.md)覆盖自编 MATLAB 代码和 E 靶图，外部 PSF 除外。

1. 在 [Waller Lab 数据说明](https://waller-lab.github.io/LenslessLearning/dataset.html)查看标定来源。从 [DLMD 镜像文件列表](https://huggingface.co/datasets/bezzam/DiffuserCam-Lensless-Mirflickr-Dataset/tree/main)下载根目录的 **`psf.png` 原文件**。无需下载整套数据或 TIFF 文件。
2. 在 `matlab/` 下新建 `assets/waller_simulation/psf/`，将原图放到 `assets/waller_simulation/psf/psf.png`。原图为 1920 × 1080 RGB，726382 字节。程序会按[仿真清单](assets/waller_simulation/manifest.json)核对 SHA-256。[E 靶图](assets/waller_simulation/groundtruth/e_target.png)已随仓库提供。
3. 单独仿真时运行下面的代码。若准备一次完成四项实验，可直接转到[第 4 节](#reproduce)，避免重复计算。

```matlab
s = run_diffusercam_model();
disp(s.metrics)
disp(s.pointTest.responseRelativeError)
```

程序将 PSF 按 RGB 通道和 12 × 12 像素块取均值，归一化后与 E 靶图在 90 × 160 网格上做[线性卷积和裁剪](diffusercam_forward.m)。E 仿真叠加常量背景 0.01 与标准差 0.001 的高斯噪声，固定 `rng(42,'twister')`。扣除已知背景后反演。点源仿真保留无噪声响应，检查中心单位脉冲能否复现 PSF。

![靶图、含噪测量和第 1、40、600 次迭代的局部图像](../docs/images/simulation.png)

上图展示参考运行的局部窗口。在 `results/diffusercam_e_model_时间戳/panels/` 中，依次比较 `sim_e_target.png`、`sim_e_measurement.png` 和 `sim_e_reconstruction.png` 三张全幅图。上一级目录含 `model_results.mat` 与 `model_metrics.csv`。查看[全幅仿真图与迭代细节](../examples/simulation/README.md)可核对显示范围与尺寸。

<a name="online"></a>

## 3　为 MATLAB Online 准备精简包

在本机**仓库根目录的终端**运行以下命令之一。[打包脚本](../tools/pack_matlab.py)仅用 Python 标准库（已用 Python 3.11 测试），只在本地写文件。第一条只需仓库自带数据，第二条需先按第 2 节准备 PSF。

```sh
python tools/pack_matlab.py
python tools/pack_matlab.py --psf matlab/assets/waller_simulation/psf/psf.png
```

| `runs/` 中的输出 | 解压后可运行 |
|---|---|
| `DiffuserCam_MATLAB_measured.zip` | 快速检查和实测重建 |
| `DiffuserCam_MATLAB_full.zip` | 以上步骤、仿真和完整分段流程。含自行取得的 PSF，仅用于个人计算 |

两个精简包均附带 `LICENSE`、`licenses/CC-BY-4.0.txt` 和双语 `USAGE.txt`，列出署名和输入来源。完整包内含外部 PSF，打包时会显示提示。**完整 ZIP 仅供个人在私有工作区内复现，请勿作为发布附件。**

将选定的 ZIP 放入 MATLAB Online 的空目录。在该目录运行下方命令。若选用实测包，把第一行文件名中的 `full` 换成 `measured`。两个包解压后目录同名，请分别使用空目录。

```matlab
unzip('DiffuserCam_MATLAB_full.zip')
cd DiffuserCam_MATLAB
smoke_test
```

实测包接着运行[第 1 节](#measured)的 `r = run_diffusercam_measured();`。完整包可直接继续[第 4 节](#reproduce)。

<a name="reproduce"></a>

## 4　从零运行四项实验并导出

在已备好 PSF 的程序目录运行以下命令。初次运行会自动进行两项仿真和两项实测，结果保存在 `online_run/`。单独入口写入的 `results/` 与此流程相互独立。

```matlab
run_online_segment
```

- 看到 `Checkpoint saved`，待命令结束后再次执行 `run_online_segment`。每段实测 E 的默认预算为 620 秒、最多 12000 次，另需仿真、点源计算和写盘时间。可用 `run_online_segment(300,12000)` 缩短分段。每次续算保留图像系数，重置加速动量。
- 看到 `Both criteria met` 或 `already met both criteria`，运行下面的导出命令。[复核程序](verify_matlab_run.m)会独立计算两项收敛指标，导出过程还会检查零初值和检查点连续性。

```matlab
export_online_results
```

程序生成 `DiffuserCam_MATLAB_Online_results.zip`。解压后查看 `measured/verification.txt` 核对指标，`segments.csv` 记录每段的起止迭代数。仿真和实测的原始数组分别在 `simulation/` 与 `measured/`，汇总图件在 `matlab_results/figures/`。

`run.log` 可能带有工作目录路径。`model_results.mat` 保存外部 PSF 数组，`sim_point_psf.png` 和 `model_psf_focus.png` 展示标定响应及其局部。日志、这些文件和导出 ZIP 留作本地复核，请勿直接发布。分享单项结果前，先检查署名和元数据。

<a name="results"></a>

## 5　核对结果

| 实验 | 参考迭代次数 | 应检查的结果 |
|---|---:|---|
| 仿真点源 | 200 | 单位脉冲响应与 PSF 的相对误差为 0 |
| 仿真 E | 600 | PSNR 31.50 dB，RMSE 0.0266，前景 IoU 0.9917，分割阈值 0.5 |
| 实测点源 | 400 | 峰值位于第 41 行、第 51 列 |
| 实测 E | 4700 | 传感器域相对残差 5.319%，均方根残差 1.323 DN |

[参考运行](../examples/rect45/verification.txt)在单段内完成。实测 E 的相对投影梯度映射为 `4.27e-8`，相对原始—对偶间隙为 `8.54e-8`。**两项都不高于 `1e-7` 才判定收敛**。分段、运行环境或浮点运算会影响迭代次数。实测 E 缺少配准的目标真值，无法从传感器残差推算 PSNR。实测点源用同一帧标定和反演，仅检验坐标与计算流程。

<details>
<summary>从输入到重建的代码对应关系</summary>

- [实测清单](assets/measured_t0045/manifest.json)定位两帧 800 列 × 640 行的 BGGR RAW8。[读取程序](read_raw8_g1.m)取 MATLAB 奇数行、偶数列的绿色像素，形成 320 × 400 的 G1。
- [实测入口](run_diffusercam_measured.m)用原尺寸点源 G1 归一化标定场景，物体网格为 640 × 800，FFT 网格为 960 × 1200，裁剪起点为第 321 行、第 401 列。点源闭环测试另做 4 × 4 块平均。
- [共同求解器](reconstruct_lensless.m)用补零 FFT、伴随算子和带动量重启的非负投影迭代。相对二范数正则权重在仿真 E、仿真点源、实测 E、实测点源中依次为 `1e-4`、`1e-8`、`1e-8`、`1e-7`。
- [图件导出](publish_diffusercam_results.m)随第 4 节执行。另有[外部论文接口](run_diffusercam_paper.m)，需要自备含 `main.tex` 的目录。以上实验无需论文源码。

</details>

### 常见问题

| 现象 | 处理方法 |
|---|---|
| 找不到 `smoke_test` 或 RAW | 确认当前目录含 `smoke_test.m`。完整仓库应保留相邻的 `data/09_Rect45/`。只携带 MATLAB 文件时，请改用精简包。 |
| `SHA-256 mismatch` | 核对清单和原文件。重新保存的 PNG 可能改变文件哈希。打包脚本可识别镜像原图和参考实验的等像素重编码版本。 |
| 检查点不兼容，或想重新从零运行 | 保持 MATLAB 版本、输入和参数一致。要重新开始，使用干净副本，或先将 `online_run/` 和同名结果 ZIP 移到其他目录。 |
| `Result archive already exists` | 保留检查点，仅移走旧 ZIP，再执行 `export_online_results`。 |
| Octave 仿真指标略有差异 | 不同环境的随机数序列可能不同。分段和独立核验入口要求 MathWorks MATLAB。 |

[返回项目首页](../README.zh-CN.md) · [硬件搭建与标定](../docs/hardware.md) · [实测图与参考数据](../examples/rect45/README.md)
