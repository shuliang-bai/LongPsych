"""Seven-step diary multilevel regression/mediation workbench."""
from ..i18n import tr,trf,interface_language,localize_example
from pathlib import Path
from datetime import datetime
import queue,threading,webbrowser,sys
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import pandas as pd
from .common_ui import bind_choices,open_manual,configure_window,scroll_form,readable_text,set_document,table,fill_table,return_home
from .result_ui import ResultsStudio,ReviewPanel
from ..models.mlm.data import MODEL,load,read
from ..core.io import read_json,write_json,semantic_config
from ..core.workflow import Workflow
from ..core.export import export_report_package
from ..bootstrap import registry
from .. import __version__
from ..runtime import RESOURCE_ROOT as ROOT,runs_dir,default_mplus
MODES={tr('多层回归（随机截距）'):'regression',tr('多层回归（随机斜率）'):'random_slope',tr('多层中介（1-1-1固定斜率）'):'mediation'}
HELP=tr('''# 多层日记模型怎么选

## 多层回归
每天的记录嵌套于被试。X在模型前分为个人平均水平与每天相对个人平均的偏离，分别估计个体间与个体内关联。随机截距允许人的平均Y不同；随机斜率另允许个体内X—Y关联强度因人不同。

## 多层中介
X、M、Y都必须是每日测量的连续变量，不能把年龄或性别作为每日中介。Mplus在两个层面分解X、M、Y；分别估计a、b、c′及间接效应a×b。本版固定斜率，不包含调节中介、2-1-1中介或随机中介路径。

## 时间与控制变量
时间列填写真实的测量时间/计划序号，漏测不能重新连续编号。可加入个人均值中心化的线性时间趋势。协变量仅支持被试层面、数值编码且人内不变的变量；多分类变量请先按研究设计创建虚拟变量。本模型不包含AR(1)残差或滞后预测，仍须检查序列相关。

## ML / MLR
MLR提供稳健标准误，默认使用。ML可用于相同样本、相同结局、固定效应嵌套模型的普通似然比比较；比较有无随机斜率的模型时，被检验的方差不能小于0，普通卡方差异p值不准确，所以不自动给出。中介与回归的似然不直接比较。

## 缺失与区间
本版使用所选变量的完整个案共同样本，缺失行及仅剩一次观测的被试会被明确统计并排除。不是FIML。95%区间为Mplus正态/Delta法区间，不是bootstrap。同日间接效应不证明因果或时间顺序。

## 操作
载入模拟示例 → 确认ID/时间和X/M/Y → 检查数据与映射 → 选择模式 → 新建并运行全部 → Results Studio查看Table 1–5 → 审核与导出。
只生成准备文件不需要Mplus；实际估计需要支持多层模型的Mplus许可。''')

class MLMApp:
    def __init__(self,root,on_back=None):
        self.root=root;self.on_back=on_back;self.busy=False;self.active=None;self.events=queue.Queue();self.columns=[];self.poll_job=None
        configure_window(root);root.title(tr('LongPsych · MLM · v')+__version__)
        defaults={'data':'','sheet':'0','id':'','time':'','x':'','m':'','y':'','project':tr('日记多层分析'),'sample_type':'REAL DATA','mode':list(MODES)[0],'estimator':'MLR','missing':'-999','output':str(runs_dir()),'mplus':default_mplus()}
        self.v={k:tk.StringVar(value=v) for k,v in defaults.items()};self.trend=tk.BooleanVar(value=True);self.status=tk.StringVar(value=tr('载入独立模拟示例，或导入你自己的长表。'))
        top=ttk.Frame(root,padding=12);top.pack(fill='x');ttk.Button(top,text=tr('← 返回首页'),command=lambda:return_home(self)).pack(side='left');ttk.Label(top,text=tr('MLM · 日记多层回归与中介'),font=('',19,'bold')).pack(side='left',padx=12);ttk.Button(top,text=tr('使用手册'),command=lambda:open_manual(self.root)).pack(side='right');ttk.Button(top,text=tr('模块指南'),command=self.help).pack(side='right',padx=6)
        self.book=ttk.Notebook(root);self.book.pack(fill='both',expand=True,padx=12);self.frames=[]
        for title in (tr('1 数据'),tr('2 变量映射'),tr('3 数据质量'),tr('4 模型设定'),tr('5 运行与拟合'),'6 Results Studio',tr('7 审核与导出')):
            f=ttk.Frame(self.book,padding=12);self.book.add(f,text=title);self.frames.append(f)
        self.combos={};f=scroll_form(self.frames[0]);bar=ttk.Frame(f);bar.pack(fill='x')
        for label,fn in [(tr('选择数据文件…'),self.choose),(tr('载入模拟示例'),self.demo),(tr('打开已有分析…'),self.reopen)]:ttk.Button(bar,text=label,command=lambda fn=fn:self.safe(fn)).pack(side='left',padx=5)
        g=ttk.Frame(f);g.pack(fill='x',pady=12)
        for i,(label,key) in enumerate([(tr('数据文件'),'data'),(tr('Excel 工作表（名称或从 0 起的序号）'),'sheet'),(tr('研究名称'),'project')]):self.field(g,label,key,i)
        ttk.Button(f,text=tr('重新读取列名'),command=lambda:self.safe(self.read_columns)).pack(anchor='w')
        self.field(g,tr('数据性质'),'sample_type',3,[]);bind_choices(self.combos['sample_type'],self.v['sample_type'],[('REAL DATA',tr('真实数据')),('SIMULATED DATA',tr('模拟数据'))]);self.field(g,tr('被试 ID 列'),'id',4,[]);self.field(g,tr('时间列（计划测量序号）'),'time',5,[])
        ttk.Label(f,text=tr('一行是一个人一次测量。ID＋时间必须唯一。Excel多余的全空行列会忽略，非空但没有有效表头的列请先整理。原始文件不覆盖。'),wraplength=800).pack(anchor='w',pady=14)
        f=scroll_form(self.frames[1]);g=ttk.Frame(f);g.pack(fill='x')
        for i,(label,key) in enumerate([(tr('X 每日预测变量'),'x'),(tr('M 每日中介（仅中介模式）'),'m'),(tr('Y 每日结局变量'),'y')]):self.field(g,label,key,i,[])
        ttk.Label(f,text=tr('被试层面协变量（可不选；Ctrl/Command、Shift多选；必须数值编码且人内一致）'),wraplength=800).pack(anchor='w',pady=12)
        area=ttk.Frame(f);area.pack(fill='x');self.covlist=tk.Listbox(area,selectmode='extended',exportselection=False,height=8);bar=ttk.Scrollbar(area,command=self.covlist.yview);self.covlist.configure(yscrollcommand=bar.set);bar.pack(side='right',fill='y');self.covlist.pack(fill='x');ttk.Button(f,text=tr('清除协变量选择'),command=lambda:self.covlist.selection_clear(0,'end')).pack(anchor='w',pady=8)
        f=self.frames[2];ttk.Button(f,text=tr('检查数据与映射'),command=lambda:self.safe(self.check)).pack(anchor='w');self.quality_note=tk.StringVar(value=tr('检查后显示分析记录、缺失排除与每人有效测量数。'));ttk.Label(f,textvariable=self.quality_note,wraplength=850).pack(anchor='w',pady=10);self.quality=table(f)
        f=scroll_form(self.frames[3]);g=ttk.Frame(f);g.pack(fill='x');self.field(g,tr('模型模式'),'mode',0,list(MODES));self.field(g,tr('估计量'),'estimator',1,['MLR','ML']);self.field(g,tr('缺失值编码（逗号分隔）'),'missing',2);ttk.Checkbutton(f,text=tr('控制个体内线性时间趋势'),variable=self.trend).pack(anchor='w',pady=12);set_document(readable_text(f,height=18),HELP)
        f=self.frames[4];g=ttk.Frame(f);g.pack(fill='x');self.field(g,tr('结果保存位置'),'output',0);self.field(g,tr('Mplus 程序'),'mplus',1)
        bar=ttk.Frame(f);bar.pack(fill='x',pady=8)
        for label,stage in [(tr('新建并准备'),'prepare'),(tr('新建并运行全部'),'all'),(tr('继续估计'),'estimate'),(tr('读取输出并更新报告'),'report')]:ttk.Button(bar,text=label,command=lambda s=stage:self.safe(lambda:self.start(s))).pack(side='left',padx=4)
        self.log=readable_text(f)
        self.studio=ResultsStudio(self.frames[5],lambda:self.active);self.review_panel=ReviewPanel(self.frames[6],lambda:self.active,('time_structure','missingness','model_fit','noncausal_interpretation'),lambda:self.safe(self.export),self.open_folder,lambda:self.busy)
        ttk.Label(root,textvariable=self.status,padding=12,wraplength=1000).pack(fill='x');self.poll_job=root.after(150,self.poll);root.protocol('WM_DELETE_WINDOW',self.close)
    def field(self,parent,label,key,row,values=None):
        ttk.Label(parent,text=label).grid(row=row,column=0,sticky='w',pady=7)
        widget=ttk.Entry(parent,textvariable=self.v[key],width=65) if values is None else ttk.Combobox(parent,textvariable=self.v[key],values=values,state='readonly',width=45)
        widget.grid(row=row,column=1,sticky='ew',padx=8);parent.columnconfigure(1,weight=1)
        if values is not None:self.combos[key]=widget
    def safe(self,fn):
        try:return fn()
        except Exception as e:self.status.set(str(e));messagebox.showerror(tr('未完成'),str(e))
    def choose(self):
        if self.busy:return
        path=filedialog.askopenfilename(filetypes=[(tr('日记数据'),'*.xlsx *.csv')])
        if path:self.v['data'].set(path);self.v['sample_type'].set('REAL DATA');self.read_columns()
    def read_columns(self):
        if self.busy:raise ValueError(tr('请等待运行结束'))
        sheet=self.v['sheet'].get();p=Path(self.v['data'].get());d=pd.read_excel(p,sheet_name=int(sheet) if sheet.isdigit() else sheet) if p.suffix.lower()=='.xlsx' else pd.read_csv(p)
        self.columns=list(d.dropna(axis=1,how='all').columns)
        for key in ('id','time','x','m','y'):self.combos[key].configure(values=self.columns);self.v[key].set('')
        for key,options in {'id':['ID','id'],'time':['day','time'],'x':['CS','X'],'m':['M'],'y':['PB','Y']}.items():
            match=next((x for x in options if x in self.columns),'');self.v[key].set(match)
        self.covlist.delete(0,'end')
        for col in self.columns:self.covlist.insert('end',col)
        self.active=None;self.studio.refresh();self.review_panel.refresh();self.quality_note.set(tr('已更换数据，请重新检查。'));self.quality.delete(*self.quality.get_children())
    def config(self,out):
        sheet=self.v['sheet'].get();p=Path(self.v['data'].get()).resolve()
        return {'project':self.v['project'].get(),'model_id':MODEL,'language':interface_language(),'data_file':str(p),'file_format':p.suffix.lstrip('.'),'sheet':int(sheet) if sheet.isdigit() else sheet,'sample_type':self.v['sample_type'].get(),'id':self.v['id'].get(),'time':self.v['time'].get(),'x':self.v['x'].get(),'m':self.v['m'].get(),'y':self.v['y'].get(),'mode':MODES[self.v['mode'].get()],'estimator':self.v['estimator'].get(),'time_trend':self.trend.get(),'covariates':[self.covlist.get(i) for i in self.covlist.curselection()],'missing_codes':[float(s.strip()) for s in self.v['missing'].get().split(',') if s.strip()],'output_dir':str(out),'mplus_executable':self.v['mplus'].get()}
    def apply(self,c):
        self.v['data'].set(c['data_file']);self.v['sheet'].set(str(c.get('sheet',0)));self.read_columns()
        for key in ('project','sample_type','id','time','x','m','y','estimator'):self.v[key].set(c.get(key,''))
        self.v['mode'].set(next(k for k,v in MODES.items() if v==c['mode']));self.trend.set(c.get('time_trend',True));self.v['missing'].set(','.join(map(str,c.get('missing_codes',[]))))
        for i,col in enumerate(self.columns):
            if col in c.get('covariates',[]):self.covlist.selection_set(i)
    def demo(self):
        if self.busy:return
        c=localize_example(read_json(ROOT/'examples/mlm/config.json'));c['data_file']=str(ROOT/'examples/mlm'/c['data_file']);self.apply(c);self.check();self.status.set(tr('独立模拟的240人×14天中介示例已载入，非真实研究结果。'))
    def check(self):
        d,m,q=load(self.config(Path(self.v['output'].get())),Path.cwd());fill_table(self.quality,q);self.quality_note.set(trf('输入 {0} 条；纳入 {1} 人 / {2} 条；缺失排除 {3} 条；单次记录排除 {4} 条；每人 {5}–{6} 次。', m['input_rows'], m['persons'], m['analysis_rows'], m['excluded_missing_rows'], m['excluded_singleton_rows'], m['min_observations'], m['max_observations'])+' '.join(m['warnings']))
    def start(self,stage):
        if self.busy:raise ValueError(tr('任务运行中'))
        if stage in ('prepare','all'):
            self.check();out=Path(self.v['output'].get()).resolve()/('MLM_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'));c=self.config(out);self.active=out
        else:
            if not self.active:raise ValueError(tr('请先准备或打开已有运行'))
            out=self.active;c=self.config(out)
        self.busy=True;self.status.set(tr('多层模型执行中…'))
        def run():
            try:self.events.put(('done',Workflow(registry()).execute(stage,MODEL,c,out)))
            except Exception as e:self.events.put(('error',str(e)))
        threading.Thread(target=run,daemon=True).start()
    def poll(self):
        while not self.events.empty():
            kind,result=self.events.get();self.busy=False;msg=(tr('完成：')+result['state']) if kind=='done' else str(result);self.status.set(msg);self.log.insert('end',msg+'\n');self.studio.refresh();self.review_panel.refresh()
            if kind=='error':messagebox.showerror(tr('运行未完成'),msg)
        self.poll_job=self.root.after(150,self.poll)
    def reopen(self):
        if self.busy:return
        path=filedialog.askdirectory()
        if not path:return
        folder=Path(path);c=read_json(folder/'analysis_spec.json')
        if c.get('model_id')!=MODEL:raise ValueError(tr('请选择日记多层模型运行目录'))
        c['data_file']=str(folder/c['data_file']);self.apply(c);self.active=folder;self.studio.refresh();self.review_panel.refresh()
    def export(self):
        if self.busy or not self.active:raise ValueError(tr('请先完成或打开运行'))
        path=filedialog.asksaveasfilename(defaultextension='.zip',initialfile='LongPsych_MLM_report.zip')
        if path:export_report_package(self.active,path);self.status.set(tr('已导出报告ZIP，不含逐人数据'))
    def open_folder(self):
        if self.active:webbrowser.open(self.active.as_uri())
    def help(self):
        win=tk.Toplevel(self.root);win.title(tr('日记多层模型说明'));win.geometry('850x740');set_document(readable_text(win),HELP)
    def close(self):
        if self.busy:messagebox.showinfo(tr('运行中'),tr('请等待当前模型结束'));return
        if self.poll_job:self.root.after_cancel(self.poll_job)
        self.root.destroy()
