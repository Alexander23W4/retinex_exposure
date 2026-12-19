# LOL-v1 配对样本

本目录包含 LOL-v1 官方测试集中的 10 对图像。每对包含同名的低光图 `low/` 和正常曝光参考图 `high/`，原始 PNG 文件未经修改。

原始数据集由 Chen Wei、Wenjing Wang、Wenhan Yang 和 Jiaying Liu 在 [Deep Retinex Decomposition for Low-Light Enhancement](https://daooshee.github.io/BMVC2018website/)（BMVC 2018）中发布。样本取自 [GitHub 上的 LOL 测试样本副本](https://github.com/icanseker/laguerre-llie-framework/tree/41f76ec3a34c0fb3abf691782a592820c463d694/source)。来源版本、文件校验值和划分见 `manifest.json`。

开发集为 3 对，测试集为 7 对。开发集用于调参，测试集用于评价和消融。由于使用了部分官方测试图，这里的结果不能代表完整 LOL-v1 测试集成绩。

图片版权归原权利人。原作者页面未明确列出这些图片的再分发许可，使用或继续分发时请核实权利及适用条款。引用研究结果时请注明原论文。
