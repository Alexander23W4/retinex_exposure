# Retinex Exposure

基于引导滤波与自适应 Gamma 校正的低光图像增强。

## 项目目标

在 Ubuntu 上使用 Python 和 OpenCV 实现传统增强基准与改进 Retinex 算法，提高暗部可见性，控制过曝、噪声与颜色失真，输出增强图像、Retinex 分解图以及定量评价结果。全程使用 CPU，无需 GPU 或模型训练。

Retinex 模型为 $I=R\odot L$，其中 $I$ 是输入图像，$R$ 是反射分量，$L$ 是照明分量。核心任务是估计合理的光照图并调整光照和反射分量，再重建图像。

## Part 1 — 基础工程与对照算法

预计 2～3 小时。完成后形成可以直接扩展的统一程序入口、图像处理接口和基础对照算法。

### 1. 环境准备（约 20 分钟）

在 Ubuntu 22.04 虚拟机中安装所需系统包。

```bash
sudo apt update
sudo apt install -y git make python3-venv libgl1
```

已有 Ubuntu 克隆时，在仓库目录执行 `git pull --ff-only origin master`。首次克隆时执行以下命令。

```bash
cd ~
git clone https://github.com/Alexander23W4/retinex_exposure.git
cd retinex_exposure
```

在仓库目录中用已提交的 `requirements.txt` 建立项目环境。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -c "import cv2, numpy, skimage, matplotlib; assert callable(cv2.ximgproc.guidedFilter); print('OK', cv2.__version__)"
python -m src.main --help
```

依赖检查应打印 `OK` 和 OpenCV 版本。新终端中可再次运行 `source .venv/bin/activate` 激活环境。

### 2. 最小工程结构（约 10 分钟）

```text
retinex_exposure/
├── README.md
├── .gitignore
├── requirements.txt
├── Makefile
├── src/
│   ├── __init__.py
│   ├── main.py       # CLI、读写图像、算法调度
│   ├── algorithms.py # Gamma、CLAHE、SSR、MSR，预留改进 Retinex 接口
│   └── evaluate.py   # Part 2 新增的批量评价模块
├── data/
│   ├── demo/        # test.png 为合成的低光测试图
│   ├── low/         # 低光图像
│   └── high/        # 正常曝光参考图像
└── build/           # 所有运行结果
```

克隆后可用 `mkdir -p data/{low,high} build` 创建数据集和输出目录。`.gitignore` 已配置这些目录、虚拟环境与 Python 缓存的忽略规则。

### 3. 统一输入输出约定（约 30 分钟）

- 一律使用 RGB、float32、[0,1] 范围的 H×W×3 NumPy 数组，读取和保存时转换 OpenCV 的 BGR 顺序。
- 光照图使用 H×W 数组，参与 RGB 运算时通过 `L[..., None]` 扩维。
- 中间反射分量允许大于 1，最终增强图才截断到 [0,1]。
- 图像不存在、参数非法、输出非有限值时给出明确错误。
- 各算法实现为独立函数，主程序只负责参数解析、调用和保存。

统一接口：

```python
def gamma(img, gamma=0.5):
    return result

def clahe(img):
    return result

def ssr(img, sigma=30):
    return result

def msr(img, sigmas=(15, 80, 250)):
    return result

# Part 2 实现
def improved(img):
    return result, maps
```

其中 result 是与输入同尺寸的 RGB float32 增强图。maps 是字典，包含 illumination、reflectance、illumination_enhanced、reflectance_enhanced。

四种对照算法通过同一个 CLI 入口运行。

```bash
.venv/bin/python -m src.main --input data/demo/test.png --algorithm gamma --output build/gamma
```

CLI 支持 `gamma`、`clahe`、`ssr`、`msr`、`improved`。改进算法同时输出 `decomposition.png`，反射图使用共同的 [0,2] 显示范围。运行成功后统一保存到 `<output>/result.png`。`--gamma` 控制 Gamma 指数，`--sigma` 控制 SSR 的高斯尺度。

Makefile 已提供通用入口，可先用 `make -n run` 检查实际命令。

```bash
make run ALG=gamma IMG=data/demo/test.png GAMMA=0.5
```

### 4. 直接完成传统算法（约 50～70 分钟）

| 算法 | 实现方法 | 初始参数 |
| --- | --- | --- |
| Gamma | $I'=I^\gamma$ | 0.5 |
| CLAHE | RGB 转 Lab，仅对 L 通道进行 CLAHE，再转回 RGB | clipLimit=2.0，tileGridSize=(8,8) |
| SSR | 计算单尺度高斯滤波后的对数反射响应，再映射到 [0,1] | sigma=30 |
| MSR | 复用 SSR 的对数响应函数，对多个尺度加权平均后统一映射 | sigma=15、80、250，等权重 |

SSR 的中间响应为

$$
S_\sigma=\log(I+\epsilon)-\log(G_\sigma*I+\epsilon)
$$

MSR 的中间响应为

$$
S_{MSR}=\frac{1}{3}\sum_{k=1}^3S_{\sigma_k}
$$

两种算法共用一个对数响应函数和一个分位数拉伸函数。使用全部通道共同的 1% 与 99% 分位数进行映射，避免分别拉伸造成额外色偏。上下界接近相等时返回原始图像。取 epsilon=1e-6，先融合响应再做映射。无需分别搭建两个复杂模块。

### 5. 运行测试与交接（约 20 分钟）

准备一张暗室图、一张夜景图（含局部强光）；初期可采用约 640 像素宽的测试图片，加快高斯滤波。

```bash
make run ALG=gamma IMG=data/demo/test.png
make run ALG=clahe IMG=data/demo/test.png
make run ALG=ssr   IMG=data/demo/test.png
make run ALG=msr   IMG=data/demo/test.png
```

检查 build/ 中四张 result.png，并确认：

- 所有算法能够运行，输出尺寸一致、色彩通道正确。
- 无 NaN、Inf；全黑图、常量图、强亮区域均可处理。
- 传统算法能形成基本亮度提升或对比度改善的对照结果。
- `src/main.py` 和 `src/algorithms.py` 已通过统一接口接通，依赖文件与 Makefile 可复现。
- 提交必要源码、README、依赖文件及一张可公开分发的演示图；生成结果留在 build/。

```bash
git status
git add README.md requirements.txt .gitignore Makefile src/
# 如有可公开演示图片，再单独 git add data/demo/...
git commit -m "Implement image pipeline and baseline enhancement algorithms"
git push origin master
```

Part 1 完成条件为通过上述测试，并将代码提交到远程仓库。无需在这一阶段编写报告、实现改进算法或批量评价。

---

## Part 2 — 改进 Retinex 与实验验证

在 Part 1 工程上直接增加 improved()，复用已有图像读写、CLI、Makefile 和所有对照算法。重点保证增强效果和定量实验质量。

### 1. 实现完整改进算法

采用统一 RGB 光照估计，依次执行引导滤波、自适应亮度提升、暗区去噪和适度细节增强。

#### 1.1 光照估计与反射分解

先利用 RGB 最大通道构建初始光照图。

$$
L_0(x,y)=\max_c I_c(x,y)
$$

使用引导滤波保留边缘、减少高斯滤波导致的光晕。

```python
L0 = np.max(img, axis=2)
Lg = cv2.ximgproc.guidedFilter(L0, L0, radius=15, eps=0.001)
L = np.clip(Lg, 0.01, 1.0)
R = img / L[..., None]
```

在不进行增强的情况下检查重建误差 `max(abs(img - R * L[..., None])) < 1e-5`。

#### 1.2 自适应光照增强与增益控制

使用光照中位数自动确定 Gamma，使不同曝光条件下的暗部获得不同增益。

```python
m = np.clip(np.median(L), 0.01, 0.99)
gamma = np.clip(np.log(0.45) / np.log(m), 0.3, 1.0)
L_new = np.minimum(L ** gamma, 6.0 * L)
```

目标亮度 0.45、最大增益 6 为初值，用开发图调整。为进一步减少颜色截断，可将增强光照限制为 `min(L_new, 1 / max(R_new, axis=2))`（分母加下限），或采用共享 RGB 增益压缩。重点对灯光、高亮窗户和暗区噪声进行观察。

#### 1.3 暗区去噪与细节增强

使用双边滤波与光照相关权重，暗区去噪更强，亮区更多保留原纹理。反锐化掩模用于恢复有限细节，极暗区域降低锐化系数。

```python
R_filtered = cv2.bilateralFilter(R, 7, 0.1, 5)
W = ((1.0 - L) ** 2)[..., None]
R_d = W * R_filtered + (1.0 - W) * R

detail = R_d - cv2.GaussianBlur(R_d, (0, 0), 1.5)
R_new = np.maximum(R_d + 0.3 * L[..., None] * detail, 0.0)
```

#### 1.4 图像重建

```python
limit = 1.0 / np.maximum(np.max(R_new, axis=2), 1e-6)
L_new = np.minimum(L_new, limit)
result = np.clip(R_new * L_new[..., None], 0.0, 1.0)
```

返回 result 和四个中间分量。反射分量可用固定的共同显示范围另行可视化，不改变参与重建的数值。

```bash
make run ALG=improved IMG=data/demo/test.png
```

生成 result.png 以及一张 2×3 分解对比图，包含原图、原照明、原反射、增强图、增强照明、增强反射。

### 2. 数据与评价

使用 [LOL 公开配对数据集](https://daooshee.github.io/BMVC2018website/)；从训练集取少量图片调参，最终报告使用官方测试集。低光图与正常曝光参考图按同名文件放在 data/low 和 data/high。VMware Windows 共享目录可用于传输数据（如 /mnt/hgfs/VM_shares）。

在 `src/evaluate.py` 编写批量评价，遍历全部配对图片，对原图与五种增强算法计算以下指标。

| 指标 | 用途 |
| --- | --- |
| PSNR（dB） | 与正常曝光参考图的像素相似程度，越高通常越好 |
| SSIM | 结构相似度，越高通常越好 |
| 平均亮度 | 判断亮度是否充分改善 |
| 饱和像素比例 | 辅助判断过曝 |
| 运行时间（ms） | 对比计算开销 |

PSNR/SSIM 使用 scikit-image，所有算法统一为同尺寸 RGB 浮点图，设 data_range=1.0，SSIM 设 channel_axis=-1。运行时间只统计算法处理时间，不含文件读写和绘图。饱和比例采用至少一个 RGB 通道达到 0.98 的像素占比，所有方法使用相同定义。

建议命令：

```bash
.venv/bin/python -m src.evaluate --low data/low --high data/high --output build/evaluation
```

输出 metrics.csv（每图每算法）、summary.csv（算法均值）、comparison.png（原图、Gamma、CLAHE、SSR、MSR、Improved、参考图）和 histogram.png（原图、改进结果、参考图亮度直方图）。选取 2～3 张典型样例和一致的局部放大区域，展示暗部细节、噪声及高光控制。

#### TM-DIED 视觉测试集（Testbench）

TM-DIED（The Most Difficult Image Enhancement Dataset）由 Vasileios Vonikakis 整理，包含 222 张真实拍摄的旅行 JPEG，覆盖黄昏、夜景、阴天和逆光等光照条件。许多照片同时包含欠曝暗部和正常曝光区域，可以观察增强方法在提亮阴影时对原有亮部的影响。 [数据集作者页面](https://sites.google.com/site/vonikakis/datasets/tm-died)

本项目的 testbench 从中选取 100 张，优先考虑自然风光、清晰度较好的户外画面和明暗反差明显的场景，保存在 `data/testbench/tm_died/`。树林和山景可观察暗部纹理，逆光和黄昏画面可检查天空高光与自然色彩，夜景可观察噪声和光晕。 所选照片保留原始文件名和文件内容，最短边至少为 1536 像素。

作者说明该数据集可免费用于学术和非学术研究，使用时需注明来源。引用时请保留作者姓名和上方的数据集页面链接。

##### 下载与维护 TM-DIED 测试集

配置公开的 Hugging Face Dataset 仓库后，下载命令会从该仓库获取图片。Git 中保存文件名和 SHA-256 校验清单，下载后的图片位于 `data/testbench/tm_died/`。

托管方完成上传并配置仓库地址后，使用者在项目根目录运行

```bash
make download-tm-died
```

也可以临时指定仓库。使用公共仓库下载无需 Hugging Face 令牌。

```bash
make download-tm-died TM_DIED_REPO=YOUR_HF_USERNAME/tm-died-testbench
```

默认使用项目的 `.venv/bin/python`。需要时可传入 `PYTHON=python3`。已通过校验的本地图片会跳过，下载失败后可重试。遇到同名且内容不同的本地文件时，程序会保留该文件并提示处理。

维护者需要先确认原作者允许公开再分发。原作者明确说明可免费用于研究并要求署名。确认后，在自己的 Hugging Face 账号中创建公开 Dataset 仓库并上传这 100 张原图。

```bash
python -m pip install -U huggingface_hub
hf auth login
hf repos create YOUR_HF_USERNAME/tm-died-testbench --repo-type dataset
hf upload YOUR_HF_USERNAME/tm-died-testbench data/testbench/tm_died images --repo-type dataset
hf upload YOUR_HF_USERNAME/tm-died-testbench data/testbench/tm_died_dataset_card.md README.md --repo-type dataset
```

上传完成后，将 Makefile 中的 `TM_DIED_REPO` 默认值改为该仓库 ID。建议将 `TM_DIED_REVISION` 改为上传完成后的提交哈希，以固定数据版本。可将这两项配置提交到代码仓库，供其他人直接运行下载命令。

测试时将原图、四种基线结果和改进 Retinex 结果并排展示，选用相同位置的局部放大图对比。TM-DIED 提供单张输入图，用于视觉评价。PSNR 和 SSIM 使用上面的 LOL 配对数据。

### 3. 最小调参与消融

在开发图上先检查输出曝光和颜色，再少量调节目标亮度（0.35/0.45/0.55）、最大增益（4/6/8）、去噪强度。避免穷举所有组合。引导滤波、锐化等参数仅在发现明显光晕或细节问题时调整。

对同一批图测试以下三组共享实现：

| 组别 | 光照估计 | 亮度调整 | 反射处理 |
| --- | --- | --- | --- |
| A | 高斯滤波 | 固定 Gamma | 无 |
| B | 引导滤波 | 自适应 Gamma | 无 |
| C | 引导滤波 | 自适应 Gamma | 加权去噪与锐化 |

A 到 B 展示光照估计与亮度调整的综合改进，B 到 C 展示反射处理的作用；如需单独证明引导滤波的贡献，仅更换滤波方法再做一组。所有组使用同样的重建与抗过曝逻辑。汇总真实 PSNR、SSIM、饱和比例和主要现象，不以预设的指标优劣替代实验结果。

### 4. 最终交付

- 完整源码、依赖文件、统一运行入口。
- 原图、增强图、照明与反射分量对比图。
- 五种算法横向对比，配对数据集 PSNR、SSIM、时间统计和最小消融实验。
- 报告包含 Retinex 原理、改进算法流程、实验环境、数据与参数、定量表格、视觉对比及不足分析。

验收：改进算法正常运行，避免明显色偏、过曝、光晕与噪声放大；全部算法在相同输入和评价口径下完成真实对比。确认代码可从干净环境安装并运行后提交版本。

## 参考资料

- [OpenCV 中基于 Retinex 的图像增强实现](https://cloud.tencent.com/developer/article/1601447)
- [LOL 数据集及 Deep Retinex Decomposition 项目](https://daooshee.github.io/BMVC2018website/)
- [scikit-image 图像评价指标](https://scikit-image.org/docs/stable/api/skimage.metrics.html)

