# Ubuntu 安装与运行

本项目固定在 Ubuntu 上运行。以下步骤假设你刚克隆仓库，还没有安装运行环境。所有项目命令都在包含 Makefile 的仓库根目录执行。项目通过 Python 在 CPU 上运行，准备工作包括安装依赖、检查数据和运行测试。仓库已附带 20 张 TM-DIED 图片与 10 对 LOL 图片，可以直接使用。

按下面顺序完成环境准备、单图运行、批处理、调参、评价与参数应用。文末说明各命令的用途、结果位置和图片选择方法。调参原理与指标分析见 [实验与报告指南](report.md)。

## 1. 安装基础工具与依赖

以下以 Ubuntu 22.04/24.04 为例，在终端执行。

```bash
sudo apt update
sudo apt install -y git make python3 python3-venv python3-pip libgl1 xdg-utils
```

这些软件提供 Git、GNU Make、Python、虚拟环境以及 OpenCV 所需的系统库。`xdg-utils` 用于在桌面环境打开结果文件。

再按系统版本安装 GLib 运行库。[Ubuntu 22.04](https://packages.ubuntu.com/jammy/libglib2.0-0) 使用下面的包名。

```bash
sudo apt install -y libglib2.0-0
```

[Ubuntu 24.04](https://packages.ubuntu.com/noble/libglib2.0-0t64) 使用下面的包名，两条按版本选择一条。

```bash
sudo apt install -y libglib2.0-0t64
```

若尚未克隆，执行下面两行。已经克隆时直接进入现有目录。

```bash
git clone https://github.com/Alexander23W4/retinex_exposure.git
cd retinex_exposure
```

## 2. 创建环境并检查项目

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -c "import cv2, numpy, skimage, matplotlib; assert callable(cv2.ximgproc.guidedFilter); print('OK', cv2.__version__)"
python -m unittest discover -s tests -v
python -m src.prepare_lol
```

这些命令依次创建并激活 `.venv/`、安装依赖、检查引导滤波、运行单元测试并校验 10 对数据。成功标志分别是 `OK`、测试总结中的 `OK` 和 `Verified 10 paired images`。Makefile 默认使用 `.venv/bin/python`。

## 3. 运行单张图与风光预览

```bash
make run ALG=improved IMG=data/demo/test.png
xdg-open build/improved/result.png
make tb TB_LIMIT=1 TB_MAX_SIDE=640 TB_OUT=build/tb-check
xdg-open build/tb-check/index.html
make tb TB_OUT=build/tb-before
xdg-open build/tb-before/index.html
```

`run` 处理单张示例图。前一次 `tb` 只处理 1 张缩小后的图，便于检查流程。后一次处理全部 20 张风光图并保留当前参数的结果。网页中的链接可打开每个算法的独立输出和分解图。

## 4. 调参、评价和消融

逐条运行，查看结果后再决定是否应用。

```bash
make tune
cat build/tuning/best_config.json
make eval EVAL_EXAMPLES=7
cat build/evaluation/summary.csv
make ablation EVAL_EXAMPLES=7
cat build/ablation/summary.csv
xdg-open build/evaluation/examples/22.png/comparison.png
xdg-open build/ablation/examples/22.png/comparison.png
make tb CONFIG=build/tuning/best_config.json TB_OUT=build/tb-preview
xdg-open build/tb-preview/index.html
```

默认用 3 对图调参，再用另外 7 对图评价和消融。`EVAL_EXAMPLES=7` 让这 7 对图都生成对比图与直方图。两个 `cat` 命令显示评价与消融的平均指标，两个 PNG 是同一张 `22.png` 的算法和消融拼图。

## 5. 确认并应用参数

把候选风光结果与 `build/tb-before/index.html` 比较，决定采用候选配置后执行。

```bash
make apply
git diff -- config/algorithms.json
make tb
xdg-open build/testbench/index.html
```

`apply` 更新默认参数，`git diff` 显示实际修改，最后两行使用新参数处理风光图并打开页面。

再次使用时只需进入仓库并执行 `source .venv/bin/activate`。更新项目可执行 `git pull --ff-only origin master`，如果有尚未保存到提交中的本地修改，先保留自己的修改再更新。依赖变化时重新执行 `python -m pip install -r requirements.txt`。

## 命令用途与结果位置

以下命令均在 Ubuntu 的项目根目录运行，Makefile 默认使用项目虚拟环境中的解释器。

| 命令 | 做什么、什么时候使用 | 默认结果 |
| --- | --- | --- |
| `make run ALG=improved IMG=data/demo/test.png` | 处理单张图，快速检查某个算法 | `build/improved/result.png`、`decomposition.png` |
| `make tb` | 对默认 20 张风光图运行五种算法并生成网页 | `build/testbench/index.html` |
| `make tune` | 搜索 Improved 四项参数，在 3 对图上选择候选配置 | `build/tuning/best_config.json`、`metrics.csv`、`summary.csv`、`run_config.json` |
| `make eval` | 比较原图、四种基线与 Improved，计算配对指标 | `build/evaluation/` 下的 CSV、参数记录和 `examples/` |
| `make evaluate` | `make eval` 的别名 | 同上 |
| `make ablation` | 在同一组图上分别改变光照估计或关闭模块 | `build/ablation/` 下的 CSV、参数记录和 `examples/` |
| `make apply` | 校验并把调参候选写入默认配置 | 更新 `config/algorithms.json` |

`eval` 和 `ablation` 有候选文件时默认使用 `build/tuning/best_config.json`，否则使用 `config/algorithms.json`，启动时会打印所用路径。可用 `CONFIG=...` 显式指定。`run` 和 `tb` 默认读取 `config/algorithms.json`，只有 `apply` 或手动编辑文件后默认参数才改变。

`tune` 调整 Improved 的目标亮度、最大增益、去噪强度和锐化强度，按开发图平均 PSNR 选择候选。`eval` 在有参考图的 7 对图片上计算 PSNR、SSIM 等指标。`ablation` 分别替换光照估计、关闭自适应 Gamma、去噪或锐化，用于分析模块贡献。详细原理和判断方法见 [实验与报告指南](report.md)。

`tb` 每张图的目录是 `build/testbench/<原图完整文件名>/`，里面有 `input.png`、各算法 PNG、`comparison.png`，以及 Improved 的 `decomposition.png`。保存的结果保持处理时分辨率，默认长边最多 1280。`comparison.png` 是缩略拼图，观察细节请打开单独结果。

评价与消融默认只给前 3 对图输出示例。`EVAL_EXAMPLES=7` 可保存默认 7 对的全部拼图，路径为 `build/evaluation/examples/<文件名>/comparison.png` 和 `histogram.png`，消融同理。这两个命令目前保存拼图和直方图，需要独立的增强图时用 `make tb` 处理所选 `low/` 图片。

## 配置输入与输出

在 Makefile 中修改以下变量，保存后直接运行对应命令。

```make
TB_DIR ?= data/testbench/tm_died
TB_TARGET ?= $(TB_DIR)
TUNE_TARGET ?= 1.png,55.png,493.png
EVAL_TARGET ?= 22.png,23.png,79.png,111.png,146.png,547.png,778.png
ABL_TARGET ?= 22.png,23.png,79.png,111.png,146.png,547.png,778.png
```

这些文件名从 `DEV_LOW` 或 `EVAL_LOW` 查找，默认都是 `data/testbench/lol_v1_10/low`。同名参考图从对应的 `high/` 查找。图片列表可改成目录或单张图片路径。自定义配对数据推荐放在包含 `low/`、`high/` 的目录中，两边文件名和尺寸必须对应。

例如 `TUNE_TARGET` 中的 `1.png` 会读取 `data/testbench/lol_v1_10/low/1.png`，参考图为 `data/testbench/lol_v1_10/high/1.png`。修改 Makefile 后，直接运行 `make tune`、`make eval`、`make ablation` 或 `make tb` 即可使用各自的图片设置。

```bash
make tb target=data/testbench/tm_died/26_51093423686_o.jpg TB_OUT=build/tb-one
make eval 'target=22.png,23.png' EVAL_OUT=build/eval-two
make ablation target=data/testbench/lol_v1_10 ABL_OUT=build/ablation-all
```

命令行 `target=...` 临时覆盖该命令的 Makefile 设置。批处理只扫描指定目录的直接子文件。调参与最终评价的图片应保持分开。

| 变量 | 用途 |
| --- | --- |
| `TB_OUT`、`TUNE_OUT`、`EVAL_OUT`、`ABL_OUT` | 修改各任务输出目录，保留不同实验 |
| `TB_ALGS="gamma clahe improved"` | 只运行指定算法 |
| `TB_MAX_SIDE=640`、`TB_LIMIT=1` | 降低预览分辨率和图片数量 |
| `TB_MAX_SIDE=0`、`TB_LIMIT=0` | 使用原分辨率、全部所选图片 |
| `EVAL_LIMIT`、`TUNE_LIMIT` | 限制所选配对数量，0 表示全部 |
| `EVAL_EXAMPLES` | 评价、消融保存多少对示例图 |
| `CONFIG` | 本次运行读取的配置文件 |
| `TUNED` | `apply` 的来源，也是评价和消融默认查找的候选文件 |
| `PARAMS` | 默认参数文件路径 |

重复写入同一输出目录会覆盖同名结果，并可能保留旧任务留下的文件。不同实验建议使用独立输出目录。无桌面的 Ubuntu 可以把整个输出目录复制到有浏览器的电脑查看，保留 HTML 与子目录的相对位置。

## 常见问题

找不到 `make` 时执行 `sudo apt install -y make`。若 `.venv/bin/python` 不存在，请先按前面的步骤创建虚拟环境并安装依赖。

`ximgproc.guidedFilter` 不存在时，检查当前解释器是否为项目虚拟环境，并确认安装的是 `opencv-contrib-python`。若同一环境混装了多个 OpenCV 包，先卸载冲突的 OpenCV 包，再重装 `opencv-contrib-python`。

`Missing reference images` 表示缺少同名 `high/` 图片。尺寸不一致需要先对齐输入和参考图。`make apply` 找不到候选文件时先完成 `make tune`，或通过 `TUNED=...` 指向已有候选。

MSR 大尺度高斯滤波在 CPU 上可能较慢。先用 `TB_LIMIT=1 TB_MAX_SIDE=640` 检查，再扩大任务。减少预览尺寸会改变实际处理输入，正式比较时应固定尺寸。
