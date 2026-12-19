# Retinex Exposure

基于引导滤波和自适应 Gamma 的低光图像增强项目。项目固定在 Ubuntu 上运行，使用 Python、NumPy、OpenCV 在 CPU 上完成图像增强、效果对比、配对评价、参数搜索和模块消融。

## 仓库结构

```text
retinex_exposure/
├── src/                         # 全部 Python 实现
├── config/
│   └── algorithms.json          # 各算法的默认参数
├── data/
│   ├── demo/test.png            # 单图运行示例
│   └── testbench/
│       ├── tm_died/             # 20 张 TM-DIED 视觉测试图
│       └── lol_v1_10/
│           ├── low/            # 10 张低光图
│           ├── high/           # 10 张同名正常曝光参考图
│           ├── manifest.json   # 来源、校验值和 3/7 划分
│           └── README.md       # 配对样本来源与署名
├── tests/                       # 算法、配对、参数应用等回归测试
├── texts/
│   ├── run.md                  # Ubuntu 安装与运行指南
│   ├── report.md               # 调参、指标解释与报告材料指南
│   ├── develop.md              # 开发与流程说明
│   └── fami.md                 # 项目主题和 Retinex 理论笔记
├── Makefile                     # 常用命令与默认输入、输出配置
├── requirements.txt             # Python 依赖
├── README.md                    # 项目结构与功能入口
├── .venv/                       # 用户创建的 Python 虚拟环境
└── build/                       # 运行后生成的图片、CSV 与参数记录
```

`.venv/` 和 `build/` 由用户在运行时创建，Git 会忽略它们。仓库已包含上述 20 张风光图和 10 对 LOL 样本，克隆后即可使用。项目依赖 `opencv-contrib-python` 提供引导滤波功能。

## 功能与 Python 实现

| 文件 | 实现的功能 | 使用入口或产物 |
| --- | --- | --- |
| `src/algorithms.py` | Gamma、CLAHE、SSR、MSR 和 Improved Retinex，包含 Improved 配置与校验 | 由单图、批处理和评价入口调用 |
| `src/main.py` | 图像读取、RGB float32 归一化、算法调用和 PNG 保存 | `make run`，输出 `result.png` 与改进算法分解图 |
| `src/testbench.py` | 批处理图片、控制预览分辨率、保存算法结果并生成 HTML | `make tb`，输出 `build/testbench/index.html` |
| `src/evaluate.py` | 在低光图与参考图上比较算法、搜索参数和运行消融 | `make tune`、`make eval`、`make ablation`，输出 CSV、参数记录和示例图 |
| `src/parameters.py` | 读取和校验参数 JSON，将选中的配置写入默认参数文件 | `make apply`，更新 `config/algorithms.json` |
| `src/targets.py` | 解析目录、单张图片和逗号分隔的图片列表，匹配同名参考图 | 四个批处理命令的图片选择 |
| `src/prepare_lol.py` | 校验配对文件、尺寸、SHA-256 和数据划分 | `python -m src.prepare_lol` |
| `src/metrics.py` | 计算 PSNR、SSIM、亮度、色彩饱和度和高亮比例 | 评价与消融 CSV 中的质量指标 |
| `src/visualize.py` | 将输入、增强图、光照和反射分量拼成带标签的图 | Improved 的 `decomposition.png` |
| `src/__init__.py` | 将 `src` 声明为 Python 包 | 支持 `python -m src.…` 调用 |
| `tests/test_improved.py` | 检查算法输出与 Improved 行为 | 单元测试 |
| `tests/test_testbench.py` | 检查对比图、HTML 和配置传入 | 单元测试 |
| `tests/test_lol_workflow.py` | 检查配对划分、指标和实验输出 | 单元测试 |
| `tests/test_parameters.py` | 检查配置应用与图片选择 | 单元测试 |

Gamma 提供整体提亮基线，CLAHE 提供局部对比度基线。SSR、MSR 用于观察经典 Retinex 的光照校正效果。Improved 在共享光照估计上加入自适应 Gamma、暗区加权去噪和细节增强，使用这些对照来判断改进是否有效。

TM-DIED 具有风景、明暗反差和不均匀光照，适合观察天空、暗部纹理、噪声和颜色。它没有本项目可用的正常曝光配对参考图，因此用于视觉比较。LOL 样本提供配对参考图，默认用 `1.png,55.png,493.png` 调参，用另外 7 对评价和消融。这个小样本结果仅说明当前子集上的表现。

## 使用文档

第一次使用请按 [运行指南](texts/run.md) 安装环境并查看结果。需要调整参数、分析指标或准备实验报告时，阅读 [实验与报告指南](texts/report.md)。

默认流程为 `make tune`、`make eval`、`make ablation`，然后预览候选效果。确认后执行 `make apply`，再执行 `make tb`，即可用新参数处理风光图。各命令的默认图片可在 Makefile 中分别设置，算法参数保存在 `config/algorithms.json`。

图片来源见 [TM-DIED 作者页面](https://sites.google.com/site/vonikakis/datasets/tm-died) 与 [LOL 样本说明](data/testbench/lol_v1_10/README.md)。
