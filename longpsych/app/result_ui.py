"""Shared result navigation and review workflow for all model families."""
from ..i18n import tr,trf
from pathlib import Path
import json
import tkinter as tk
from tkinter import ttk,messagebox
from .common_ui import readable_text,set_document,table,fill_table,scroll_form

RESULT_PAGES=(tr('概览'),tr('表格'),tr('图形'),tr('报告'),tr('技术详情'))
REVIEW_PAGES=(tr('自动检查'),tr('人工审核'),tr('报告导出'))
LABELS={'measurement':tr('测量质量与跨波可比性'),'missingness':tr('缺失模式与缺失机制'),'covariate_coding':tr('协变量编码和作用范围'),'time_spacing':tr('测量间隔与约束依据'),'identification':tr('模型识别与样本信息量'),'estimation_warnings':tr('原始输出警告与不适当解'),'bootstrap_success':tr('实际 bootstrap 次数与区间稳定性'),'multiplicity':tr('多重检验与预先指定路径'),'fit_residuals':tr('整体拟合与残差'),'noncausal_interpretation':tr('研究局限与非因果措辞'),'measurement_comparability':tr('量表计分与跨波测量可比性'),'missingness_MAR':tr('缺失机制及 MAR 假设依据'),'sample_information':tr('样本信息量与有效波次'),'fit_and_residuals':tr('模型拟合、残差和不适当解'),'time_units':tr('时间单位、间隔与截距参考点'),'trace_plots':tr('链轨迹、混合与后验形态'),'psr':tr('TECH8 与收敛诊断'),'longer_run':tr('增加迭代后的参数稳定性'),'priors':tr('先验设定与敏感性检查'),'time_structure':tr('时间网格、漏测位置与滞后含义'),'stationarity':tr('趋势与平稳性'),'model_fit':tr('残差或后验预测检查')}

TITLES={'table0_demographics':tr('Table 0 · 人口学'),'table1_publication':tr('Table 1 · 描述统计'),'table1_pairwise_n':tr('Table 1 · 逐对有效人数'),'table2_measurement':tr('Table 2 · 测量质量'),'table3_model_fit':tr('Table 3 · 模型拟合'),'table4_direct_effects':tr('Table 4 · 直接效应'),'table5_indirect_effects':tr('Table 5 · 中介效应'),'table6_variance_components':tr('Table 6 · 方差分解'),'table1_sample':tr('Table 1 · 样本信息'),'table2_descriptives':tr('Table 2 · 描述统计'),'table3_model_comparison':tr('Table 3 · 模型比较'),'table4_growth_parameters':tr('Table 4 · 增长参数'),'table1_demographics':tr('Table 1 · 人口学'),'table3_lag_effects':tr('Table 3 · 滞后效应'),'report_zh':tr('完整报告'),'participants_zh':tr('样本说明'),'methods_zh':tr('方法'),'results_zh':tr('结果'),'captions_zh':tr('图注'),'figure1_growth':tr('Figure 1 · 观察均值与预测曲线'),'figure1_completion':tr('Figure 1 · 完成率'),'figure2_series':tr('Figure 2 · 时间序列'),'figure3_lag_effects':tr('Figure 3 · 滞后效应'),'figure2_paths':tr('Figure 2 · 路径图')}
TITLES.update({'table2_effective_waves':tr('Table 2 · 有效波次'),'table2_quality':tr('Table 2 · 数据质量'),'table3_fit':tr('Table 3 · 当前模型拟合'),'table5_reliability':tr('Table 5 · 题项信度'),'table5_stability':tr('Table 5 · 跨波稳定性'),'table_figure1_predictions':tr('附表 · 曲线预测值')})
TITLES.update({'table1_mlm_sample':tr('Table 1 · 多层样本'),'table1_mlm_missing':tr('Table 1 · 缺失检查'),'table2_mlm_descriptives':tr('Table 2 · 描述统计'),'table3_mlm_steps':tr('Table 3 · 分步模型'),'table4_mlm_parameters':tr('Table 4 · 多层参数'),'table5_mlm_indirect':tr('Table 5 · 间接与总效应'),'figure1_mlm_effects':tr('Figure 1 · 多层效应及区间'),'figure2_mlm_mediation':tr('Figure 2 · 多层中介路径图')})
def artifact_title(path):
    return TITLES.get(path.stem,path.name)

def pages(parent,names):
    book=ttk.Notebook(parent);book.pack(fill='both',expand=True,pady=8);frames={}
    for name in names:
        frame=ttk.Frame(book,padding=10);book.add(frame,text=name);frames[name]=frame
    return book,frames

def artifacts(folder,category):
    if not folder or not Path(folder).is_dir():return []
    root=Path(folder)
    if category==tr('表格'):return sorted(root.glob('table*.csv'))
    if category==tr('图形'):return sorted(root.glob('figure*.png'),key=lambda p:(p.name!='figure2_mlm_mediation.png',p.name))
    if category==tr('报告'):return [root/n for n in ('report_zh.md','participants_zh.md','methods_zh.md','results_zh.md','captions_zh.md') if (root/n).exists()]
    return [root/n for n in ('model.inp','model.out','mplus_process.log') if (root/n).exists()]

class ResultsStudio:
    def __init__(self,parent,source):
        self.source=source;self.book,self.pages=pages(parent,RESULT_PAGES);self.views={};self.figures=[]
        self.overview=readable_text(self.pages[tr('概览')])
        for name in RESULT_PAGES[1:]:
            f=self.pages[name];bar=ttk.Frame(f);bar.pack(fill='x');choice=ttk.Combobox(bar,state='readonly',width=54);choice.pack(side='left',fill='x',expand=True)
            ttk.Button(bar,text=tr('刷新结果'),command=self.refresh).pack(side='left',padx=8)
            body=ttk.Frame(f);body.pack(fill='both',expand=True,pady=8)
            self.views[name]={'choice':choice,'body':body,'files':[]}
            choice.bind('<<ComboboxSelected>>',lambda e,n=name:self.show(n))
        self.refresh()
    def refresh(self):
        root=self.source();folder=Path(root) if root else None
        content=tr('# 结果概览\n\n尚未选择运行。请先运行分析或打开已有分析。')
        if folder:
            content=tr('# 结果概览\n\n当前结果：')+folder.name+tr('\n\n请依次查看表格、图形和报告，再前往“审核与导出”。\n\n')
            for name in ('results_zh.md','participants_zh.md'):
                if (folder/name).exists():content+=(folder/name).read_text(encoding='utf-8-sig');break
            else:content+=tr('尚未生成结果报告，已准备的表格或语法可在相应分类查看。')
        set_document(self.overview,content)
        for name,v in self.views.items():
            old=v['choice'].get();v['files']=artifacts(folder,name)
            if name==tr('表格') and folder and (folder.parent.parent/'table3_model_comparison.csv').exists() and (folder/'lgcm_metadata.json').exists():
                v['files'].append(folder.parent.parent/'table3_model_comparison.csv');v['files'].sort(key=lambda p:p.name)
            names=[artifact_title(p) for p in v['files']];v['choice']['values']=names;v['choice'].set(old if old in names else (names[0] if names else tr('尚未生成')))
            self.show(name)
    def show(self,name):
        v=self.views[name];body=v['body']
        for child in body.winfo_children():child.destroy()
        path=next((p for p in v['files'] if artifact_title(p)==v['choice'].get()),None)
        if path is None:ttk.Label(body,text=tr('尚未生成此类结果。完成相应分析后点击刷新。')).pack(anchor='w');return
        try:
            if name==tr('表格'):
                import pandas as pd
                frame=pd.read_csv(path)
                if (path.parent/'lgcm_metadata.json').exists() or path.name=='table3_model_comparison.csv':
                    from ..models.lgcm.presentation import table_view
                    kind={'table1_sample.csv':'sample','table2_descriptives.csv':'descriptives','table3_model_comparison.csv':'comparison','table4_growth_parameters.csv':'parameters'}.get(path.name)
                    if kind:frame=table_view(frame,kind)
                ttk.Label(body,text=artifact_title(path)+tr(' · 横向滚动查看全部列')).pack(anchor='w');fill_table(table(body),frame)
            elif name==tr('图形'):
                from matplotlib.figure import Figure
                from matplotlib.image import imread
                from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg,NavigationToolbar2Tk
                fig=Figure(figsize=(8,5));ax=fig.add_subplot(111);ax.imshow(imread(path));ax.axis('off');fig.tight_layout(pad=0)
                canvas=FigureCanvasTkAgg(fig,master=body);canvas.draw();NavigationToolbar2Tk(canvas,body);canvas.get_tk_widget().pack(fill='both',expand=True);v['canvas']=canvas
            else:
                text=readable_text(body);content=path.read_text(encoding='utf-8-sig',errors='replace')[:120000]
                if name==tr('技术详情'):text.insert('end',content);text.configure(state='disabled')
                else:set_document(text,content)
        except Exception as e:ttk.Label(body,text=tr('无法预览：')+str(e),wraplength=800).pack(anchor='w')

class ReviewPanel:
    def __init__(self,parent,source,keys,export,open_folder,busy=lambda:False):
        self.source=source;self.busy=busy;self.book,self.pages=pages(parent,REVIEW_PAGES)
        f=self.pages[tr('自动检查')];ttk.Button(f,text=tr('刷新检查状态'),command=self.refresh).pack(anchor='w');self.summary=readable_text(f)
        f=scroll_form(self.pages[tr('人工审核')]);ttk.Label(f,text=tr('只勾选已完成且可接受的检查。人工记录不能覆盖自动失败，也不等于软件已验证。'),wraplength=800).pack(anchor='w',pady=8)
        self.variables={k:tk.BooleanVar(value=False) for k in keys}
        for k,v in self.variables.items():ttk.Checkbutton(f,text=LABELS.get(k,k),variable=v).pack(anchor='w',pady=6)
        ttk.Button(f,text=tr('保存审核记录'),command=self.save).pack(anchor='w',pady=12)
        self.note=tk.StringVar(value=tr('尚未保存。切换运行后会加载该运行的记录。'));ttk.Label(f,textvariable=self.note,wraplength=800).pack(anchor='w')
        f=self.pages[tr('报告导出')];ttk.Label(f,text=tr('导出报告文字、统计表和图形。报告包不含原始逐人数据或 ID 映射。\n导出不代表统计审核通过；请先查看自动检查并完成适用的人工审核。'),wraplength=800,justify='left').pack(anchor='w',pady=12)
        bar=ttk.Frame(f);bar.pack(anchor='w');ttk.Button(bar,text=tr('导出报告 ZIP'),command=export).pack(side='left',padx=5);ttk.Button(bar,text=tr('打开结果文件夹'),command=open_folder).pack(side='left',padx=5)
        self.refresh()
    def refresh(self):
        root=self.source();root=Path(root) if root else None;old={};status={}
        if root:
            if (root/'review.json').exists():old=json.loads((root/'review.json').read_text())
            if (root/'review_status.json').exists():status=json.loads((root/'review_status.json').read_text())
        for k,v in self.variables.items():v.set(old.get(k) is True)
        self.note.set(tr('已载入当前运行的记录。') if old else tr('当前运行尚无人工审核记录。'))
        failures=status.get('required_failures',[])
        text=tr('# 自动检查\n\n')
        if not status:text+=tr('尚未生成检查结果。请先完成估计并生成报告。')
        else:
            text+=(tr('必要检查未通过，不能据此生成合格结论。') if failures else (tr('必要自动检查未发现阻断项，仍需人工审核。') if status.get('publishable') is True else tr('已生成检查记录，仍需核查原始输出和模型诊断。')))
            text+=tr('\n\n完整收敛检查：')+(tr('已记录自动验证。') if status.get('automatic_convergence_verified') else tr('尚未自动验证；正常结束不等于全面收敛。'))
            if failures:text+=tr('\n\n## 阻断项\n')+'\n'.join('• '+str(x) for x in failures)
            text+=tr('\n\n## 待核查项目\n')+'\n'.join('• '+LABELS.get(i.get('id'),i.get('id',tr('检查项'))) for i in status.get('items',[]))
        if root and (root/'analysis_result.json').exists():
            result=json.loads((root/'analysis_result.json').read_text());diag=result.get('diagnostics',{})
            text+=tr('\n\n## 估计记录\n• Mplus 正常结束：')+(tr('是（仍需检查诊断）') if diag.get('normal_termination') else tr('未确认'))
            for key,label in [('bootstrap_requested',tr('请求 bootstrap 次数')),('bootstrap_completed',tr('实际完成 bootstrap 次数'))]:
                if diag.get(key) is not None:text+='\n• '+label+tr('：')+str(diag[key])
            warnings=diag.get('warnings',diag.get('warning_lines',[]))
            if warnings:text+=tr('\n\n## 输出警告\n')+'\n'.join('• '+str(w) for w in warnings)
        text+=tr('\n\n人工审核记录：')+str(sum(v.get() for v in self.variables.values()))+' / '+str(len(self.variables))+tr(' 项已由研究者勾选。勾选不表示独立验证。')
        set_document(self.summary,text)
    def save(self):
        try:
            if self.busy():raise ValueError(tr('请等待当前任务结束。'))
            root=self.source()
            if not root:raise ValueError(tr('请先选择已有运行。'))
            from ..core.project import Project
            from ..core.io import write_json
            project=Project(root)
            with project.lock():
                write_json(Path(root)/'review.json',{k:v.get() for k,v in self.variables.items()});project.update(artifacts=project.collect())
            self.note.set(tr('人工审核记录已保存；如需更新报告中的审核文字，请重新生成报告。'))
        except Exception as e:messagebox.showerror(tr('无法保存审核'),str(e))
