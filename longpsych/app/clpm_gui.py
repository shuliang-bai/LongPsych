from ..i18n import tr,trf,interface_language,using,run_language,localize_example
from .column_mapping import suggest,natural
from .result_ui import ResultsStudio,ReviewPanel
"""Seven-step Tk workbench. Statistical configuration requires no JSON editing."""
from pathlib import Path
import datetime,json,queue,threading,subprocess,sys,os
import tkinter as tk
from .common_ui import bind_choices,configure_window,return_home,readable_text,set_document,scroll_form,table,fill_table,open_manual
from tkinter import ttk,filedialog,messagebox
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from ..core.io import read_json,write_json,semantic_config,sha256
from ..core.workflow import Workflow
from ..bootstrap import registry
from ..core.project import Project
from ..core.export import export_report_package
from ..models.clpm.data import MODEL,validate
from ..models.riclpm.syntax import MODEL as RI_MODEL
from ..models.clpm.reporting import diagram
from .. import __version__
from ..runtime import RESOURCE_ROOT as ROOT,runs_dir,default_mplus

class CLPMApp:
    def __init__(self,root,on_back=None):
        self.on_back=on_back;self.poll_job=None
        configure_window(root)
        self.root=root;root.title(tr('LongPsych · CLPM / RI-CLPM · v')+__version__);root.geometry('1240x880');root.minsize(1050,720)
        self.v={};self.columns=[];self.constructs=[];self.indirect=[];self.demographics=[];self.active=None;self.busy=False;self.events=queue.Queue();self.canvas=None
        for k,v in {'model_kind':'CLPM','data':'','project':tr('我的CLPM研究'),'sample_type':'REAL DATA','layout':'wide','sheet':'0','id':'','wave_column':'','waves':'T1,T2,T3','times':'0,1,2','nconstructs':'3','missing':'-999','covariate_scope':'all','estimator':'MLR','bootstrap':'2000','seed':'20261005','mplus':default_mplus(),'output':str(runs_dir()),'decimals':'3','mean_sd':'separate','cfi_tolerance':'.01','rmsea_tolerance':'.015'}.items():self.v[k]=tk.StringVar(value=v)
        for k,v in {'measurement':False,'continuous_items':False,'uniqueness':True,'equal_ar':False,'equal_cross':False,'correlation_stars':True}.items():self.v[k]=tk.BooleanVar(value=v)
        header=ttk.Frame(root);header.pack(fill='x',padx=18,pady=12)
        ttk.Button(header,text=tr('← 返回首页'),command=lambda:return_home(self)).pack(side='left',padx=(0,12))
        ttk.Button(header,text=tr('使用手册'),command=lambda:open_manual(self.root)).pack(side='right')
        ttk.Label(header,text=tr('CLPM / RI-CLPM · 交叉滞后面板模型'),font=('',19,'bold')).pack(side='left')
        ttk.Label(root,text=tr('连续总分模型；RI-CLPM分离稳定个体间差异与个体内偏离，至少3波。实际估计需要Mplus。')).pack(anchor='w',padx=18)
        self.tabs=ttk.Notebook(root);self.tabs.pack(fill='both',expand=True,padx=14,pady=10)
        self.frames=[]
        for name in [tr('1 数据'),tr('2 变量映射'),tr('3 测量质量'),tr('4 模型设定'),tr('5 运行与拟合'),'6 Results Studio',tr('7 审核与导出')]:
            f=ttk.Frame(self.tabs,padding=14);self.tabs.add(f,text=name);self.frames.append(scroll_form(f) if len(self.frames)<4 else f)
        self.data_ui();self.mapping_ui();self.measure_ui();self.model_ui();self.run_ui();self.studio_ui();self.review_ui();self.model_changed()
        self.status=tk.StringVar(value=tr('可先载入三构念三波模拟数据，体验准备流程。'));ttk.Label(root,textvariable=self.status).pack(anchor='w',padx=18,pady=8)
        self.poll_job=self.root.after(150,self.poll);root.protocol('WM_DELETE_WINDOW',self.close)
    def show_help(self,section=None):
        path=ROOT/tr('docs/CLPM_RI_CLPM上手指南.md')
        content=path.read_text(encoding='utf-8')
        if section:
            start=content.index('## '+section);end=content.find('\n## ',start+3)
            content=content[start:end if end!=-1 else None]
        window=tk.Toplevel(self.root);window.title('LongPsych · '+(section or tr('上手指南')));window.geometry('900x720')
        bar=ttk.Frame(window);bar.pack(fill='x',padx=12,pady=8)
        ttk.Label(bar,text=tr('按研究问题和数据特征选择；提示值不等于自动通过。')).pack(side='left')
        ttk.Button(bar,text=tr('模块指南'),command=lambda:self.show_help()).pack(side='right')
        body=readable_text(window);set_document(body,content)
    def field(self,f,label,key,row,values=None,width=42):
        ttk.Label(f,text=label).grid(row=row,column=0,sticky='w',pady=5)
        w=ttk.Combobox(f,textvariable=self.v[key],values=values,state='readonly',width=width) if values is not None else ttk.Entry(f,textvariable=self.v[key],width=width)
        w.grid(row=row,column=1,sticky='w',padx=8,pady=5);return w
    def safe(self,fn):
        if self.busy:messagebox.showinfo(tr('任务运行中'),tr('请等待当前任务完成。'));return
        try:return fn()
        except Exception as e:messagebox.showerror(tr('请检查'),str(e))
    def data_ui(self):
        f=self.frames[0];bar=ttk.Frame(f);bar.pack(fill='x')
        for name,fn in [(tr('选择数据文件…'),self.choose),(tr('重新读取列名'),self.read_columns),(tr('载入模拟示例'),self.demo),(tr('打开已有分析…'),self.reopen)]:ttk.Button(bar,text=name,command=lambda fn=fn:self.safe(fn)).pack(side='left',padx=4)
        g=ttk.Frame(f);g.pack(anchor='w',pady=12)
        self.field(g,tr('数据文件'),'data',0,width=95);self.field(g,tr('Excel 工作表（名称或从 0 起的序号）'),'sheet',1)
        self.field(g,tr('研究名称'),'project',2);bind_choices(self.field(g,tr('数据性质'),'sample_type',3,[]),self.v['sample_type'],[('REAL DATA',tr('真实数据')),('SIMULATED DATA',tr('模拟数据'))])
        self.field(g,tr('数据布局'),'layout',4,['wide','long']);self.idcombo=self.field(g,tr('被试 ID 列'),'id',5,[]);self.wavecombo=self.field(g,tr('波次列（长表）'),'wave_column',6,[])
        self.field(g,tr('波次编码，按时间顺序、逗号分隔'),'waves',7);self.field(g,tr('测量时间，数值逗号分隔'),'times',8)
        self.field(g,tr('缺失值编码（逗号分隔）'),'missing',9)
        ttk.Label(f,text=tr('宽表：一人一行，逐波映射总分。长表：一人一波一行，每个构念映射一列。\n列名如 SC_T1、SC1_T1 可生成映射建议；请核对波次和真实测量时间。Excel使用.xlsx。多分类协变量须先建立虚拟变量。'),wraplength=1050).pack(anchor='w',pady=12)
    def choose(self):
        p=filedialog.askopenfilename(filetypes=[('Data','*.csv *.xlsx')])
        if p:self.v['data'].set(p);self.read_columns()
    def read_columns(self):
        p=Path(self.v['data'].get());sheet=self.v['sheet'].get();sheet=int(sheet) if sheet.isdigit() else sheet
        d=pd.read_excel(p,sheet_name=sheet,nrows=0) if p.suffix.lower()=='.xlsx' else pd.read_csv(p,nrows=0,encoding='utf-8-sig')
        self.columns=list(d.columns)
        for combo in (self.idcombo,self.wavecombo,self.democol):combo.configure(values=self.columns)
        self.covlist.delete(0,'end')
        for c in self.columns:self.covlist.insert('end',c)
        self.active=None;self.auto_map(use_existing=False);self.status.set(trf('已读取 {0} 列并尝试识别映射；请核对 ID、各波列名和真实测量时间。', len(self.columns)))
    def mapping_ui(self):
        f=self.frames[1];bar=ttk.Frame(f);bar.pack(anchor='w')
        ttk.Label(bar,text=tr('构念数量')).pack(side='left');ttk.Combobox(bar,textvariable=self.v['nconstructs'],values=['2','3','4'],state='readonly',width=5).pack(side='left',padx=8)
        ttk.Button(bar,text=tr('建立 / 更新映射网格'),command=lambda:self.safe(self.rebuild_mapping)).pack(side='left')
        ttk.Button(bar,text=tr('按构念名称自动识别总分 / 题项'),command=lambda:self.safe(self.auto_map)).pack(side='left',padx=8)
        ttk.Label(f,text=tr('先设置波次，再建立网格。总分为连续量表得分；选择列名即可。')).pack(anchor='w',pady=12)
        self.mapgrid=ttk.Frame(f);self.mapgrid.pack(anchor='w')
        ttk.Separator(f).pack(fill='x',pady=15);ttk.Label(f,text=tr('人口学描述（不自动加入模型）')).pack(anchor='w')
        row=ttk.Frame(f);row.pack(anchor='w',pady=8);self.democol=ttk.Combobox(row,state='readonly',width=28);self.democol.pack(side='left')
        self.demotype=ttk.Combobox(row,values=['continuous','categorical'],state='readonly',width=15);self.demotype.set('continuous');self.demotype.pack(side='left',padx=6)
        ttk.Button(row,text=tr('添加'),command=self.add_demo).pack(side='left');ttk.Button(row,text=tr('清空'),command=lambda:(self.demographics.clear(),self.demotext.set(''))).pack(side='left',padx=6)
        self.demotext=tk.StringVar();ttk.Label(f,textvariable=self.demotext,wraplength=1000).pack(anchor='w')
    def add_demo(self):
        col=self.democol.get()
        if col and col not in [x['column'] for x in self.demographics]:self.demographics.append({'column':col,'label':col,'type':self.demotype.get()})
        self.show_demographics()
    def show_demographics(self):self.demotext.set(tr('；').join(x['column']+' ('+x['type']+')' for x in self.demographics))
    def rebuild_mapping(self,preset=None):
        old=preset if preset is not None else self.collect_constructs()
        for x in self.mapgrid.winfo_children():x.destroy()
        waves=self.v['waves'].get().split(',');long=self.v['layout'].get()=='long';nw=1 if long else len(waves);self.constructs=[]
        if not 2<=len(waves)<=6:raise ValueError(tr('请设置2–6波'))
        ttk.Label(self.mapgrid,text=tr('构念显示名称')).grid(row=0,column=0)
        for t in range(nw):ttk.Label(self.mapgrid,text=tr('长表得分列') if long else waves[t]).grid(row=0,column=t+1)
        for k in range(int(self.v['nconstructs'].get())):
            source=old[k] if k<len(old) else {'name':f'Construct {k+1}','columns':[],'items':[]}
            item={'name':tk.StringVar(value=source['name']),'columns':[],'items':source.get('items',[])}
            ttk.Entry(self.mapgrid,textvariable=item['name'],width=22).grid(row=k+1,column=0,padx=4,pady=7)
            for t in range(nw):
                v=tk.StringVar(value=source['columns'][t] if t<len(source['columns']) else '');item['columns'].append(v)
                ttk.Combobox(self.mapgrid,textvariable=v,values=self.columns,state='readonly',width=16).grid(row=k+1,column=t+1,padx=3)
            self.constructs.append(item)
        self.refresh_items()
    def auto_map(self,use_existing=True):
        ids=[col for col in self.columns if col.casefold() in ('id','subject_id','participant_id')]
        if self.v['id'].get() not in self.columns:self.v['id'].set(ids[0] if len(ids)==1 else '')
        if self.v['layout'].get()!='wide':return
        current=self.collect_constructs();names=[x['name'] for x in current]
        if not use_existing or not names or all(n.startswith('Construct ') for n in names):names=None
        waves,found,warnings=suggest(self.columns,names)
        if not 2<=len(waves)<=6 or not 2<=len(found)<=4:return
        if self.v['waves'].get().split(',')!=waves:
            self.v['waves'].set(','.join(waves));self.v['times'].set(','.join(map(str,range(len(waves)))))
        self.v['nconstructs'].set(str(len(found)));self.rebuild_mapping(found)
        if warnings:messagebox.showinfo(tr('自动识别需核对'),'\n'.join(warnings))
    def collect_constructs(self):return [{'name':x['name'].get(),'columns':[v.get() for v in x['columns']],'items':x['items']} for x in self.constructs]
    def measure_ui(self):
        f=self.frames[2];ttk.Button(f,text=tr('本页说明'),command=lambda:self.show_help(tr('3 测量质量'))).pack(anchor='w',pady=(0,10))
        ttk.Checkbutton(f,text=tr('有题项数据：生成并运行configural → metric → scalar模型'),variable=self.v['measurement']).pack(anchor='w')
        ttk.Checkbutton(f,text=tr('确认将题项按连续指标建模（本版不支持有序分类阈值等值性）'),variable=self.v['continuous_items']).pack(anchor='w',pady=6)
        ttk.Checkbutton(f,text=tr('同一题项跨波残差相关'),variable=self.v['uniqueness']).pack(anchor='w')
        ttk.Label(f,text=tr('只有总分：不勾选本页，仍可分析CLPM/RI-CLPM；不能据此宣称通过测量等值性。\n题项模式：每构念至少3题；各波题目顺序须对应，先完成反向计分。总分仍须在数据中预先计算。'),wraplength=1020).pack(anchor='w',pady=12)
        self.itemgrid=ttk.Frame(f);self.itemgrid.pack(anchor='w')
        g=ttk.Frame(f);g.pack(anchor='w',pady=16);self.field(g,tr('CFI最大下降提示值'),'cfi_tolerance',0);self.field(g,tr('RMSEA最大上升提示值'),'rmsea_tolerance',1)
        ttk.Label(f,text=tr('提示值可修改，不自动据此宣告等值成立；查看每个模型的拟合、警告及理论依据。')).pack(anchor='w')
    def refresh_items(self):
        for widget in self.itemgrid.winfo_children():widget.destroy()
        for k,item in enumerate(self.constructs):
            ttk.Label(self.itemgrid,text=item['name'].get()).grid(row=k,column=0,padx=4,pady=6)
            nw=len(item['columns'])
            if len(item['items'])!=nw:item['items']=[[] for _ in range(nw)]
            for t in range(nw):ttk.Button(self.itemgrid,text=trf('T{0}: {1}题', t+1, len(item["items"][t])),command=lambda k=k,t=t:self.pick_items(k,t)).grid(row=k,column=t+1,padx=4)
    def pick_items(self,k,t):
        win=tk.Toplevel(self.root);win.title(tr('批量选择题项：按题号排序并核对跨波对应'));win.geometry('850x570')
        ttk.Label(win,text=tr('左侧按住 Command / Ctrl 或 Shift 多选后添加；右侧为题目顺序，可上移、下移。'),wraplength=800).pack(pady=8)
        query=tk.StringVar();ttk.Entry(win,textvariable=query,width=45).pack(fill='x',padx=12)
        row=ttk.Frame(win);row.pack(fill='both',expand=True,padx=12,pady=8)
        def box(parent):
            frame=ttk.Frame(parent);frame.pack(side='left',fill='both',expand=True)
            b=tk.Listbox(frame,selectmode='extended',exportselection=False,width=36);bar=ttk.Scrollbar(frame,command=b.yview);b.configure(yscrollcommand=bar.set);bar.pack(side='right',fill='y');b.pack(fill='both',expand=True);return b
        available=box(row);chosen=box(row)
        reserved={v.get() for item in self.constructs for v in item['columns']}|{self.v['id'].get()}
        reserved.update(self.covlist.get(i) for i in self.covlist.curselection())
        for i,item in enumerate(self.constructs):
            for j,cols in enumerate(item['items']):
                if (i,j)!=(k,t):reserved.update(cols)
        for col in self.constructs[k]['items'][t]:chosen.insert('end',col)
        def refresh(*a):
            available.delete(0,'end');selected=set(chosen.get(0,'end'))
            for col in sorted(self.columns,key=natural):
                if col not in reserved and col not in selected and query.get().casefold() in col.casefold():available.insert('end',col)
        def add():
            for i in available.curselection():chosen.insert('end',available.get(i))
            refresh()
        def remove():
            for i in reversed(chosen.curselection()):chosen.delete(i)
            refresh()
        def move(step):
            indices=list(chosen.curselection())
            if not indices:return
            if min(indices)+step<0 or max(indices)+step>=chosen.size():return
            values=list(chosen.get(0,'end'))
            for i in (indices if step<0 else reversed(indices)):values[i],values[i+step]=values[i+step],values[i]
            chosen.delete(0,'end')
            for value in values:chosen.insert('end',value)
            for i in indices:chosen.selection_set(i+step)
        bar=ttk.Frame(win);bar.pack(pady=8)
        for label,fn in [(tr('添加选中 →'),add),(tr('移除选中'),remove),(tr('上移'),lambda:move(-1)),(tr('下移'),lambda:move(1))]:ttk.Button(bar,text=label,command=fn).pack(side='left',padx=5)
        def save():self.constructs[k]['items'][t]=list(chosen.get(0,'end'));win.destroy();self.refresh_items()
        ttk.Button(win,text=tr('保存题项映射'),command=save).pack(pady=8);query.trace_add('write',refresh);refresh()
    def model_ui(self):
        f=self.frames[3];ttk.Button(f,text=tr('本页说明'),command=lambda:self.show_help(tr('4 模型设定'))).pack(anchor='w',pady=(0,8));selector=ttk.Frame(f);selector.pack(anchor='w')
        chooser=self.field(selector,tr('分析模型'),'model_kind',0,['CLPM','RI-CLPM']);chooser.bind('<<ComboboxSelected>>',lambda e:self.model_changed())
        self.modelnote=tk.StringVar();ttk.Label(f,textvariable=self.modelnote,wraplength=1080).pack(anchor='w',pady=5)
        g=ttk.Frame(f);g.pack(anchor='w')
        ttk.Label(g,text=tr('时不变协变量（按Ctrl/Cmd多选；须数值编码）')).grid(row=0,column=0,sticky='w')
        self.covlist=tk.Listbox(g,selectmode='extended',exportselection=False,height=5,width=35);self.covlist.grid(row=1,column=0,rowspan=3,sticky='w')
        right=ttk.Frame(g);right.grid(row=0,column=1,rowspan=5,padx=20)
        self.scopecombo=self.field(right,tr('协变量预测范围'),'covariate_scope',0,['baseline','all']);self.field(right,tr('估计量'),'estimator',1,['MLR','ML'])
        self.field(right,tr('bootstrap次数（中介）'),'bootstrap',2);ttk.Label(right,text=tr('bootstrap使用Mplus内置重抽样序列')).grid(row=3,column=0,columnspan=2)
        ttk.Checkbutton(f,text=tr('同方向自回归路径跨间隔相等（至少3波、等间隔）'),variable=self.v['equal_ar']).pack(anchor='w',pady=6)
        ttk.Checkbutton(f,text=tr('同方向交叉路径跨间隔相等'),variable=self.v['equal_cross']).pack(anchor='w')
        ttk.Separator(f).pack(fill='x',pady=10);ttk.Label(f,text=tr('纵向间接效应：添加预先指定的 T(s) X → T(s+1) M → T(s+2) Y；无路径即不估计。')).pack(anchor='w')
        row=ttk.Frame(f);row.pack(anchor='w',pady=8);self.medstart=tk.StringVar(value='1');ttk.Label(row,text=tr('起始波序号')).pack(side='left');ttk.Combobox(row,textvariable=self.medstart,values=['1','2','3','4'],width=4,state='readonly').pack(side='left')
        self.medvars=[tk.StringVar(value=str(i)) for i in (1,2,3)]
        for label,v in zip([tr('X构念编号'),tr('M构念编号'),tr('Y构念编号')],self.medvars):ttk.Label(row,text=label).pack(side='left',padx=4);ttk.Combobox(row,textvariable=v,values=['1','2','3','4'],width=4,state='readonly').pack(side='left')
        ttk.Button(row,text=tr('添加'),command=lambda:self.safe(self.add_mediation)).pack(side='left',padx=8)
        self.medlist=tk.Listbox(f,height=4,width=100);self.medlist.pack(anchor='w')
        ttk.Button(f,text=tr('删除选中路径'),command=self.remove_mediation).pack(anchor='w',pady=4)
        ttk.Label(f,text=tr('启用中介时须选择ML；使用百分位bootstrap CI。本版不自动搜索显著中介。协变量缺失者将明确排除。')).pack(anchor='w')
        opts=ttk.Frame(f);opts.pack(anchor='w',pady=10);self.field(opts,tr('表格小数位'),'decimals',0,['2','3']);self.field(opts,tr('均值/标准差显示'),'mean_sd',1,['separate','combined']);ttk.Checkbutton(opts,text=tr('相关显著性星号（未校正）'),variable=self.v['correlation_stars']).grid(row=2,column=0,columnspan=2,sticky='w')
    def model_changed(self):
        ri=self.v['model_kind'].get()=='RI-CLPM'
        self.scopecombo.configure(values=['random_intercepts'] if ri else ['baseline','all'])
        allowed=['random_intercepts'] if ri else ['baseline','all']
        if self.v['covariate_scope'].get() not in allowed:self.v['covariate_scope'].set(allowed[0] if ri else 'all')
        self.modelnote.set(tr('RI-CLPM：时不变协变量仅预测随机截距；滞后与中介路径均位于个体内层面。至少3波。') if ri else tr('CLPM：baseline仅预测基线总分；all预测各波总分。'))
    def add_mediation(self):
        p=[int(self.medstart.get())-1]+[int(v.get())-1 for v in self.medvars]
        if p[0]>len(self.v['waves'].get().split(','))-3 or max(p[1:])>=len(self.constructs):raise ValueError(tr('构念编号或三波范围无效'))
        if p not in self.indirect:self.indirect.append(p)
        self.refresh_med()
    def remove_mediation(self):
        for i in reversed(self.medlist.curselection()):self.indirect.pop(i)
        self.refresh_med()
    def refresh_med(self):
        self.medlist.delete(0,'end')
        for t,a,m,b in self.indirect:self.medlist.insert('end',f'T{t+1} C{a+1} → T{t+2} C{m+1} → T{t+3} C{b+1}')
    def run_ui(self):
        f=self.frames[4];g=ttk.Frame(f);g.pack(anchor='w');self.field(g,tr('结果保存位置'),'output',0,width=80);self.field(g,tr('Mplus 程序'),'mplus',1,width=80)
        ttk.Button(g,text=tr('浏览…'),command=lambda:self.v['mplus'].set(filedialog.askopenfilename() or self.v['mplus'].get())).grid(row=1,column=2)
        bar=ttk.Frame(f);bar.pack(anchor='w',pady=10)
        for label,stage in [(tr('新建并准备'),'prepare'),(tr('新建并运行全部'),'all'),(tr('继续估计'),'estimate'),(tr('读取输出并更新报告'),'report')]:ttk.Button(bar,text=label,command=lambda s=stage:self.safe(lambda:self.start(s))).pack(side='left',padx=4)
        ttk.Label(f,text=tr('准备不需要Mplus。全部运行包含所选测量模型。修改分析设置后须新建；外部.out只能作为未验证草稿。')).pack(anchor='w')
        self.fittext=tk.StringVar(value=tr('尚未估计，不显示示例拟合值。'));ttk.Label(f,textvariable=self.fittext,wraplength=1100,font=('',12)).pack(anchor='w',pady=12)
        self.log=tk.Text(f,height=20,wrap='word');self.log.pack(fill='both',expand=True)
    def config(self,out):
        if self.v['measurement'].get() and not self.v['continuous_items'].get():raise ValueError(tr('请确认连续题项建模；有序分类题项不适用本版CFA'))
        c={k:self.v[k].get() for k in ['project','sample_type','layout','id','wave_column','covariate_scope','estimator','equal_ar','equal_cross','mean_sd','correlation_stars']}
        p=Path(self.v['data'].get()).resolve();sheet=self.v['sheet'].get()
        c.update(model_id=MODEL,data_file=str(p),file_format=p.suffix.lower().lstrip('.'),sheet=int(sheet) if sheet.isdigit() else sheet,output_dir=str(out),waves=[s.strip() for s in self.v['waves'].get().split(',')],times=[float(s) for s in self.v['times'].get().split(',')],constructs=self.collect_constructs(),covariates=[self.covlist.get(i) for i in self.covlist.curselection()],demographics=self.demographics,indirect=self.indirect,bootstrap=int(self.v['bootstrap'].get()),decimals=int(self.v['decimals'].get()),mplus_executable=self.v['mplus'].get() or None,measurement={'enabled':self.v['measurement'].get(),'correlated_uniqueness':self.v['uniqueness'].get(),'cfi_tolerance':float(self.v['cfi_tolerance'].get()),'rmsea_tolerance':float(self.v['rmsea_tolerance'].get())})
        if 'model_kind' in self.v and self.v['model_kind'].get()=='RI-CLPM':c['model_id']=RI_MODEL
        c['missing_codes']=[];c['language']=interface_language()
        for s in self.v['missing'].get().split(','):
            if s.strip():
                try:c['missing_codes'].append(float(s))
                except ValueError:c['missing_codes'].append(s.strip())
        validate(c);return c
    def start(self,stage):
        if self.busy:raise ValueError(tr('当前任务运行中'))
        if stage in ('prepare','all'):
            out=Path(self.v['output'].get()).resolve()/(self.v['model_kind'].get().replace('-','')+'_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'));c=self.config(out);out.mkdir(parents=True);write_json(out/'settings.json',c);self.active=out
        else:
            if self.active is None:raise ValueError(tr('请先准备或打开项目'))
            out=self.active;c=read_json(out/'settings.json');current=self.config(out)
            if semantic_config(c)!=semantic_config(current):raise ValueError(tr('分析设置已变化，请新建分析；图形显示设置可独立更新'))
            c['mplus_executable']=self.v['mplus'].get() or None
        c=json.loads(json.dumps(c));self.busy=True;self.status.set(tr('任务执行中…'))
        def run():
            try:
                result=Workflow(registry()).execute(stage,c['model_id'],c,out);self.events.put(('done',result))
            except Exception as e:self.events.put(('error',str(e)))
        threading.Thread(target=run,daemon=True).start()
    def poll(self):
        while not self.events.empty():
            kind,value=self.events.get();self.busy=False
            if kind=='error':self.status.set(tr('执行未完成'));self.log.insert('end',value+'\n');messagebox.showerror(tr('执行未完成'),value)
            else:self.status.set(tr('当前状态：')+value['state']);self.log.insert('end',tr('完成：')+str(self.active)+'\n');self.refresh_results()
        self.poll_job=self.root.after(150,self.poll)
    def studio_ui(self):
        self.display={}
        self.studio=ResultsStudio(self.frames[5],lambda:self.active)
        self.figframe=ttk.Frame(self.studio.pages[tr('图形')])
        # Keep model-specific diagram controls in a separate editor window.
        ttk.Button(self.studio.pages[tr('图形')],text=tr('编辑路径图显示'),command=self.edit_diagram).pack(anchor='w')
    def edit_diagram(self):
        if not self.active:return
        win=tk.Toplevel(self.root);win.title(tr('路径图显示'));win.geometry('1100x760')
        self.figcontrols=ttk.Frame(win);self.figcontrols.pack(side='right',fill='y');self.plotframe=ttk.Frame(win);self.plotframe.pack(side='left',fill='both',expand=True)
        saved={k:v.get() for k,v in self.display.items()}
        if (self.active/'diagram_display.json').exists():saved.update(read_json(self.active/'diagram_display.json'))
        for key,label,default in [('ar',tr('自回归'),True),('cross',tr('交叉滞后'),True),('within',tr('同期协方差'),True),('standardized','STDYX β',True),('stars',tr('显著性星号'),True),('p',tr('p值'),False),('ci','95% CI',False),('covariates',tr('显示协变量'),False)]:
            v=tk.BooleanVar(value=saved.get(key,default));self.display[key]=v;ttk.Checkbutton(self.figcontrols,text=label,variable=v,command=lambda:self.safe(self.draw)).pack(anchor='w',pady=3)
        self.display['nonsignificant']=tk.StringVar(value=saved.get('nonsignificant','fade'))
        ttk.Label(self.figcontrols,text=tr('非显著路径')).pack(anchor='w',pady=6)
        for label,value in [(tr('全部显示'),'show'),(tr('淡化'),'fade'),(tr('隐藏'),'hide')]:ttk.Radiobutton(self.figcontrols,text=label,value=value,variable=self.display['nonsignificant'],command=lambda:self.safe(self.draw)).pack(anchor='w')
        ttk.Button(self.figcontrols,text=tr('保存图和图注'),command=lambda:self.safe(self.save_figure)).pack(pady=15)
        self.draw()

    def refresh_results(self):
        if not self.active:return
        p=self.active/'table3_model_fit.csv'
        if p.exists():
            d=pd.read_csv(p).iloc[0].to_dict();self.fittext.set(' | '.join(f'{k}: {v}' for k,v in d.items())+'\n'+(tr('df=0：整体拟合不可评价。') if d.get('df')==0 else tr('请综合判断拟合、残差和警告；不自动判为通过。')))
        self.show_section()
    def show_section(self):
        self.studio.refresh()
        if hasattr(self,'review_panel'):self.review_panel.refresh()

    def draw(self):
        if not self.active:return
        c=read_json(self.active/'analysis_spec.json');meta=read_json(self.active/'clpm_metadata.json');p=self.active/'analysis_result.json';rows=read_json(p)['parameters'] if p.exists() else None
        with using(run_language(c)):self.figure=diagram(c,meta,rows,{k:v.get() for k,v in self.display.items()})
        for widget in self.plotframe.winfo_children():widget.destroy()
        self.canvas=FigureCanvasTkAgg(self.figure,master=self.plotframe);self.canvas.draw();self.canvas.get_tk_widget().pack(fill='both',expand=True)
    def save_figure(self):
        if self.busy:raise ValueError(tr('请等待当前估计完成'))
        self.draw()
        if not self.active:return
        self.figure.savefig(self.active/'figure2_paths.png',dpi=220);self.figure.savefig(self.active/'figure2_paths.svg')
        opt={k:v.get() for k,v in self.display.items()};write_json(self.active/'diagram_display.json',opt)
        p=self.active/'captions_zh.md';old=p.read_text();text=old.split(tr('\n\n当前图形设置：'))[0];new=text+tr('\n\n当前图形设置：')+str(opt)+tr('。隐藏仅影响显示，完整路径见表4。\n');p.write_text(new,encoding='utf-8')
        import html
        for name in ('report_zh.md','report_zh.html'):
            report=self.active/name
            if report.exists():
                report.write_text(report.read_text(encoding='utf-8').replace(html.escape(old) if name.endswith('html') else old,html.escape(new) if name.endswith('html') else new),encoding='utf-8')
        project=Project(self.active);project.update(artifacts=project.collect());self.status.set(tr('图形及显示设置已保存'));self.studio.refresh()
    def review_ui(self):
        keys=('measurement','missingness','covariate_coding','time_spacing','identification','estimation_warnings','bootstrap_success','multiplicity','fit_residuals','noncausal_interpretation')
        self.review_panel=ReviewPanel(self.frames[6],lambda:self.active,keys,lambda:self.safe(self.export),self.open_folder,lambda:self.busy)
        self.review=self.review_panel.variables
        ttk.Button(self.review_panel.pages[tr('报告导出')],text=tr('以当前映射新建 RI-CLPM'),command=lambda:self.safe(self.ri)).pack(anchor='w',pady=16)

    def save_review(self):
        if self.busy or not self.active:raise ValueError(tr('请先完成或打开项目'))
        write_json(self.active/'review.json',{k:v.get() for k,v in self.review.items()});p=Project(self.active);p.update(artifacts=p.collect());self.status.set(tr('人工审核记录已保存'))
    def export(self):
        if self.busy or not self.active:raise ValueError(tr('请先完成项目'))
        p=filedialog.asksaveasfilename(defaultextension='.zip',initialfile='LongPsych_CLPM_report.zip')
        if p:export_report_package(self.active,p);self.status.set(tr('已导出论文材料'))
    def ri(self):
        if self.busy or not self.active:raise ValueError(tr('请先准备项目'))
        folder=self.active;c=read_json(folder/'analysis_spec.json')
        if len(c['waves'])<3:raise ValueError(tr('RI-CLPM至少需要3波'))
        c.update(model_id=RI_MODEL,covariate_scope='random_intercepts',data_file=str(folder/c['data_file']),mplus_executable=self.v['mplus'].get() or None)
        self.apply_config(c);self.active=None;self.tabs.select(3)
        self.status.set(tr('已载入RI-CLPM设置；确认后到运行页新建分析。原CLPM项目保持不变。'))
    def open_folder(self):
        if not self.active:return
        if sys.platform=='win32':os.startfile(self.active)
        else:subprocess.Popen(['open' if sys.platform=='darwin' else 'xdg-open',str(self.active)])
    def apply_config(self,c):
        self.v['model_kind'].set('RI-CLPM' if c.get('model_id')==RI_MODEL else 'CLPM');self.model_changed()
        self.v['data'].set(c['data_file']);self.v['sheet'].set(str(c.get('sheet',0)));self.read_columns()
        for k in self.v:
            if k in c and not isinstance(c[k],(list,dict)) and c[k] is not None:self.v[k].set(c[k])
        self.v['mplus'].set(c.get('mplus_executable') or '');self.v['waves'].set(','.join(map(str,c['waves'])));self.v['times'].set(','.join(map(str,c.get('times',range(len(c['waves']))))))
        self.v['missing'].set(','.join(map(str,c.get('missing_codes',[]))));self.v['nconstructs'].set(str(len(c['constructs'])))
        self.v['measurement'].set(c.get('measurement',{}).get('enabled',False));self.v['continuous_items'].set(self.v['measurement'].get());self.v['uniqueness'].set(c.get('measurement',{}).get('correlated_uniqueness',True))
        for k in ('cfi_tolerance','rmsea_tolerance'):
            if k in c.get('measurement',{}):self.v[k].set(str(c['measurement'][k]))
        self.rebuild_mapping(c['constructs']);self.demographics=c.get('demographics',[]);self.show_demographics();self.indirect=c.get('indirect',[]);self.refresh_med()
        for i,col in enumerate(self.columns):
            if col in c.get('covariates',[]):self.covlist.selection_set(i)
    def demo(self):
        p=ROOT/('examples/riclpm/config.json' if self.v['model_kind'].get()=='RI-CLPM' else 'examples/clpm/config.json');c=localize_example(read_json(p));c['data_file']=str(p.parent/c['data_file']);self.apply_config(c);self.tabs.select(1)
    def reopen(self):
        p=filedialog.askdirectory()
        if not p:return
        folder=Path(p);c=read_json(folder/'analysis_spec.json')
        if c.get('model_id') not in (MODEL,RI_MODEL):raise ValueError(tr('请打开CLPM或RI-CLPM项目；DSEM项目使用DSEM模块'))
        c['data_file']=str(folder/c['data_file']);c['output_dir']=str(folder);self.apply_config(c);self.active=folder;write_json(folder/'settings.json',c)
        if (folder/'review.json').exists():
            for k,v in read_json(folder/'review.json').items():
                if k in self.review:self.review[k].set(bool(v))
        if (folder/'diagram_display.json').exists():
            for k,v in read_json(folder/'diagram_display.json').items():
                if k in self.display:self.display[k].set(v)
        self.refresh_results()
    def close(self):
        if self.busy:messagebox.showinfo(tr('任务运行中'),tr('请等待当前任务结束后关闭窗口。'));return
        self.root.destroy()
