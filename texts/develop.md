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

`ALG` 可选 `gamma`、`clahe`、`ssr`、`msr`、`improved`。默认参数来自 `config/algorithms.json`。可用 `GAMMA` 覆盖 Gamma 基线，`SIGMA` 覆盖 SSR。

## 3. 批量查看测试集

项目附带 `data/testbench/tm_died/` 中的 20 张 TM-DIED 原图。数据集由 Vasileios Vonikakis 整理，包含山景、海岸、树林、黄昏和夜景等场景。使用图片时请注明 [TM-DIED 作者与来源](https://sites.google.com/site/vonikakis/datasets/tm-died)。

先处理两张检查流程，再处理全部图片。

```bash
make tb TB_LIMIT=2 TB_OUT=build/tb-preview
xdg-open build/tb-preview/index.html
make tb
xdg-open build/testbench/index.html
```

每张图的子目录包含输入、各算法结果、`comparison.png` 和改进算法的分解图。HTML 页面可打开并排对比图及单独结果。

默认先将长边缩至最多 1280 像素，便于 CPU 预览。可按需要调整。

```bash
make tb TB_MAX_SIDE=960 TB_OUT=build/tb-small
make tb TB_ALGS="gamma clahe improved" TB_OUT=build/tb-selected
make tb TB_MAX_SIDE=0 TB_OUT=build/tb-original
```

`TB_MAX_SIDE=0` 使用原始分辨率，耗时和内存占用会明显增加。`TB_LIMIT=0` 处理全部图片，`TB_DIR` 可指定其他图片目录。多次实验可使用不同的 `TB_OUT` 保留结果。

查看时选取明暗反差明显的区域，比较暗部纹理、天空高光、颜色、噪声和光晕。TM-DIED 没有成对的正常曝光参考图，适合做视觉对比。

## 4. 算法参数

默认参数统一保存在 `config/algorithms.json`。`make run` 和 `make tb` 每次运行都会读取该文件。也可以通过 `CONFIG=路径` 临时使用另一份参数文件。

| 算法 | 参数 |
| --- | --- |
| Gamma | `gamma` |
| CLAHE | `clahe_clip_limit`、`clahe_tile_grid_size` |
| SSR | `ssr_sigma` |
| MSR | `msr_sigmas` |
| Improved | `improved` 内的光照估计、Gamma、增益、去噪和锐化参数 |

`src/algorithms.py` 实现算法，命令入口把配置传给对应函数。JSON 中的参数也可以手动调整。`GAMMA` 和 `SIGMA` 可临时覆盖 Gamma 和 SSR 的值，不会改写参数文件。

SSR 和 MSR 的单尺度响应为

$$
S_\sigma=\log(I+\epsilon)-\log(G_\sigma*I+\epsilon).
$$

MSR 对多个尺度的响应取平均。两者使用全部通道共同的第 1 和第 99 百分位拉伸，响应范围接近零时返回原图。

Improved 先取 RGB 最大通道作为初始光照，用引导滤波保留边缘。设估计光照为 $L$，反射分量为 $R=I/L$。光照中位数用于计算 Gamma，增强增益受 `max_gain` 限制。反射分量经过光照加权的双边滤波和细节增强，重建时限制共享光照，减少 RGB 通道截断。

## 5. 选择图片

可以在 Makefile 中设置各命令的默认图片，之后直接运行对应命令。

```make
TB_TARGET ?= $(TB_DIR)
TUNE_TARGET ?= 1.png,55.png,493.png
EVAL_TARGET ?= 22.png,23.png,79.png,111.png,146.png,547.png,778.png
ABL_TARGET ?= 22.png,23.png,79.png,111.png,146.png,547.png,778.png
```

`TB_TARGET` 对应 `make tb`，`TUNE_TARGET` 对应 `make tune`，`EVAL_TARGET` 对应 `make eval`，`ABL_TARGET` 对应 `make ablation`。默认直接列出原来的 3 对调参图和 7 对评价、消融图，文件名分别从 `DEV_LOW` 或 `EVAL_LOW` 查找，并匹配同名参考图。可以改成目录、单张图片或逗号分隔的文件名。例如把 `TUNE_TARGET` 改为 `1.png,55.png`，再运行 `make tune` 即可。命令行 `target=...` 的优先级更高，可临时覆盖 Makefile 中的设置。

`make tune`、`make eval`、`make ablation` 和 `make tb` 都支持小写的 `target=`。可以指定目录、单张图片，或用逗号分隔多张图片路径。路径含空格时，把整个参数用引号包住。

```bash
make tb target=data/testbench/tm_died
make tb target=data/testbench/tm_died/26_51093423686_o.jpg TB_OUT=build/tb-one
make tb 'target=26_51093423686_o.jpg,77_51093426036_o.jpg' TB_OUT=build/tb-two
```

`tb` 也支持没有参考图的目录。指定文件名时，程序会在 `TB_DIR` 下查找。默认输出到 `build/testbench/index.html`，可用 `TB_OUT` 分开保存多次结果。

配对命令需要低光图和同名参考图。推荐使用包含 `low/` 与 `high/` 的目录，或直接指定 `low/` 中的图片。程序根据同名文件匹配参考图。

```bash
make tune target=data/testbench/lol_v1_10/low/1.png
make eval 'target=22.png,23.png'
make ablation target=data/testbench/lol_v1_10
make eval target=/path/to/my_pairs
```

上述 `22.png,23.png` 会从默认低光目录查找。自定义配对目录应包含 `low/文件名` 和 `high/文件名`。也可以设置 `DEV_LOW`、`DEV_HIGH` 或 `EVAL_LOW`、`EVAL_HIGH` 来指定目录。在 Makefile 或命令行指定图片时，默认处理所选全部图片。调参用图和最终评价用图建议分开选择。

配对命令的图片变量留空且未在命令行指定 `target` 时，项目使用 [LOL-v1](https://daooshee.github.io/BMVC2018website/) 官方测试集中的 10 对样本，按 `data/testbench/lol_v1_10/manifest.json` 划分。`tune` 使用 3 对开发图，`eval` 和 `ablation` 使用其余 7 对。来源与署名见该目录 README。结果属于这个子集。

## 6. 调参、评价和应用

先运行调参，再查看候选参数的评价和消融结果。

```bash
make tune
cat build/tuning/best_config.json
make eval
make ablation
```

`tune` 从当前参数出发，分别尝试 Improved 的目标亮度、最大增益、去噪强度和锐化强度。每次改变一个参数，按开发集平均 PSNR 选择结果，PSNR 相同时比较 SSIM。完整候选配置写入 `build/tuning/best_config.json`。其他算法参数保持原值。

`eval` 比较输入图与五种算法，`ablation` 分别替换光照估计、关闭自适应 Gamma、去噪或锐化。若候选文件存在，两者默认使用该文件，否则使用当前参数文件。运行时会显示所用路径。可以显式指定参数文件。

```bash
make eval CONFIG=config/algorithms.json
make ablation CONFIG=build/tuning/best_config.json
```

评价与消融结果分别保存在 `build/evaluation/` 和 `build/ablation/`。`metrics.csv` 保存逐图指标，`summary.csv` 保存均值，`run_config.json` 记录参数和环境。`examples/` 保存前 3 对图的对比图与直方图。可用 `EVAL_EXAMPLES` 调整数量。

| 指标 | 计算方式 |
| --- | --- |
| PSNR | RGB 图像与参考图比较，`data_range=1.0` |
| SSIM | RGB 图像与参考图比较，`data_range=1.0`，`channel_axis=-1` |
| 平均亮度 | RGB 加权值，权重为 0.2126、0.7152、0.0722 |
| 平均色彩饱和度 | 每个像素的最大与最小通道之差除以最大通道，再取均值 |
| 高亮比例 | 至少一个 RGB 通道达到 0.98 的像素占比 |
| 运行时间 | 仅统计算法处理时间，单位为毫秒 |

可先在自然风光测试图上预览候选结果，和当前结果分别保存。

```bash
make tb TB_OUT=build/tb-before
make tb CONFIG=build/tuning/best_config.json TB_OUT=build/tb-preview
xdg-open build/tb-preview/index.html
```

确认效果后执行 `make apply`，将候选配置写入 `config/algorithms.json`。之后 `make tb`、`make run` 和下一次 `make tune` 默认读取新参数。

```bash
make apply
git diff -- config/algorithms.json
make tb TB_OUT=build/tb-applied
xdg-open build/tb-applied/index.html
```

可用 `TUNED=路径` 选择其他候选文件，或用 `PARAMS=路径` 指定默认参数文件。配对集分数提高不保证自然风光图效果一定提高，请同时查看对比图中的暗部、颜色、噪声和高光。

常用选项还包括 `TUNE_OUT`、`EVAL_OUT`、`ABL_OUT`、`TUNE_LIMIT`、`EVAL_LIMIT`。例如 `make eval target=/path/to/my_pairs EVAL_OUT=build/my-eval`。直接运行 `python -m src.evaluate --help` 可查看 CLI 选项。

## 项目结构

```text
config/algorithms.json  # 默认算法参数
src/
  algorithms.py        # 增强算法
  parameters.py        # 读取、校验和应用参数
  targets.py           # 选择图片与配对
  main.py              # 单图 CLI 与读写
  visualize.py         # 分解图
  testbench.py         # 批处理与 HTML 对比页面
  prepare_lol.py       # 检查本地配对和数据划分
  evaluate.py          # 评价、调参与消融入口
  metrics.py           # 图像指标
tests/                 # 回归测试
data/
  demo/                # 演示图
  testbench/tm_died/   # 20 张视觉测试图
  testbench/lol_v1_10/ # 10 对 LOL 图片与划分记录
build/                 # 运行结果
```

运行单元测试

```bash
python -m unittest discover -s tests -v
```

检查本地 LOL 样本与校验值

```bash
python -m src.prepare_lol
```

参考资料 [LOL 数据集](https://daooshee.github.io/BMVC2018website/)、[TM-DIED](https://sites.google.com/site/vonikakis/datasets/tm-died)、[scikit-image 指标](https://scikit-image.org/docs/stable/api/skimage.metrics.html)。
