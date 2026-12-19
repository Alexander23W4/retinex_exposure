# 调试与实验报告指南

本指南说明怎样用本仓库组织实验、改参数、读指标和收集图片。先按 [运行指南](run.md) 配好环境。下面的 Make 命令适用于 Ubuntu，也适用于已设置 `PYTHON` 的 Windows MSYS2 终端。

## 1. 明确实验要回答的问题

实验可以围绕三个问题展开。第一，Improved 相比 Gamma、CLAHE、SSR、MSR，是否在提高暗部可见度的同时保留颜色和高光。第二，光照估计、自适应 Gamma、去噪和锐化各自带来什么收益或代价。第三，参数变化怎样影响图像质量与运行时间。

仓库提供两组用途不同的数据。

| 数据 | 默认图片 | 用途 |
| --- | --- | --- |
| LOL 开发图 | `1.png,55.png,493.png`，每张都有 `high/` 参考图 | 搜索参数、检查失败案例 |
| LOL 评价图 | `22.png,23.png,79.png,111.png,146.png,547.png,778.png` | 固定参数后比较方法和做消融 |
| TM-DIED | `data/testbench/tm_died/` 中的 20 张图 | 检查风光图的颜色、暗部、天空、高光和噪声 |

默认文件名写在 Makefile 的 `TUNE_TARGET`、`EVAL_TARGET`、`ABL_TARGET` 中，与 `manifest.json` 的原始划分一致。小样本评价应写明使用了 LOL-v1 的 10 对子集，不能写成完整 LOL-v1 的测试成绩。

尽量在 3 对开发图上决定参数，再固定参数看 7 对评价图。如果根据这 7 对图反复改参数，它们也参与了开发，报告中应说明这一点。可以另外保留一组未参与调参的图片做最终验证。

## 2. 先保存原参数的对照结果

在项目根目录执行。`mkdir` 和 `cp` 在 Ubuntu 与 MSYS2 Bash 中都可使用。

```bash
mkdir -p build/report
cp config/algorithms.json build/report/baseline_config.json
git rev-parse HEAD > build/report/code_revision.txt
make eval CONFIG=build/report/baseline_config.json EVAL_OUT=build/report/baseline EVAL_EXAMPLES=7
make tb CONFIG=build/report/baseline_config.json TB_OUT=build/report/tb-before
```

这一步保留原配置、代码版本、7 对图的原始评价，以及 20 张风光图的原始结果。显式设置 `CONFIG` 可以确保本轮实验使用指定参数，即使已经存在以前的调参文件也一样。

`run_config.json` 中记录评价所用的参数、文件名、Python、OpenCV、NumPy、scikit-image 版本和平台。报告中还应记下实际 CPU 型号、内存、系统与分辨率。项目没有测量峰值内存和 GPU 性能，不能把算法毫秒数写成这些指标。

依赖没有锁定版本。如需复现同一轮实验，在 Ubuntu 执行 `.venv/bin/python -m pip freeze > build/report/requirements-used.txt`，Windows MSYS2 中使用 `.venv/Scripts/python.exe -m pip freeze > build/report/requirements-used.txt`。

## 3. 参数文件怎样使用

默认参数文件是 `config/algorithms.json`。五种算法的参数都由命令入口读取后传入算法。建议复制一份做实验，保持对照配置可随时使用。

```bash
cp build/report/baseline_config.json build/report/manual_config.json
```

用编辑器打开 `build/report/manual_config.json`，只改本轮要研究的字段。JSON 中数字不加引号，布尔值使用 `true`、`false`，数组使用方括号，最后一项后不加逗号。保持其他字段完整。

```bash
make tb CONFIG=build/report/manual_config.json TB_ALGS=improved TB_OUT=build/report/manual-preview
make eval CONFIG=build/report/manual_config.json target=1.png,55.png,493.png EVAL_OUT=build/report/manual-dev EVAL_EXAMPLES=3
```

第一条检查自然风光效果，第二条只在开发图上比较指标。每轮使用不同输出目录，保留图、CSV 和参数记录。这里的 `target=...` 用于选择图片，JSON 中 `improved.target` 表示目标亮度，两者含义不同。

## 4. 四种基线参数及作用

这些参数位于 JSON 顶层，可以手动修改，当前 `make tune` 不搜索它们。

| 字段 | 初始值与范围 | 原理和调整方向 |
| --- | --- | --- |
| `gamma` | `0.5`，有限正数 | 输出为 `I^gamma`。在 0 到 1 内，指数越小暗部越亮，1 保持原图，大于 1 压暗。可尝试 0.4、0.6、0.8，检查提亮后噪声与高光 |
| `clahe_clip_limit` | `2.0`，有限正数 | 限制 Lab 亮度通道的局部直方图增强。增大通常增强局部对比，也容易放大噪声，可比较 1、2、3 |
| `clahe_tile_grid_size` | `8`，正整数 | 每个方向划分的网格数量，8 表示 8×8。数量越多，单块区域越小，调整更局部。它表示网格数量，像素尺寸随输入大小变化，可比较 4、8、16 |
| `ssr_sigma` | `30.0`，有限正数 | 高斯模糊估计照明的尺度。小尺度更贴近局部变化，大尺度更平滑。响应经拉伸后直接成为输出像素，可比较 15、30、60 并检查细节和光晕 |
| `msr_sigmas` | `[15,80,250]`，非空正数数组 | 每个尺度分别计算对数响应，再等权平均并拉伸。改变数组会改变局部与大范围光照的综合效果，尺度数量和大尺度滤波都影响耗时 |

SSR 的响应为 $S=\log(I+\epsilon)-\log(G_\sigma*I+\epsilon)$。程序把全部 RGB 通道响应共同的第 1 和第 99 百分位映射到 0 与 1，并裁剪到该范围。MSR 对多个 $S$ 取均值后执行相同拉伸。因此它们同时改变像素相对关系和最终显示范围，不能只根据某个响应的正负判断输出是否更亮。

比较基线参数时，保持输入图片与分辨率相同。缩小图片后同样的 sigma 对应了不同的实际场景范围。

## 5. Improved 的处理过程

Improved 把图像看作光照和反射分量的乘积 $I\approx R L$，以估计出的分量进行增强。这种分解是算法估计，不能直接当成真实物理光照测量。

1. 取 RGB 最大通道作为初始光照，通过引导滤波或高斯滤波得到 $L$，裁剪到 `[0.01,1]`，再计算 $R=I/L$。
2. 自适应模式根据 $L$ 的中位数 $m$ 算指数 $g=\mathrm{clip}(\log(t)/\log(m),0.3,1)$，其中 $t$ 是 `improved.target`。中位数本身先限制到 `[0.01,0.99]`。然后得到 $L'=\min(L^g,\mathrm{max\_gain}\cdot L)$。
3. 双边滤波处理 $R$，并以 $(1-L)^2$ 加权混合，暗处使用更多去噪结果。锐化通过原反射分量与模糊分量的差提取细节，再按光照加权加入。
4. 根据增强反射分量限制共享光照，避免某个 RGB 通道超出范围，最后重建并裁剪图像。

### 光照估计与提亮

下表字段都位于 JSON 的 `improved` 对象中。

| 字段 | 初始值与范围 | 怎样影响效果、怎样调 |
| --- | --- | --- |
| `illumination_method` | `"guided"` 或 `"gaussian"` | 引导滤波在平滑光照时考虑边缘，高斯只按空间邻域平滑。用两种方法比较边缘附近光晕，消融会自动生成高斯版本 |
| `guided_radius` | `15`，正整数 | 引导滤波邻域半径。增大使估计更依赖较大邻域，可能减弱局部光照变化，也可能改变边缘附近效果。可比较 7、15、31 |
| `guided_eps` | `0.001`，有限正数 | 引导滤波的正则项。增大通常使光照更平滑，减小通常保留更多边缘和纹理，也可能把噪声带入估计。可比较 0.0001、0.001、0.01 |
| `gaussian_sigma` | `15.0`，有限正数 | 仅高斯光照估计时生效。控制平滑尺度，也用于消融的 `gaussian_light` 版本 |
| `adaptive_gamma` | `true` 或 `false` | 开启时由光照中位数和目标亮度计算指数，关闭时使用 `fixed_gamma` |
| `target` | `0.45`，大于 0、小于 1 | 自适应公式的目标亮度。在其他条件相同时提高它通常使指数变小、光照更亮。输出还受指数裁剪、增益和通道约束影响，最终平均亮度不保证等于它 |
| `max_gain` | `6.0`，有限数且至少 1 | 限制每个位置的光照提升倍率。增大允许更强提亮，也可能暴露暗部噪声。暗部过亮、发灰时可先减小，初次比较可用 4、6、8 |
| `fixed_gamma` | `0.5`，大于 0、不大于 1 | 仅关闭自适应 Gamma 时生效，也决定 `fixed_gamma` 消融版本。越小通常提亮越强，可比较 0.4、0.5、0.7 |

只改 `gaussian_sigma` 而仍使用 `"guided"`，主算法不会因此改变。只改 `fixed_gamma` 而仍开启自适应模式，也不会改变主算法。这两项仍可改变对应消融版本，应在实验记录中写清楚。

### 去噪与细节增强

| 字段 | 初始值与范围 | 怎样影响效果、怎样调 |
| --- | --- | --- |
| `denoise` | `true` 或 `false` | 控制反射分量双边去噪。关闭可检查暗区颗粒和真实纹理的变化 |
| `denoise_sigma_color` | `0.1`，有限正数 | 控制双边滤波容许混合的颜色差异，数值作用于反射分量。增大通常使更多不同颜色的邻域参与平滑，可能抹掉细节。可比较 0.05、0.1、0.2 |
| `sharpen` | `true` 或 `false` | 控制细节增强，关闭后检查边缘清晰度、噪声和光晕 |
| `sharpen_strength` | `0.3`，有限非负数 | 加回高频细节的强度。0 等于不加锐化，增大会突出细节，也可能放大颗粒和边缘伪影。可比较 0.1、0.3、0.6 |

双边滤波窗口和空间参数、锐化模糊尺度、自适应指数限制及 SSR 百分位等数值目前写在 `src/algorithms.py` 中，没有暴露在参数 JSON。研究这些常量时需要修改算法代码，并另外保存代码版本与实验记录。

## 6. 自动调参到底搜索什么

```bash
make tune CONFIG=build/report/baseline_config.json TUNE_OUT=build/report/tuning
```

搜索候选来自 `src/evaluate.py` 的 `tuning_candidates()`。

| 参数 | 当前尝试值 |
| --- | --- |
| `target` | 0.35、0.45、0.55 |
| `max_gain` | 4、6、8 |
| `denoise_sigma_color` | 0.05、0.1、0.2 |
| `sharpen_strength` | 0.1、0.3、0.6 |

程序保留输入配置作为候选，再分别改变一个字段。以仓库初始参数运行时共有 9 个候选，各个候选从同一个输入配置出发。它没有枚举四个参数的全部组合，也没有把前一项最优值继续带入下一项搜索。

选择规则是开发图平均 PSNR 最大，PSNR 相同再比较 SSIM。得到的 `best_config.json` 包含五种算法的完整参数，其他字段保留输入配置的值。它只说明当前候选与开发图下的选择结果，不能称为全局最优参数。

若想搜索其他数值，可修改 `tuning_candidates()` 的 `grid`。如果要搜索引导滤波半径等其他字段，需要在该函数中增加候选。调整多个参数的组合时，可以先复制候选 JSON，手动修改并在开发图验证。调参要求自适应 Gamma、去噪、锐化开启且锐化强度大于 0。

## 7. 评价并阅读性能指标

```bash
make eval CONFIG=build/report/tuning/best_config.json EVAL_OUT=build/report/candidate EVAL_EXAMPLES=7
```

`summary.csv` 每一行是一个方法，`count` 应为 7。`metrics.csv` 每一行对应一张图和一个方法，可以检查是否只有少数图片进步。`input` 行直接评价原低光图，作为增强前的参照。

| 字段 | 含义与判断方式 |
| --- | --- |
| `psnr` | 用归一化 RGB 与参考图的均方误差计算，单位 dB，越高表示像素误差越小。完全一致时为正无穷 |
| `ssim` | 比较局部结构、亮度与对比度，越接近 1 通常越接近参考图。程序按 RGB 通道计算，窗口通常为 7×7，小图会减小窗口 |
| `mean_brightness` | 对 `0.2126R+0.7152G+0.0722B` 取均值。用于描述亮度变化，不能以越大越好判断 |
| `mean_saturation` | 对每像素 `(最大通道−最小通道)/最大通道` 取均值，黑色按 0。用于观察颜色变化，增大可能更鲜艳也可能失真 |
| `saturation_ratio` | 至少一个 RGB 通道达到 0.98 的像素比例。这里表示接近上限的像素占比，与上一项色彩饱和度含义不同。增大时检查天空和灯光是否丢细节 |
| `ms` | 单次调用算法的毫秒数，越低代表此次处理更快。包含主算法中的分量计算，不含读图、写图、指标与绘图时间。`input` 固定记为 0 |

PSNR 使用 $10\log_{10}(1/\mathrm{MSE})$，其中 MSE 是 RGB 全部像素元素相对参考图的均方误差。程序的汇总是先算每张图的指标，再取算术平均，因此平均 PSNR 与把全部图像 MSE 合并后再换算的结果可能不同。

在相同 7 对图、相同配置和分辨率下比较 `baseline/summary.csv` 与 `candidate/summary.csv`。先看 Improved 的平均 PSNR、SSIM，再看逐图是否有明显退步，同时检查输出。分数更高表示更接近给定参考图，视觉观感仍需结合暗部、颜色和高光判断。

测速度时保持机器、电源模式、输入尺寸和依赖版本一致，尽量关闭重负载任务，重复运行到不同输出目录后统计波动。当前程序记录每张图的一次调用时间，没有独立预热或置信区间。不要把一次运行的微小差异解释成稳定的性能收益。`TB_MAX_SIDE` 只控制 `tb`，评价与调参入口按输入原尺寸计算。

## 8. 用消融分析模块贡献

```bash
make ablation CONFIG=build/report/tuning/best_config.json ABL_OUT=build/report/ablation EVAL_EXAMPLES=7
```

| 方法名 | 与完整 Improved 的差别 | 重点观察 |
| --- | --- | --- |
| `improved` | 完整配置 | 对照 |
| `gaussian_light` | 光照估计改为高斯滤波 | 大边缘、明暗交界的光晕与纹理 |
| `fixed_gamma` | 自适应模式改为固定指数 | 不同曝光程度下是否过亮或提亮不足 |
| `no_denoise` | 关闭去噪 | 阴影噪声与细纹理保留 |
| `no_sharpen` | 关闭锐化 | 边缘清晰度、颗粒与伪影 |

完整配置必须使用 guided 光照估计，开启自适应 Gamma、去噪和锐化，且锐化强度大于 0，否则消融入口会拒绝运行。各变体只改变一项，其他参数保持所给配置值。`gaussian_light` 的滤波尺度使用 `gaussian_sigma`，报告中应同时列出它和引导滤波设置。

可以计算“完整 Improved 指标减去消融版本指标”的差值。PSNR、SSIM 为正表示当前完整配置在该指标更高，耗时差为正表示完整配置更慢。若关闭某模块后分数反而更高，要如实记录，并结合图片判断该模块是否需要重新调节。当前消融不为每个变体重新调参，结论应限定为当前参数下的贡献。

## 9. 图片在哪里、怎样看

| 实验材料 | 本指南命令生成的位置 |
| --- | --- |
| 评价对比图 | `build/report/candidate/examples/<文件名>/comparison.png` |
| 评价亮度直方图 | 同目录的 `histogram.png` |
| 消融对比图与直方图 | `build/report/ablation/examples/<文件名>/` |
| 原参数风光网页 | `build/report/tb-before/index.html` |
| 输入、各算法输出、分解图 | 对应 `tb` 输出目录下的 `<原图完整文件名>/` |
| 参考图 | `data/testbench/lol_v1_10/high/<文件名>` |
| 参数与实验记录 | 各次输出目录的 `run_config.json`，以及保存的配置文件 |

`comparison.png` 标签里包含 Input、各方法与 Reference。直方图绘制输入、参考和完整 Improved 的加权 RGB 亮度分布，用于观察暗部是否被展开、高亮是否集中，不能单凭两条直方图接近就判断纹理保留良好。

评价与消融目前保存缩略拼图和直方图。需要配对图的独立增强结果和分解图时，可以另外执行。

```bash
make tb CONFIG=build/report/tuning/best_config.json target=data/testbench/lol_v1_10/low TB_MAX_SIDE=0 TB_OUT=build/report/lol-images
make tb CONFIG=build/report/tuning/best_config.json TB_OUT=build/report/tb-candidate
```

第一条使用原分辨率生成全部 10 张低光图的独立增强 PNG，默认五种算法。第二条生成候选配置的 20 张风光结果。风光预览默认长边最多 1280，如果要比较前后，确保 `tb-before` 与 `tb-candidate` 的 `TB_MAX_SIDE` 相同。打开 HTML 可看到缩略拼图，细节分析应打开各算法单独 PNG。

`decomposition.png` 展示输入、光照、反射、增强结果和增强后的分量。图中两个反射面板都先除以 2，再裁剪显示，因此它们的显示亮度不能直接与最终图像亮度比较。

选择固定区域观察暗墙或树叶纹理、平坦阴影噪声、天空或灯光高光、明暗边缘、颜色是否发灰。比较同一坐标、同一尺寸的区域。报告若放局部裁剪，注明来源图片和裁剪位置，避免从不同区域选图比较。

## 10. 根据现象决定下一轮调整

| 现象 | 下一步可尝试 | 同时检查 |
| --- | --- | --- |
| 整体仍暗 | 在开发图上提高 `target`，检查是否被 `max_gain` 限制 | 高亮比例和天空细节 |
| 阴影过亮、画面发灰 | 降低 `target` 或 `max_gain` | 暗区纹理是否仍可见 |
| 暗区颗粒明显 | 小幅增加 `denoise_sigma_color`，或降低提亮倍率 | 细小纹理是否被抹去 |
| 细节模糊 | 减小去噪强度，再小幅调整锐化 | 噪声、边缘光晕 |
| 锐化后有白边或颗粒 | 减小 `sharpen_strength`，和 `no_sharpen` 比较 | PSNR、SSIM 与局部边缘 |
| 光照交界处不自然 | 比较 `guided_radius`、`guided_eps`，看光照分解图 | 是否将纹理或噪声错误带入光照 |
| 执行时间长 | 先查看各方法 `ms`，确认是否主要耗在 MSR | 固定分辨率再比较参数带来的耗时变化 |

每轮先选一个问题、改变一个因素，再记录结果。表中的方向是实验起点，具体图像上的改善要通过开发图指标和输出图片确认。

## 11. 确认结果并用于日常处理

先比较原参数与候选的 CSV、配对拼图和风光网页，满意后执行。

```bash
make apply TUNED=build/report/tuning/best_config.json
git diff -- config/algorithms.json
make tb TB_OUT=build/report/tb-applied
```

`make apply` 把完整候选配置更新到 `config/algorithms.json`。之后的 `make run`、`make tb` 和下一次 `make tune` 默认使用它。评价、消融会优先查找其 `TUNED` 指定的候选文件，旧候选可能仍存在，所以正式实验继续显式指定 `CONFIG` 更容易核对。

若想应用手动配置，使用 `make apply TUNED=build/report/manual_config.json`。需要恢复原配置时使用 `make apply TUNED=build/report/baseline_config.json`。保存原始配置与各轮输出后，可以清楚追踪每次改变。

## 12. 报告应收集的材料

- 研究目的、五种算法的处理思路和 Improved 流程，结合 `src/algorithms.py` 的实际实现解释。
- 数据来源、图片数量、3/7 文件划分、预处理尺寸和实验机器环境。
- 参数表、候选搜索范围、选择依据，以及自动搜索仅单字段变化的限制。
- 同一组评价图上的方法比较表，包含 PSNR、SSIM、算法耗时，并附逐图结果。
- 消融表和代表图片，写明模块收益、代价与失败案例。
- 原图、参考图、增强图、局部细节、亮度直方图和风光对比图，图注标明算法和配置。
- 最终参数文件、代码提交版本、各轮 `run_config.json` 和依赖版本，便于复现。

报告中的数值应从自己实际运行的 CSV 提取。仓库提供实验流程与输出工具，不能据此预先假定 Improved 一定超过所有基线。`build/` 被 Git 忽略，需要提交实验材料时，单独选择要保留的图片、表格和配置文件。
