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
python -m pip install -r requirements.txt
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

## 5. 检查本地 LOL 配对样本

项目附带 [LOL-v1](https://daooshee.github.io/BMVC2018website/) 官方测试集中的 10 对样本。每对包含一张低光图和一张同名正常曝光参考图。来源、划分和文件校验值记录在 `data/testbench/lol_v1_10/manifest.json`，图片署名见同目录的 README。

克隆或更新仓库后可直接检查配对与文件校验值，无需额外下载。

```bash
make check-lol
```

`make data-lol` 也会执行同一检查。开发集包含 3 对图，用于调参。测试集包含其余 7 对，用于评价和消融。这是 LOL-v1 测试集的子集，结果不能作为完整测试集成绩。

## 6. 调参、批量评价与消融

先在 3 对开发图上尝试目标亮度、最大增益、去噪强度和锐化强度。每次只调整一个参数，其他参数保持默认值。程序按开发集平均 PSNR 选择配置，PSNR 相同时比较 SSIM。

```bash
make tune
cat build/tuning/best_config.json
```

随后固定配置，在 7 对测试图上比较输入图和 Gamma、CLAHE、SSR、MSR、Improved。消融分别将引导滤波换成高斯滤波、将自适应 Gamma 换成固定 Gamma、关闭去噪或关闭锐化。

```bash
make evaluate CONFIG=build/tuning/best_config.json
make ablation CONFIG=build/tuning/best_config.json
```

不传 `CONFIG` 时使用 Improved 默认参数。可先用少量图片检查流程。MSR 的大尺度高斯滤波在 CPU 上可能较慢。

```bash
make evaluate EVAL_LIMIT=2 EVAL_OUT=build/eval-preview
make ablation EVAL_LIMIT=2 ABL_OUT=build/ablation-preview
```

查看全部 10 对图可运行 `make evaluate EVAL_SPLIT=all EVAL_OUT=build/eval-all`。其中包含调参用图，结果应与默认测试集分开保存。

评价保存到 `build/evaluation/`，消融保存到 `build/ablation/`，调参保存到 `build/tuning/`。其中 `metrics.csv` 包含逐图结果和尺寸，`summary.csv` 包含各方法的逐图均值，`run_config.json` 记录参数与运行环境。评价和消融还会在 `examples/` 中保存前 3 对图的对比图和亮度直方图，可通过 `EVAL_EXAMPLES` 调整数量。

| 指标 | 计算方式 |
| --- | --- |
| PSNR | RGB 图像与参考图比较，`data_range=1.0` |
| SSIM | RGB 图像与参考图比较，`data_range=1.0`，`channel_axis=-1` |
| 平均亮度 | RGB 加权值，权重为 0.2126、0.7152、0.0722 |
| 平均色彩饱和度 | 每个像素的最大与最小通道之差除以最大通道，黑色记为 0，再取均值 |
| 高亮比例 | 至少一个 RGB 通道达到 0.98 的像素占比 |
| 运行时间 | 仅统计算法处理时间，单位为毫秒 |

可用 `EVAL_ARGS` 覆盖参数，例如 `make evaluate EVAL_ARGS="--target 0.5"`。直接运行 CLI 时可用 `python -m src.evaluate --help` 查看选项。评价要求低光图与参考图文件名及尺寸一致。

## 项目结构

```text
src/
  algorithms.py       # 五种增强算法
  main.py             # 单图 CLI 与读写
  visualize.py        # 分解图
  testbench.py        # 批处理与 HTML 对比页面
  prepare_lol.py      # 检查本地配对和数据划分
  evaluate.py         # 评价、调参与消融入口
  metrics.py          # 图像指标
tests/                # 算法和测试集回归测试
data/
  demo/               # 演示图
  testbench/tm_died/  # 20 张视觉测试图
  testbench/lol_v1_10/ # 10 对 LOL 图片与划分记录
build/                # 运行结果
```

运行单元测试

```bash
python -m unittest discover -s tests -v
```

参考资料 [LOL 数据集](https://daooshee.github.io/BMVC2018website/)、[TM-DIED](https://sites.google.com/site/vonikakis/datasets/tm-died)、[scikit-image 指标](https://scikit-image.org/docs/stable/api/skimage.metrics.html)。
