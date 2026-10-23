# CLPM v0.4 参考核对与验收边界

日期：2026-10-05。此文档描述实现及检查，不宣称统计引擎已获独立验证。

## 应用论文

Shao, X., Xie, R., Wang, W., Chen, Y., Ding, W., & Li, W. (2026). The Bidirectional Longitudinal Relationships between Self-Compassion, Peer Attachment, and Prosocial Behavior in Chinese Children. Journal of Youth and Adolescence, 55, 660–673. https://doi.org/10.1007/s10964-025-02254-0

核对用户提供的`23-s10964-025-02254-0.pdf`全文，及印刷页666的表格版面。用它指导三构念映射、报告分区、表格类型、三波间接效应和CLPM/RI-CLPM交接，不复制其数值作为示例估计。

值得保留在知识库中的审阅记录：

- Table 2 configural与metric的RMSEA显示为.030与.031，ΔRMSEA列却为.013；与所列值的差不一致，不能当作标准计算范例。LongPsych从实际输出重新计算差值。
- Table 2的CFI约为.81–.82。相对变化小不等于绝对拟合良好；界面不自动宣告“等值通过”。
- 论文使用EM处理部分缺失，并报告1000次bootstrap及偏差校正区间。本版选择似然缺失处理、可设重抽样次数和百分位区间，明确标注差别。
- 论文文本的部分拟合及路径描述需要结合原始语法/补充材料进一步核实。本版不是该论文的复现；未取得作者原始数据和分析代码。

## 技术来源

1. Mplus User's Guide Chapter 17: MODEL, MODEL INDIRECT语法。
   https://www.statmodel.com/HTML_UG/chapter17V8.htm
2. Chapter 18: 输出与标准化、bootstrap置信区间。
   https://www.statmodel.com/HTML_UG/chapter18V8.htm
3. Chapter 14: 连续指标configural/metric/scalar的载荷、截距和因子均值识别原则。
   https://www.statmodel.com/HTML_UG/chapter14V8.htm
4. Chapter 16: 分析选项。BSEED属于Bayes链，未作为本版bootstrap种子写入。
   https://www.statmodel.com/HTML_UG/chapter16V8.htm
5. Mplus官方Book Example 2.1与2.5 Part 2：核对ML/MLR的ON、WITH、STDYX和间接效应/置信区间区段，以及请求/成功bootstrap次数格式。
   https://www.statmodel.com/mplusbook/chap2/ex2.1.html
   https://statmodel.com/mplusbook/chap2/ex2.5_Part2.html

本版CFA为手工构建的单组纵向模型，不将多组自动等值性命令误用到纵向宽表。同题跨时残差相关可配置，跨构念/跨时因子相关自由估计。连续题项处理、首题选择、局部拟合与partial invariance仍需审阅。本版不自动修正不变性违背。

## 已实现检查

- 独立CLPM注册与DSEM回归；CSV/Excel快照；宽/长表等价性；重复ID、非数值、协变量缺失排除。
- 3构念3波18条滞后、9条同期协方差；4构念6波80条滞后、36条同期协方差；协变量预测范围。
- 连续题项configural/metric/scalar识别约束和相同题目跨时残差。
- ML/MLR区段解析，标准化和非标准化分开，直接读取95%CI；bootstrap来源格式检查。
- 合成输出端到端报告、饱和模型提示、源标记、图表导出及不导出原始数据。
- Tcl无显示环境下GUI配置→后端的映射一致性；这是配置测试，不是桌面操作测试。
- 模拟执行器测试测量三个阶段和Δ指标。该执行器不是Mplus，不证明语法估计成功。

详细成功/失败记录见test_results.txt与test_clpm_results.txt。图形结构预览已人工查看；系数图为根据合成格式生成的渲染检查，不是估计结果。

## 仍需实机验收

- 用授权Mplus分别运行：2构念2波、3构念3波、4构念6波；MLR、ML、带缺失/协变量、等值路径、题项CFA三模型、指定间接效应bootstrap。
- 与人工审定的Mplus输出逐项对照拟合、直接/间接效应、标准化、CI、样本数和成功bootstrap数。
- Windows/macOS实际点选、窗口布局、中文字体、Mplus路径选择、图形保存、导出与重新打开。
- 更大规模项目性能、更多Mplus输出版本的兼容性。

2026-10-06更新：RI-CLPM已提供独立估计器、个体内中介与报告，详见[RI-CLPM使用与验证](RI_CLPM使用与验证.md)。仍不提供CLPM vs RI-CLPM自动差异检验或跨模型优劣结论。
