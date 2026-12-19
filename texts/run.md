# 从零安装、运行与查看结果

以下步骤假设你刚刚克隆仓库，还没有安装运行环境。所有项目命令都在包含 Makefile 的仓库根目录执行。项目通过 Python 在 CPU 上运行，准备工作包括安装依赖、检查数据和运行测试。仓库已附带 20 张 TM-DIED 图片与 10 对 LOL 图片，可以直接使用。

Windows 按下面的 Windows 部分操作，Ubuntu 按 Ubuntu 部分操作。文末的命令表解释每个任务的用途和输出位置，图片选择与参数应用也有单独说明。调参原理与指标分析见 [实验与报告指南](report.md)。

## windows

### 1. 安装基础工具

以下以 Windows 10/11 的 64 位环境为例。安装 [Git for Windows](https://git-scm.com/install/windows)、[Python 3.12 的 Windows 安装包](https://www.python.org/downloads/windows/) 和 [MSYS2](https://www.msys2.org/)。Python 安装时启用启动器和添加到 PATH 的选项。MSYS2 提供 Bash 和 GNU Make，后面的 Make 命令在 MSYS2 终端执行。

若尚未克隆，安装 Git 后在新开的 PowerShell 中执行下面两行。如果已经克隆，直接进入现有项目目录。

```powershell
git clone https://github.com/Alexander23W4/retinex_exposure.git
Set-Location retinex_exposure
```

### 2. 创建 Windows 虚拟环境

在项目根目录的 PowerShell 中执行。

```powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "import cv2, numpy, skimage, matplotlib; assert callable(cv2.ximgproc.guidedFilter); print('OK', cv2.__version__)"
```

第一行确认 Python 版本。第二行创建 `.venv/`。两个 pip 命令安装依赖，最后一行检查导入及引导滤波功能，成功时打印 `OK` 和 OpenCV 版本。这里直接调用虚拟环境解释器即可运行，详见 [Python 虚拟环境文档](https://docs.python.org/3.12/library/venv.html)。

### 3. 安装 Make 并进入项目

从开始菜单打开 MSYS2 终端，执行更新。

```bash
pacman -Syu
```

如果提示关闭终端，按提示关闭后重新打开 MSYS2，继续执行。

```bash
pacman -Syu
pacman -S --needed make git
```

这些命令更新 MSYS2，安装 GNU Make 及该终端使用的 Git，安装方法见 [MSYS2 更新说明](https://www.msys2.org/docs/updating/) 和 [Make 软件包](https://packages.msys2.org/packages/make)。

在 MSYS2 中进入实际克隆目录。例如仓库位于 `C:\work\retinex_exposure` 时执行下面两行，请替换成自己的路径。

```bash
cd /c/work/retinex_exposure
export PYTHON=.venv/Scripts/python.exe
```

`PYTHON` 让 Makefile 使用刚创建的 Windows 虚拟环境。每次新开 MSYS2 终端都需要重新进入目录并执行这条 `export`。也可以把 Makefile 中的解释器变量改成 `PYTHON ?= .venv/Scripts/python.exe`。若同一份代码还会放到 Ubuntu，优先使用终端中的 `export`。

### 4. 检查项目并运行

继续在 MSYS2 的项目根目录逐条执行。

```bash
.venv/Scripts/python.exe -m unittest discover -s tests -v
.venv/Scripts/python.exe -m src.prepare_lol
make run ALG=improved IMG=data/demo/test.png
make tb TB_LIMIT=1 TB_MAX_SIDE=640 TB_OUT=build/tb-check
```

前两个命令检查代码行为和配对数据。测试通过时显示 `OK`，数据检查成功时显示 `Verified 10 paired images`。单图结果保存在 `build/improved/result.png` 和 `decomposition.png`。最后一条用 1 张图检查批处理流程，生成 `build/tb-check/index.html`。

在 Windows 文件资源管理器进入仓库，双击该 HTML 即可查看。也可以在项目根目录的 PowerShell 中执行。

```powershell
Invoke-Item .\build\tb-check\index.html
```

### 5. 运行完整实验

检查成功后回到 MSYS2，逐条运行下面的实验命令。

```bash
make tb TB_OUT=build/tb-before
make tune
make eval EVAL_EXAMPLES=7
make ablation EVAL_EXAMPLES=7
make tb CONFIG=build/tuning/best_config.json TB_OUT=build/tb-preview
```

这几条分别保存原参数的风光结果、在 3 对图上调参、在 7 对图上评价和消融，并用候选参数重新预览 20 张风光图。评价和消融均设置 `EVAL_EXAMPLES=7`，保存全部 7 对图的对比图。

运行结束后，可以在项目根目录的 PowerShell 中打开对应结果。

```powershell
Invoke-Item .\build\tb-before\index.html
Invoke-Item .\build\tb-preview\index.html
Get-Content .\build\tuning\best_config.json
Import-Csv .\build\evaluation\summary.csv | Format-Table -AutoSize
Import-Csv .\build\ablation\summary.csv | Format-Table -AutoSize
Invoke-Item .\build\evaluation\examples\22.png\comparison.png
Invoke-Item .\build\ablation\examples\22.png\comparison.png
```

前两个网页用于比较参数应用前后的风光效果。JSON 显示候选参数，两个表格显示各方法平均指标，最后两张拼图用于查看同一对图片上的算法与消融效果。

### 6. 确认并应用参数

对比结果，决定采用候选配置后，在 MSYS2 执行。

```bash
make apply
make tb
```

`apply` 把候选配置写入默认参数文件，之后 `tb` 读取新参数，生成 `build/testbench/index.html`。在文件资源管理器中双击该 HTML，或在 PowerShell 执行 `Invoke-Item .\build\testbench\index.html` 查看。

再次使用时，已有环境无需重建。在 MSYS2 中进入仓库、设置 `PYTHON` 后即可运行。如果更新了依赖，再在 PowerShell 中执行 `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`。

## ubuntu

### 1. 安装基础工具与依赖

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

### 2. 创建环境并检查项目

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

### 3. 运行单张图与风光预览

```bash
make run ALG=improved IMG=data/demo/test.png
xdg-open build/improved/result.png
make tb TB_LIMIT=1 TB_MAX_SIDE=640 TB_OUT=build/tb-check
xdg-open build/tb-check/index.html
make tb TB_OUT=build/tb-before
xdg-open build/tb-before/index.html
```

`run` 处理单张示例图。前一次 `tb` 只处理 1 张缩小后的图，便于检查流程。后一次处理全部 20 张风光图并保留当前参数的结果。网页中的链接可打开每个算法的独立输出和分解图。

### 4. 调参、评价和消融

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

### 5. 确认并应用参数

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

以下命令在两种环境中含义相同，Windows 使用前面设置好 `PYTHON` 的 MSYS2 终端。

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

`make` 找不到时，Windows 检查是否在已安装 Make 的 MSYS2 中，Ubuntu 检查是否安装 `make`。Windows 报 `.venv/bin/python` 不存在时重新执行 `export PYTHON=.venv/Scripts/python.exe`。

`ximgproc.guidedFilter` 不存在时，检查当前解释器是否为项目虚拟环境，并确认安装的是 `opencv-contrib-python`。若同一环境混装了多个 OpenCV 包，先卸载冲突的 OpenCV 包，再重装 `opencv-contrib-python`。

`Missing reference images` 表示缺少同名 `high/` 图片。尺寸不一致需要先对齐输入和参考图。`make apply` 找不到候选文件时先完成 `make tune`，或通过 `TUNED=...` 指向已有候选。

MSR 大尺度高斯滤波在 CPU 上可能较慢。先用 `TB_LIMIT=1 TB_MAX_SIDE=640` 检查，再扩大任务。减少预览尺寸会改变实际处理输入，正式比较时应固定尺寸。
