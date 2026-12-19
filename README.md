# Retinex Exposure

基于引导滤波与自适应 Gamma 校正的低光图像增强项目。使用 Python、NumPy 和 OpenCV，在 Ubuntu 上通过 CPU 处理图像、查看增强效果，并使用配对数据评价算法。

## 1. 准备环境

在 Ubuntu 22.04 中安装系统依赖。

```bash
sudo apt update
sudo apt install -y git make python3-venv libgl1
```

首次使用时克隆项目并创建虚拟环境。

```bash
git clone https://github.com/Alexander23W4/retinex_exposure.git
cd retinex_exposure
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

已有项目时，在项目目录更新并激活环境。

```bash
git pull --ff-only origin master
source .venv/bin/activate
```

确认 OpenCV 包含引导滤波功能。

```bash
python -c "import cv2, numpy, skimage, matplotlib; assert callable(cv2.ximgproc.guidedFilter); print('OK', cv2.__version__)"
```

## 2. 处理单张图像

项目中的算法使用 RGB、float32、范围 [0,1] 的 H×W×3 数组。读写图像时由程序转换 OpenCV 的 BGR 顺序。

```bash
make run ALG=gamma IMG=data/demo/test.png
make run ALG=improved IMG=data/demo/test.png
```

结果保存在 `build/<算法名>/result.png`。改进算法还会生成 `decomposition.png`，展示输入、增强图和光照、反射分量。

直接调用 CLI 时可以指定输出目录。

```bash
python -m src.main --input data/demo/test.png --algorithm improved --output build/single
```

`ALG` 可选 `gamma`、`clahe`、`ssr`、`msr`、`improved`。参数 `GAMMA` 用于 Gamma 基线，`SIGMA` 用于 SSR。

## 3. 批量查看测试集

项目附带 `data/testbench/tm_died/` 中的 20 张 TM-DIED 原图。数据集由 Vasileios Vonikakis 整理，包含山景、海岸、树林、黄昏和夜景等场景。使用图片时请注明 [TM-DIED 作者与来源](https://sites.google.com/site/vonikakis/datasets/tm-died)。

先处理两张检查流程，再处理全部图片。

```bash
make tb TB_LIMIT=2 TB_OUT=build/tb-preview
xdg-open build/tb-preview/index.html
make tb
xdg-open build/testbench/index.html
```

`make testbench` 与 `make tb` 等效。每张图的子目录包含输入、各算法结果、`comparison.png` 和改进算法的分解图。HTML 页面可打开并排对比图及单独结果。

默认先将长边缩至最多 1280 像素，便于 CPU 预览。可按需要调整。

```bash
make tb TB_MAX_SIDE=960 TB_OUT=build/tb-small
make tb TB_ALGS="gamma clahe improved" TB_OUT=build/tb-selected
make tb TB_MAX_SIDE=0 TB_OUT=build/tb-original
```

`TB_MAX_SIDE=0` 使用原始分辨率，耗时和内存占用会明显增加。`TB_LIMIT=0` 处理全部图片，`TB_DIR` 可指定其他图片目录。多次实验可使用不同的 `TB_OUT` 保留结果。

查看时选取明暗反差明显的区域，比较暗部纹理、天空高光、颜色、噪声和光晕。TM-DIED 没有成对的正常曝光参考图，适合做视觉对比。

## 4. 算法与参数

| 算法 | 处理方式 | 默认参数 |
| --- | --- | --- |
| Gamma | 对 RGB 通道做幂变换 | γ = 0.5 |
| CLAHE | 在 Lab 亮度通道进行局部直方图均衡 | clipLimit = 2，网格 8×8 |
| SSR | 用单尺度高斯估计光照，计算对数响应并拉伸 | σ = 30 |
| MSR | 对多个尺度的对数响应取平均，再拉伸 | σ = 15、80、250 |
| Improved | 引导滤波估计光照，自适应 Gamma，按光照去噪与锐化，再重建 | 见 `src/algorithms.py` |

SSR 和 MSR 的单尺度响应为

$$
S_\sigma=\log(I+\epsilon)-\log(G_\sigma*I+\epsilon).
$$

MSR 对三个尺度的响应取平均。两者使用全部通道共同的第 1 和第 99 百分位拉伸，响应范围接近零时返回原图。

改进算法先取 RGB 最大通道作为初始光照，用引导滤波保留边缘。设估计光照为 $L$，反射分量为 $R=I/L$。光照中位数用于计算 Gamma，增强增益上限为 6。反射分量经过光照加权的双边滤波和细节增强，重建时限制共享光照，减少 RGB 通道截断。

## 5. 配对数据评价

从 [LOL 数据集](https://daooshee.github.io/BMVC2018website/) 获取低光图和正常曝光参考图。调参使用训练集中的开发样本，最终评价使用独立测试集。按相同文件名将测试图分别放入 `data/low/` 和 `data/high/`。这些目录默认由 Git 忽略。

在 `src/evaluate.py` 中组织批量评价入口，复用现有算法和图像读写。按文件名检查配对与尺寸，对原图和五种算法使用相同的输入与参考图。

| 指标 | 计算方式 |
| --- | --- |
| PSNR | RGB 图像，`data_range=1.0` |
| SSIM | RGB 图像，`data_range=1.0`，`channel_axis=-1` |
| 平均亮度 | 统一亮度定义并记录在报告中 |
| 饱和比例 | 至少一个 RGB 通道达到 0.98 的像素占比 |
| 运行时间 | 仅统计算法处理时间，排除读写与绘图 |

批量评价入口可采用以下命令格式。实现入口后运行。

```bash
python -m src.evaluate --low data/low --high data/high --output build/evaluation
```

保存逐图指标 `metrics.csv` 和各算法均值 `summary.csv`，记录有效配对数、参数、图像尺寸与运行环境。选取代表性样例生成对比图和亮度直方图。所有方法使用相同的指标口径。

## 6. 调参、消融与报告

在开发样本上检查目标亮度、最大增益、去噪和锐化强度。固定参数后再运行独立测试集。消融实验每次只改变一个因素，依次比较光照估计方式、自适应 Gamma、去噪和锐化的影响，其余设置保持一致。

报告记录实验环境、数据划分、算法流程、参数、指标表格与耗时。结合 TM-DIED 视觉对比和 LOL 配对结果，分析暗部细节、高光、色偏、噪声及光晕，并说明观察到的局限。

## 项目结构

```text
src/
  algorithms.py       # 五种增强算法
  main.py             # 单图 CLI 与读写
  visualize.py        # 分解图
  testbench.py        # 批处理与 HTML 对比页面
tests/                # 算法和测试集回归测试
data/
  demo/               # 演示图
  testbench/tm_died/  # 20 张视觉测试图
  low/                # LOL 低光测试图
  high/               # LOL 参考测试图
build/                # 运行结果
```

运行单元测试

```bash
python -m unittest discover -s tests -v
```

参考资料 [LOL 数据集](https://daooshee.github.io/BMVC2018website/)、[TM-DIED](https://sites.google.com/site/vonikakis/datasets/tm-died)、[scikit-image 指标](https://scikit-image.org/docs/stable/api/skimage.metrics.html)。
