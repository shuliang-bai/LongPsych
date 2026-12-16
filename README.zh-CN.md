<p align="center"><img src="docs/logo.svg" width="128" alt="LongPsych logo"></p>

# LongPsych

[English](README.md) | 中文

LongPsych 是面向心理学纵向研究的桌面分析工作台。它在图形界面中完成数据导入、变量映射、Mplus 语法生成、模型估计、结果解析和论文材料导出，所有分析都在本机进行。

当前版本：0.5.0

## 支持的模型

| 模块 | 适合回答的问题 | 范围 |
|---|---|---|
| CLPM 交叉滞后面板模型 | 前一波的 X 能否预测后一波的 Y（反之亦然） | 2–4 个构念、2–6 波连续总分；可选题项纵向测量等值性、协变量、bootstrap 中介 |
| RI-CLPM 随机截距交叉滞后模型 | 同上，但先分离稳定的个体差异，只看个体内的波动 | 2–4 个构念、3–6 波连续总分；个体内中介 |
| LGCM 潜增长曲线模型 | 一个变量随时间怎样变化，变化速度是否因人而异 | 单构念、3–8 波；截距、线性、二次增长；支持真实测量时间 |
| MLM 日记多层模型 | 日记或经验取样数据中，日内/个体内的预测关系 | 随机截距/随机斜率回归、1-1-1 固定斜率中介 |
| DSEM 动态结构方程模型 | 密集追踪数据中，两个变量在个体内如何相互影响 | 双变量 VAR(1) |

**什么是双变量 VAR(1)？** VAR(1) 是“一阶向量自回归”（vector autoregression of order 1）。DSEM 模块同时分析两个变量 X 和 Y：每个人在第 t 次测量时的 X 和 Y，都由他自己上一次（t−1）的 X 和 Y 预测，共四条路径：

- 自回归：X→下一次 X，Y→下一次 Y（惰性或稳定性）；
- 交叉滞后：X→下一次 Y，Y→下一次 X（谁预测谁）。

“1”表示只回看一个测量间隔。模型用 Mplus 贝叶斯估计，把个体间的稳定差异和个体内的波动分开，四条滞后路径允许因人而异（随机斜率）。随机截距与随机斜率之间的协方差默认自由估计（McNeish 与 Hamaker 2020 年的默认设定），也可选择固定为 0 的简化模型，报告会写明所用设定。模型不含协变量、时间趋势、中介或调节。

各模块的适用范围和统计边界见 [v0.4 详细说明与统计边界](docs/v0.4详细说明与统计边界.md)。

## 安装

**macOS（11 或更新）**：下载 `LongPsych-<版本>-mac-arm64.dmg`（Apple 芯片）或 `-mac-x86_64.dmg`（Intel 芯片），打开后把 LongPsych 拖进“应用程序”。第一次打开时如果提示“无法验证开发者”，请在“应用程序”里右键点 LongPsych，选“打开”，再确认一次即可。

**Windows 10/11**：下载并运行 `LongPsych-<版本>-setup.exe`，按提示安装。如果出现 SmartScreen 提示，点“更多信息”→“仍要运行”。

安装包已内置 Python 和全部依赖，不需要另外安装任何东西。

## 需要 Mplus

模型估计、拟合指标和间接效应由 [Mplus](https://www.statmodel.com/) 计算。LongPsych 不包含 Mplus，你需要自行安装并拥有支持所选模型的许可。不安装 Mplus 时，仍可完成数据检查、描述统计、模型语法生成和结构预览。

程序会自动查找常见安装位置的 Mplus；找不到时，在“运行”页面手动选择 Mplus 命令行程序（Mac 通常是 `/Applications/Mplus/mplus`，Windows 通常是 `C:\Program Files\Mplus\Mplus.exe`）。

## 快速开始

1. 打开 LongPsych，在首页选择模块。
2. 点“载入模拟示例”可以先用内置的模拟数据熟悉流程（模拟结果不是研究发现）。
3. 导入自己的 CSV 或 Excel 数据，按页面提示完成变量映射和模型设定。
4. 在运行页面选择 Mplus，点“新建并运行全部”。
5. 在结果工作台查看表格和图形，导出论文材料 ZIP。

## 界面语言（中文 / English）

首页底部的“语言 / Language”可以切换中文和英文界面。报告、表格和图使用创建该次分析时的界面语言；已有结果不会因之后切换语言而改变。需要英文论文材料时，先切到 English 再新建分析。报告文件名仍为 `report_zh.html` 等，内容为所选语言。

数据格式示例见 [LongPsych数据示例格式.docx](docs/LongPsych数据示例格式.docx)，完整操作说明见 [用户指南](docs/LongPsych_用户指南.html)。

## 结果保存在哪里

每次分析会在 `文稿/LongPsych/runs`（Windows 为 `文档\LongPsych\runs`）下新建一个文件夹，保存数据快照、冻结配置、Mplus 语法与输出、日志和校验值。可以在各模块的输出位置里改到别处。

运行文件夹包含原始数据快照，请不要直接公开分享。论文材料 ZIP 只包含统计表、图形和报告草稿，不含原始数据或 ID。

## 文档

每份文档都有中英文版，PDF 在 [docs/pdf](docs/pdf)。

- [快速上手](docs/LongPsych_快速上手.html)（[PDF](docs/pdf/LongPsych_快速上手.pdf)）：用 CLPM 模拟示例 5 分钟走一遍
- [用户指南](docs/LongPsych_用户指南.html)（[PDF](docs/pdf/LongPsych_用户指南.pdf)）：五种方法各一章，另有“出错了怎么办”
- [方法与技术参考手册](docs/LongPsych_方法与技术参考手册.html)（[PDF](docs/pdf/LongPsych_方法与技术参考手册.pdf)）：模型细节、核查与报告写法
- [LGCM 上手指南](docs/LGCM_上手指南.md)
- [MLM 日记多层模型使用说明](docs/MLM_日记多层模型使用说明.md)
- [结果工作台说明](docs/结果工作台统一说明.md)
- [验证记录](docs/VALIDATION.md)、[更新日志](docs/CHANGELOG.md)

## 从源码运行

需要 Python 3.10–3.13（含 Tkinter）。macOS 双击 `启动_Mac.command`，Windows 双击 `启动_Windows.bat`，或在项目目录运行 `python launch.py`。首次启动会询问是否安装依赖。

运行测试：`python -m unittest discover -s tests`

## 构建安装包

- macOS：安装 python.org 的 Python 3.12，然后运行 `packaging/build_mac.sh`，生成 `dist/LongPsych-<版本>-mac-<芯片>.dmg`。
- Windows：安装 python.org 的 Python 3.12（勾选 tcl/tk），运行 `packaging\build_windows.bat`；装有 Inno Setup 时再运行 `iscc packaging\windows_installer.iss` 生成安装程序。
- GitHub：在仓库的 Actions → build 页面点 “Run workflow”，或推送 `v*` 版本标签，`.github/workflows/build.yml` 会同时构建 Mac（Apple 芯片和 Intel）与 Windows 安装包，在该次运行的 Artifacts 里下载。

构建脚本会先跑完全部自动测试，测试不通过不会打包。依赖版本锁定在 `requirements-lock.txt`。

## 如何引用

如果在发表的研究中使用了 LongPsych，请引用软件和论文：

> Bai, S. (2026). LongPsych: A desktop workbench for longitudinal data analysis in psychology (Version 0.5.0) [Computer software]. South China Normal University. https://doi.org/10.5281/zenodo.25276171
>
> Bai, S. (in preparation). LongPsych: A desktop workbench for longitudinal data analysis in psychology. Behavior Research Methods.

```bibtex
@software{bai_longpsych_2026,
  author    = {Bai, Shuliang},
  title     = {LongPsych: A desktop workbench for longitudinal data analysis in psychology},
  version   = {0.5.0},
  year      = {2026},
  publisher = {South China Normal University},
  doi       = {10.5281/zenodo.25276171},
  url       = {https://github.com/shuliang-bai/LongPsych}
}
```

论文信息将在正式发表后更新（Zenodo 所有版本总 DOI：`10.5281/zenodo.25276170`）。机器可读的引用信息见 [CITATION.cff](CITATION.cff)；软件首页的“如何引用”按钮和每个导出的报告包（`HOW_TO_CITE.txt`）里也有同样的内容。模型由 Mplus 估计，请同时引用所用的 Mplus 版本。

## 许可证

Copyright (C) 2026 华南师范大学（South China Normal University）

作者：白舒靓（Bai Shuliang），华南师范大学心理学院。

本程序是自由软件，以 [GNU General Public License v3.0](LICENSE) 发布。你可以在该许可证条款下再分发和修改本程序。本程序不附带任何担保。第三方组件的许可证见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

分析结果的统计解释由使用者负责。软件的检查和提示不能替代研究设计、样本量论证和方法学判断。
