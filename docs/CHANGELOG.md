# 0.5.0 正式发布版（2026-10-23）

- 提供 macOS（.dmg）和 Windows（安装程序）安装包，内置 Python 与全部依赖，无需另装。
- 分析结果默认保存到“文稿/LongPsych/runs”，不再写入软件目录。
- 自动查找本机 Mplus；Windows 下运行分析和 Mplus 时不再弹出命令行窗口。
- 窗口标题统一为“LongPsych · 模块 · 版本号”。
- 统一五个模块的界面用词（中英文）：同一操作使用同一名称，如“载入模拟示例”“打开已有分析…”“新建并准备”“新建并运行全部”“继续估计”“读取输出并更新报告”“结果保存位置”“Mplus 程序”；“数据性质”统一显示为真实数据/模拟数据（报告中的标注不变）；新增应用图标。
- 新增英文界面：首页右下“语言 / Language”可在中文和英文之间切换。报告、表格和图的语言跟随创建分析时的界面语言，并记录在该次分析的配置中；之后切换界面语言不会改变已有结果的语言。
- 修复：LGCM“载入模拟示例”和读取数据列时报错 unknown option "-values"（被试ID列、长表波次列下拉框未正确创建），并新增回归测试。
- 新增 GPL-3.0 许可证、第三方组件许可证说明、面向用户的 README 和锁定依赖版本。
- 新增 Mac/Windows 构建脚本、Inno Setup 安装程序脚本和 GitHub Actions 自动构建。
- 原 README 内容移至 docs/v0.4详细说明与统计边界.md。
- DSEM 新增“随机效应协方差”设定：默认自由估计随机截距与随机斜率之间的全部协方差（McNeish & Hamaker, 2020 的默认设定）；也可选择固定为 0 的简化模型。方法和结果文字写明所用设定。0.5.0 之前的分析按原设定（固定为 0）重新读取。
- 修复：完整读取 Mplus 的多行警告。此前跨行的警告只保留首行，导致 LGCM 在“潜变量协方差矩阵（PSI）非正定”时仍显示“必要自动检查通过”；现在此类警告会阻止生成结论。MLM 和 DSEM 报告会列出完整警告文字，有警告时不再只写“检查通过”。
- 修复：LGCM 标准化结果中 Mplus 无法计算而打印的 999 现导出为缺失值，不再当作数值。
- 修复：Windows 上命令行输出中文时报编码错误。
- 修复：CLPM 出现负方差，或 Mplus 报告非正定矩阵、标准误不可计算、未收敛时，停止生成结论（与 RI-CLPM 一致）；LGCM 输出缺少 STDYX 标准化结果时不再判为可发表。
- 新增“如何引用”：README、CITATION.cff、首页“如何引用”按钮（可复制）和导出报告包中的 HOW_TO_CITE.txt；DOI 和论文为占位，待存档和发表后更新。
- 新增首页“新手指南”：第一次启动时自动弹出，之后可随时从首页底部打开；五步上手，与使用手册 3.1 一致。
- 使用手册按分析方法重新分章：第1–3章为选方法、安装和通用操作，第4–8章依次为 CLPM、RI-CLPM、LGCM、DSEM、MLM，第9章起为各方法共用内容。
- 新增英文版使用手册（LongPsych_User_Manual），英文界面的“使用手册”按钮打开英文版；手册改用常见字体。
- 界面帮助和报告中“涉及边界”等术语改为直白说法（例如“被检验的方差不能小于0，普通卡方差异p值不准确”）。
- 已知局限：导入外部 Mplus 输出时，DSEM、CLPM、RI-CLPM 不核对输出中回显的语法是否与本次冻结模型一致（LGCM、MLM 会核对）；DSEM 不自动读取 TECH8 的 PSR，也不检查个体内负方差，须在“审核与导出”中人工核查；LGCM 在 Mplus 把极小方差的标准误按三位小数打印为 0.000 时会保守地停止生成结论；同时运行多个 Mplus 8.3 进程可能导致 Mplus 退出时崩溃，LongPsych 会拒绝这些运行，请逐个运行。

# 2026-10-23 MLM 日记多层模型

- 新增日记多层回归、随机斜率回归与 1-1-1 固定斜率中介，附独立模拟示例；三种模式均以 Mplus 8.3 实际运行核对。

# 2026-10-06 LGCM Sprint 1

- 新增单构念连续总分 LGCM（3–8 波，截距/线性/二次），支持真实时间、候选模型并行运行、参数表、观察均值与预测曲线、PNG/SVG 导出。

# 2026-10-06 RI-CLPM增量更新

- 新增连续总分RI-CLPM注册插件、Mplus语法、解析验证、方差表、报告及图形。
- 首页/工作台支持模型切换和CLPM映射复用。
- 增加四波模拟数据、真实Mplus输出回归样例及自动测试。
- 保留v0.4中介bootstrap简写输出解析修复。

# v0.4 · CLPM publication workflow preview

新增2–4构念、2–6波CLPM及七步界面；Excel/CSV与宽/长表；连续题项纵向等值性；协变量；ML+bootstrap指定三波中介；论文表、PNG/SVG路径图、HTML/Markdown草稿；RI-CLPM交接草稿。保留DSEM数值回归。未进行实际Mplus或桌面操作验收，详见CLPM_REFERENCE_AND_VALIDATION.md。

# v0.3.0 变更记录

## A01独立修复

旧prepare在原始DataFrame上写入sid列。现改为从选定时间/X/Y列复制模型矩阵后，单独插入内部sid列，不改动源DataFrame。模型统计公式和语法不变。X、Y、原始ID、时间列分别叫sid的4种测试均与未改列名的模型数据一致。此修复在原本受影响的数据上会改变错误结果，这是预期纠错；其他输入输出通过回归对照。

## 架构迁移

新增longpsych/core的contracts、registry、io、project、mplus、workflow、export；新增DSEMPlugin及bootstrap；旧pipeline保留在模型legacy目录；窗口调用兼容CLI后进入Core。Core没有根据DSEM参数名称作分支判断，统计解析仍由插件负责。

接口采用legacy_bundle能力，明确旧流程仍合并。generate_syntax/tables/figures/methods返回prepare已有产物，不重复运行整套分析。generate_results委托旧report一次。

prepare/fit/report/all命令保留，新增estimate继续已准备运行。fit与原版一样准备后估计，all还会报告。程序代码、配置、输入和语法加入校验；已有项目不会被prepare静默覆盖。

## 运行管理变化

原始CSV复制为data/input.csv，冻结analysis_spec.json；project_manifest.json保存状态、历史、输入哈希、代码哈希、插件版本、环境、产物及错误。整个项目移动后内部快照仍可使用。用户手工导入的输出标external_unverified；本进程生成并绑定的输出标internal_bound，明确不是诊断合格或软件身份认证。

报告前解析器仍要求正常终止、预期区间和4条参数。Core记录结构化参数并保留组内含义与Mplus组间输出节的区别。报告增加来源说明，未修改后续统计文字。Mplus警告抽取仍有限，不等于自动评审。

## 保留限制

只含一个DSEM插件；旧项目目录不自动转换；真实Mplus与桌面UI未验证。依赖仍采用范围安装，实际版本记录在manifest；后续发布应加入锁定环境与跨平台测试。
