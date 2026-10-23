> 2026-10-06增量说明：以下保留早期版本的验证/设计记录。当前新增的RI-CLPM功能及实际Mplus验证详见[RI-CLPM使用与验证](RI_CLPM使用与验证.md)。

# LongPsych 架构设计与迁移方案 v0.1

日期：2026-10-05。交付类型：源码审查与设计文档；不代表重构已完成。

## 1. 本轮结论与范围

以现有 DSEM 窗口版为第一个插件建立 LongPsych 是可行的。先引入统一项目、运行状态、数据映射、结果契约，再将现有分析流程通过兼容适配器接入。不要一次性拆成多个独立服务，也不要在本次迁移中增加统计模型。

本轮实际完成：读取已保存的窗口版源码；重跑6项原有测试；用临时数据复现1项数据覆盖缺陷；制定 Core 与插件边界、目录迁移、接口、证据结构和验收方案。没有移动、修改或重写现有分析代码，没有新增可执行的 LongPsych 插件。上传的主题论文未在本轮逐篇抽取，不把文献库设想描述为已经完成的证据库。

“分析结果不变”的可操作定义：对于经过确认的有效输入，迁移前后数据编码、Mplus语法、参数映射、表格数值和报告结论不变；文件位置、运行时间、软件路径等元数据允许按明确规则变化。发现的既有缺陷应另立修复任务，不能将错误结果作为必须保留的正确基线。

## 2. 审查依据与当前能力

审查基线为 DSEM_Knowledge_Base_UI_v0.2.zip，保存版本0。

源包SHA-256：`6ce84b11055d3bc93f4d7d7294043990300e8ef564fde6c3c3cef770c1a2137a`。

| 源文件 | 实际内容 | 迁移判断 |
|---|---|---|
| dsem_v1/pipeline.py（245行） | 读取、校验、prepare、限定Mplus解析、report、命令行调度 | 核心耦合点；按职责渐进拆分 |
| dsem_v1/gui.py（269行） | Tk窗口、字段映射、人口学、项目恢复、运行日志、核查勾选 | 保留交互入口，逐步改为调用应用服务 |
| dsem_v1/launch.py | 依赖检查与启动 | 属于应用启动，不属于DSEM |
| dsem_v1/make_demo.py | 模拟CSV及配置生成 | 保留为DSEM示例；不等同于功效或参数恢复模拟 |
| test_pipeline.py、test_gui_config.py | 共6项测试 | 保留；补上真正的迁移对照测试 |
| config.json、MODEL_AND_REVIEW.md等 | 现有设置与模型说明 | 作为兼容格式和模型规范来源 |

已有：CSV长格式；被试与计划时点映射；人口学描述；双变量连续型VAR(1)；4条随机滞后斜率；Mplus运行入口；4条群体平均滞后系数的文本解析；CSV、PNG、中文Markdown输出；人工核查记录；数据哈希与部分环境信息。

尚未具备：通用插件注册、真实模型推荐、结构化文献证据、自动收敛判断、完整参数解析、Word导出、项目导出器、LGCM/CLPM/RI-CLPM。现有Mplus解析只支持特定英文Bayesian输出格式；不能直接命名为“所有模型通用解析器”。

本次6项原有测试全部通过，耗时约1.9秒。它们覆盖重复ID时点拒绝、人数与时间缺口、合成输出解析及报告、表单转换、无效映射与范围。没有实际Mplus估计、桌面窗口验收、参数恢复或功效验证；测试通过不说明这些环节已经验证。

## 3. 发现的问题与处置顺序

| 编号 | 发现及代码依据 | 影响 | 处置 |
|---|---|---|---|
| A01 | prepare() 写入 `d['sid']`，没有隔离用户同名列 | X或Y名为sid时被覆盖成内部编号；已复现 | 后续首个独立修复；修复前禁止将同名列作为正式分析输入 |
| A02 | prepare() 同时做数据检查、统计、绘图、语法、方法与图注 | 无法独立验证或替换组件 | 先适配，后抽取；每次只迁移一类产物 |
| A03 | report() 同时解析、核查、制表、画图、拼接报告 | 检查状态与结果展示相互耦合 | 结构化结果与审核记录先分开 |
| A04 | 数据与配置有哈希比对，但导入的model.out没有与本次inp/dat绑定 | 手工拷入其他运行的输出可能误配 | 设计输出来源状态；外部输出不能默认为已验证 |
| A05 | prepare要求每变量至少2次观测；<20次仅被列入short_series_ids | 这些实现检查不能代表统计适用性或功效结论 | 保留旧行为；新资格检查明确“软件支持”与“方法适用性待评估” |
| A06 | review.json仅8个布尔项；warning只抽取包含关键词的单行 | 勾选不是诊断证据，警告上下文可能丢失 | 记录核查者、时间、证据位置、状态；保留完整原始输出 |
| A07 | 项目使用绝对路径，移动后load_project拒绝；原始数据无受管快照 | 项目难以迁移与复现 | 新manifest用项目内相对路径和哈希，旧项目经显式导入转换 |
| A08 | requirements为版本范围；manifest仅哈希pipeline.py | 未记录整个代码与依赖组合 | 增加应用/插件/渲染器版本与完整依赖快照 |
| A09 | 每次prepare/all均新建文件夹；无独立项目与run对象 | 迭代、加倍链长、重新排版不易区分 | 引入project / analysis / run / render四层身份 |

A01复现：仅把模拟数据status列改名为sid，其余模型与数值不变。原始X第一条为3.288106025023606，生成model.dat的X第一条变为1.0，且全部X等于内部sid。此复现只写临时目录，未改源文件。修复应通过独立新版本记录“输出变化来自数据覆盖修复”，不与结构重构混为一谈。

A04、A06等为源码审查得到的边界风险，本轮没有将每一项扩展成实际故障测试。没有擅自修复这些行为。

## 4. 架构边界

采用单个本地Python应用、进程内模型插件、单独Mplus子进程。现阶段保留Tk窗口；插件不依赖Tk对象。Core通过注册表获取插件，不在业务流程里写 `if model == dsem` 分支。

```mermaid
flowchart TD
 U["窗口 / 命令行"] --> C["Core：项目与运行编排"]
 C --> P["ModelPlugin 契约"]
 P --> D["DSEM 插件"]
 P -.-> F["未来模型插件"]
 C --> M["Mplus 执行与原始输出"]
 C --> E["证据规则与审核记录"]
 C --> R["表图、报告与导出"]
```

| Core组件 | 负责 | 模型插件提供 |
|---|---|---|
| Project manager | 创建/打开项目、分析配置快照、运行状态、版本与哈希 | 模型ID、版本、配置迁移信息 |
| Data importer | 读取文件、保留原始列名与数据类型、输入登记 | 支持的数据布局和类型约束 |
| Variable mapper | 将界面选择映射成语义角色 | 角色定义，如ID/time/X/Y或多波列组 |
| Data checker | 通用结构检查、结构化问题输出 | 模型专属适用性与时间结构检查 |
| Model registry | 注册、列出、查找、校验接口版本 | 插件元信息与能力声明 |
| Mplus interface | 工作目录、启动进程、日志、退出码、文件哈希 | 语法、数据导出规范、可支持的软件配置 |
| Output parser服务 | 读取原始文件、定位输出节、选择解析器、记录来源 | 参数语义映射、模型专属解析与支持边界 |
| Table engine | CSV及未来文档表格渲染、精度、表注 | 表格数据、单位、分母、参数含义 |
| Figure engine | 统一主题、尺寸、文件格式、图注位置 | 图结构、数据、路径层级及显示选项 |
| Report engine | 拼接段落、语言模板、来源和状态标签 | 方法与结果的结构化内容 |
| Evidence engine | 检索版本化证据、应用条件、出处与规则追踪 | 模型证据包与模型专属条件 |
| Reviewer checker | 执行检查、收集证据、计算适用项完成状态 | 专属检查规则、缺失项解释 |
| Export manager | 打包选定产物、文件清单、来源与校验和 | 可导出的插件产物声明 |

两个边界尤其重要：通用解析器不猜测AX/XY等参数是什么；DSEM插件解释它们。表图引擎不重新计算模型系数；它只消费已经有来源的结构化结果。

## 5. 目标目录（设计，不是本轮创建的运行软件）

| 目标位置 | 主要内容 |
|---|---|
| longpsych/app/ui/ | 保留Tk页面，逐步使用插件字段描述生成模型设置 |
| longpsych/core/contracts.py | 数据、配置、结果、证据和产物契约 |
| longpsych/core/project.py、registry.py、workflow.py | 项目、插件发现和运行状态机 |
| longpsych/core/data/ | importer、mapper、通用checks |
| longpsych/core/mplus/ | runner、raw_output、输出来源校验 |
| longpsych/core/rendering/ | tables、figures、report、export |
| longpsych/core/evidence/ | records、rules、review、synthesis |
| longpsych/models/dsem/ | plugin、eligibility、data_check、configuration、syntax_generator、output_parser、tables、figures、reporting |
| longpsych/models/dsem/legacy/ | 首阶段保存当前pipeline的兼容实现 |
| knowledge/dsem/ | definition、eligibility、workflow、reporting、papers、figures及证据版本清单 |
| knowledge/schema/ | PaperRecord、RuleRecord、EvidenceSnapshot数据结构 |
| tests/legacy/、tests/contracts/、tests/regression/ | 旧测试、契约测试、迁移对照 |
| examples/dsem/ | 模拟数据、演示配置；与真实项目隔离 |
| projects/ | 用户项目；不进入程序发行包或源代码仓库 |
| docs/ | 架构决策、支持矩阵、版本迁移和验证记录 |

LGCM、CLPM、RI-CLPM目前只保留在路线图，不注册空插件、不显示为可用模型。新增模型时增加插件与证据包并通过契约测试；如果真的产生新的通用能力，允许通过版本化契约扩展Core，而不是承诺Core永远不能改。

## 6. 插件接口与8组件的对应

接口v1采用显式对象输入/输出。插件内统计函数不直接修改GUI、不自动覆盖文件。由Core的ArtifactWriter统一写入本次运行目录。首阶段适配器例外：旧prepare/report保留原来的文件副作用，但只能调用一次，并登记其产物。

| 组件/接口 | 输入 | 返回及要求 |
|---|---|---|
| get_model_info() | 无 | ModelInfo：id、version、api_version、估计器、布局、能力、已验证平台/软件范围 |
| check_eligibility(profile, spec) | 数据概况、拟分析配置 | EligibilityResult：supported/unsupported/needs_review；每条理由可追溯 |
| check_data(dataset, spec)〔新增必要接口〕 | 实际数据、配置 | ValidationResult：阻断错误、提示、待人工核查，不更改原数据 |
| get_required_inputs() | 无 | InputSchema：角色、类型、标签、是否多选、帮助文本、验证规则 |
| get_default_settings() | 无 | ModelSettings：默认值及来源；默认值不等于统计建议 |
| prepare_data(dataset, spec)〔新增必要接口〕 | 通过检查的数据与配置 | PreparedData：模型矩阵、列映射、缺失标记、时间网格、排序及处理日志 |
| generate_syntax(spec, prepared) | 已冻结配置、处理数据元信息 | SyntaxArtifact：文本、变量别名映射、语法版本；不启动Mplus |
| parse_output(raw_output, context) | 原始输出、本次配置/语法/版本 | AnalysisResult：参数、诊断、拟合、原文位置、不支持节与警告 |
| generate_tables(result, context) | 结果和数据描述 | TableSpec列表：列、行、单位、分母、注释、证据引用 |
| generate_figures(result, context) | 同上 | FigureSpec列表：绘图类型、数据映射、置信/可信区间及图注 |
| generate_methods(context) | 实际设计/设置/软件版本及来源 | ReportSection：已知事实、计划设置、待补项分别标识 |
| generate_results(result, context) | 实际解析结果与核查状态 | ReportSection：数值只引用参数记录，不从自由文本猜测 |
| run_reporting_check(context, evidence) | 结果、记录、适用规则 | ReviewResult：逐项状态、严重度、来源、下一步 |

增加check_data与prepare_data，是因为用户提出的11个接口尚未覆盖实际校验与模型矩阵准备。接口统一的是“职责和格式”，不是强迫所有模型都必须提供同一种表格、拟合指标或参数。

输入模式至少区分long、wide和需要显式转换的情况；每个变量必须有measurement_level，而不仅是列名。需要潜变量指标时由相应插件声明条目组，不给当前DSEM暗中添加潜变量测量模型。

## 7. 结构化结果的最小要求

AnalysisResult包含run_id、model_id/version、estimator、parser_version、raw_output_hash、termination_status、parameters、fit_statistics、diagnostics、warnings、unsupported_sections、provenance。

每个Parameter至少记录：parameter_id、source/target角色、lag、substantive_level、mplus_section、parameter_type、estimate、estimate_kind、uncertainty_kind、posterior_sd或SE、lower/upper、interval_type、interval_level、standardization、source_location。

对当前DSEM，AX/AY/XY/YX是个体内滞后关系的群体平均随机斜率，虽然它们的均值在Mplus的Between Level里输出。必须同时存“统计含义所属层级”和“原文所在输出节”，不能因为位于Between Level便把XY解释为个体间效应。

当前Estimate只保留为软件报告的点估计，除非输出明确支持才标记median/mean。Lower 2.5%与Upper 2.5%对应当前解析器的95%等尾可信区间；不替换为HDI或频率学置信区间。字段one_tailed_p不直接写成常规显著性p值。未解析参数标为not_extracted，不填0，也不推断不存在。

结果来源分为internal_verified、external_verified、external_unverified。后两者要求保留导入来源说明；仅有“正常终止”或相同文件名不能验证输出归属。首版可通过核对输出中的输入指令和绑定清单提高可信度，但不能假装验证了缺失的原始数据来源。

## 8. 项目与运行状态

Project是研究容器；AnalysisSpec是一个冻结的模型配置；Run是一次实际估计/准备执行；Render是基于既有结果的一次表图报告生成。重新配色或翻译不创建新的估计结论，改变数据或模型则创建新AnalysisSpec/Run。

状态按顺序为draft、validated、prepared、awaiting_estimation或running、estimated、parsed、rendered。任意执行步骤可转failed并保留错误和已有产物。核查状态作为独立属性，不把“rendered”当成“模型正确”，不把进程退出码0当成“估计成功”。

Manifest至少包含：schema_version；project/analysis/run ID；应用/插件/解析器/知识库版本；输入与处理数据哈希；配置和语法哈希；变量映射；时间定义；缺失规则；请求的估计设置；实际软件版本与实际迭代信息（未知则null）；参数与产物索引；执行日志；导入输出来源状态；人工核查记录；迁移前版本。

原始数据与ID映射默认留在本机受限项目目录。导出分别提供“报告包”和“完整复现包”；界面明确列出将包含的数据。完整包包含原始数据和映射表时由用户主动选择，不因“一键导出”默认带走PRIVATE文件。

## 9. 文献知识库与规则：修订原方案中的过度简化

应区分三件事：软件当前支持什么、方法学证据支持什么、应用文献常见什么。文章使用频率不能直接决定“必须报告”，期刊影响力也不能替代方法适用性判断。原方案中的“推荐波数4”“25篇中23篇报告”等在没有证据核实前只视为示例，不能写入运行规则。

PaperRecord至少包括：paper_id、标题/作者/年份/DOI、paper_type、全文版本哈希、模型及变体、样本/时点/间隔、变量类型、估计器、缺失处理、测量模型、报告项目、敏感性分析、限制、页码/表号/段落定位、提取者与复核状态。字段区分reported、explicitly_absent、not_found、not_applicable，避免把没找到当成没做。

RuleRecord至少包括：rule_id/version、适用模型版本、估计器与数据设计条件、检查谓词、required/recommended/optional级别、依据类型、引用记录与页码、人工审核状态、例外条件、动作、修订日期。工程约束注明implementation；方法规则注明methodological；应用习惯注明application_practice。

例如“本插件仅支持两个连续结局”属于实现约束，可以阻断当前插件；它不能被写成“DSEM在理论上只能有两个变量”。当前T<20提示来自代码实现，不能升格为普适最低测量次数。

文献综合必须保留检索范围、纳入排除标准、去重、适用分母和提取复核。频率仅在同一模型/估计器/适用条件中统计，不跨方法强行汇总。没有完成抽取时显示“证据尚未建立”，不能显示虚构百分比。

知识文件建议分为definition、eligibility、analysis_workflow、reporting_rules、table_specs、figure_specs、papers和evidence_snapshot。初始来源可登记旧包SOURCES.md为待核验来源目录，本轮不据此生成已审核的方法规则。

## 10. Reviewer Check与报告生成

检查状态统一为pass、fail、unknown、not_applicable；附automatic/manual来源、检查人、时间、证据位置、规则版本。旧review.json中true迁移为manual_pass_legacy，明确缺少附件证据；不能升级为自动已验证。false迁移为unknown，而不是直接认定模型错误。

若展示完成比例，分母只包括当前适用且已确定适用性的条目，unknown计为未完成；适用性本身未知的条目单列。显示“报告项目完成度”，不命名为“分析质量87%”，也不作为发表保证。

检查按插件和估计器启用：不强迫当前Bayesian DSEM输出CLPM常见的全部拟合指标；不对没有相应测量模型的分析机械标记“未做潜变量测量不变性”为错误。检查理由必须能定位具体规则，而非笼统写“依据高水平论文”。

第一版采用确定性段落模板。Methods读取实际设置与版本，Results读取结构化参数；招募、伦理、工具与信度信息缺失则留待补。准备阶段可生成“拟采用”的方法草稿；估计后根据实际记录更新，不能将设置的最小迭代次数写成实际运行次数。

LLM为后续可选解释层，默认不参与数值计算、参数选择或模型适用性裁决。若加入，保留模板/模型版本、输入事实清单、输出及人工修订记录；生成文本中的数值必须与参数记录逐项匹配。

图表可按模型控制显示路径，但默认保留已估计的主要路径。隐藏不确定或区间含零路径时图注明确过滤规则，并仍导出完整参数表，避免视觉呈现改变分析事实。

## 11. 逐文件迁移顺序

| 步骤 | 原位置 | 目标/策略 | 验收 |
|---|---|---|---|
| M0 基线冻结 | 当前完整ZIP、配置、模拟数据、原测试 | 保存只读参考；记录代码与依赖哈希 | 本轮已记录源码哈希并复跑测试 |
| M1 兼容适配 | pipeline.prepare/report/parse_mplus | DSEM LegacyAdapter委托旧函数；统一登记产物 | 同输入与合成输出的产物语义一致 |
| M2 项目与执行 | gui.start/worker/load_project及pipeline.main | Core project/workflow/mplus.runner；保留旧CLI转发 | 独立运行目录、错误传播、日志、旧项目导入可用 |
| M3 数据与配置 | build_config/load_data/prepare数据段 | 通用导入/映射 + DSEM data_check/prepare_data | ID、排序、缺失、时间网格、model.dat逐项一致 |
| M4 语法与解析 | prepare语法字符串、parse_mplus | DSEM syntax_generator/output_parser | model.inp字节一致；4参数名称方向与区间一致 |
| M5 表图与报告 | prepare/report其余部分 | 插件产出Spec，Core统一渲染 | CSV数值、图数据与中文结论一致 |
| M6 证据与核查 | 源SOURCES、MODEL_AND_REVIEW、review_dialog | 初始证据登记与人工核查迁移 | 未核验证据不执行硬规则；核查来源不丢失 |
| M7 导出与验收 | 当前目录式产物 | manifest驱动导出器、支持矩阵、发布记录 | 包可验证、路径可恢复、私人映射默认排除 |

M1暂时采用legacy_bundle能力：prepare只调用一次，所得表图方法通过现有文件登记，不为满足每个新接口而重复执行整套分析。逐项抽取时再切换为typed_specs能力。这避免表面上有11个接口、实际上每个接口都重复跑prepare的假模块化。

旧GUI表单暂保留，旧CLI命令prepare/fit/report/all也保留；内部逐步转发Core。不要同时更换统计实现、前端框架和所有文件格式。旧项目转换保存原settings.json并新建manifest，不覆盖原项目。

A01数据覆盖修复应作为独立变更，有专门失败用例及新版本说明。未经处理的同名输入不进入“正常输入的输出一致性”样本集，也不能默默改变现有代码后宣称纯重构。

## 12. 验收与发布门槛

| 层次 | 比较对象 | 通过标准 |
|---|---|---|
| 输入处理 | ID映射、排序、计划时点、缺失标记、model.dat | 同版本同环境下数值与导出文本一致；特殊列名独立修复测试 |
| 语法 | 完整model.inp | 初期字节一致，包括模型约束与估计设置 |
| 解析 | 同一原始.out交给旧/新解析器 | 4条参数映射、符号、点估计、区间与缺失状态一致 |
| 表格 | 人口学/描述/效应表 | 分母、缺失人数、列语义、数值和排序一致 |
| 图形 | 绘图输入、区间、轴标签、抽样ID | 语义一致；锁定渲染环境后才要求像素级一致 |
| 文稿 | 方法、结果、图表注释 | 数字及解释一致；版式变更单独记录 |
| 运行记录 | manifest、日志、哈希 | 允许路径/时间变化；其余差异逐项解释 |
| 外部输出 | 错模型、错误版本、异常结束、截断输出 | 明确拒绝或标为未验证，不默默生成确定性结论 |
| 真实Mplus | 经验证的inp/dat及软件环境 | 建立真实输出夹具、确认可运行和参数映射；未完成时标实验性 |
| UI | 本机Mac/Windows启动和任务流程 | 选数据、准备、错误提示、导入输出、查看结果、恢复项目可完成 |

“不改变统计逻辑”不等于要求两次贝叶斯重新估计得到逐位相同的结果。迁移比较首先固定同一个.out检验后处理；重新估计的比较需要控制软件/运行环境并评估Monte Carlo差异。本轮未进行任何真实重新估计。

新增契约测试使用不做统计计算的测试插件，验证Core不依赖DSEM列名和Bayes专有字段；这不等于新增LGCM模型。只有DSEM兼容流程和契约验收完成后，才以LGCM验证真正第二个模型的扩展性。

## 13. 下一阶段可执行任务单

第一批实现限定M0—M2：冻结参考包；添加Core数据契约、注册表、项目与执行服务；以LegacyAdapter接入现有DSEM；保留原入口；建立旧新对照报告。另开A01修复任务。该批完成时应能用同一模拟输入和同一合成.out经过Core得到与旧版一致的结果。

第二批为M3—M5：按数据、语法、解析、表图报告顺序抽取，每项都附对照结果。第三批为M6—M7及真实Mplus/桌面验收。当前不扩展LGCM，不宣传自动专家推荐或已建立高水平文献数据库。

本设计不承诺工具本身足以达到某一期刊的发表要求。后续工具验证研究可预先制定专家标注协议、模型推荐一致性、语法正确性、报告准确性和任务完成率指标；专家存在合理分歧时保留理由，而非只用单一专家答案计算“准确率”。

## 14. 本轮交付状态

完成源码审查、6项基线测试、A01复现、架构与迁移设计。设计中所有Core和插件接口均为待实现规范；没有把文件夹或接口名称冒充已经可用的功能。源包内容哈希将在交付前再次核对，确保本轮没有改动源代码、配置、模拟数据及原有产物。

交付前核验：源包内30个文件的SHA-256与审查前完全一致。本轮源代码及既有产物未发生变更。
