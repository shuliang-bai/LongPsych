from ..i18n import tr,trf,interface_language,run_language,using,language_of,localize_example
from .result_ui import ResultsStudio,ReviewPanel
"""Sprint 1 desktop workbench. No CLPM UI inheritance or changed RI diagrams."""
from pathlib import Path
import copy,json,os,queue,signal,subprocess,sys,threading,webbrowser
from datetime import datetime
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg,NavigationToolbar2Tk
from .. import __version__
from .common_ui import bind_choices,configure_window,table,fill_table,readable_text,set_document,scroll_form,select_page,open_manual
from ..models.lgcm.quality import assess as assess_quality
from ..core.io import read_json,write_json
from ..core.project import Project
from ..runtime import RESOURCE_ROOT,runs_dir,cli_command,child_env,popen_options,default_mplus
from ..models.lgcm.config import MODEL,FACTORS,FORMS,candidate,validate
from ..models.lgcm.data import load
from ..models.lgcm.reporting import curve,results
from ..models.lgcm.presentation import table_view,review_text,quality_text

HELP=tr('''LGCM 第一版：单构念连续总分，3–8波；截距、线性、二次增长。

怎样选模型？
• 截距模型：总体平均水平不随时间变，但允许个体水平不同。
• 线性：平均变化率恒定；至少3波。I是参考时间水平，S是每个时间单位的变化。
• 二次：允许变化率随时间改变；至少4波，仍须识别检查。Q不是直接的“增长速度”。
先按研究问题选择候选，再结合拟合、信息准则、参数适当性和曲线判断。软件不自动宣布唯一最佳模型。

时间怎么填？
例如每半年一次、共五次：0, 0.5, 1, 1.5, 2，单位year，参考点0。也可以用0, 6, 12, 18, 24、单位month，系数单位随之改变。间隔不相等时填写真实间隔。本版要求所有人的测量时间相同。

测量质量怎么选？
本页可刷新实际跨波相关；提供题项后，逐波计算Cronbach α（完整个案法）。请先完成反向计分。数据质量位于“1 数据”的子页，可查看逐波缺失、分布和有效波次；理论量表范围在测量质量页填写。
本版只分析总分，没有自动执行题项纵向等值性。相同量表/计分方式不等于已经证明可比；请结合量表结构、信度与既有等值性证据。不要将不同量表的总分混成一个构念。

方差怎么选？
free允许个体增长不同。固定为0表示该增长因子没有个体差异，其关联协方差同时固定0；这是很强的理论约束。不要为消除负方差而事后随意固定。残差默认各波自由；选择跨波相等也需要理由。

缺失怎么处理？
原始总分缺失由似然处理，依赖MAR和模型正确等假设。最低有效波次1允许只有一次测量的人进入，但其增长信息有限；提高门槛会改变分析样本。软件不填补观察均值。

如何读曲线？
Observed mean：各波实际非缺失总分均值，标注有效N。
Model-implied mean：Mplus非标准化增长因子均值计算的预测。不会对原始均值另拟合一条多项式冒充LGCM。两条线不同可能来自缺失样本构成或模型约束。本版不画置信带。

必要检查失败时，仅保留诊断图和参数，不生成增长结论。整体df=0不能据此判断拟合。比较有无随机斜率或二次方差的模型时，被检验的方差不能小于0，普通卡方差异检验的p值不准确，所以软件不自动计算。

操作顺序：选数据→确认映射/时间→检查数据→选候选→准备或运行→选候选看结果。准备后可导入该语法生成的.out；来源标为外部待核查。修改统计设置必须新建运行。可重新打开批次、继续估计或报告。
条件、平行过程、多组和题项等值性将在后续阶段开放。''')

class LGCMApp:
    def __init__(self,root,on_back=None):
        configure_window(root);self.quality_items=[];self.on_back=on_back;self.poll_job=None;self.root=root;root.title(tr('LongPsych · LGCM · v')+__version__);self.appdir=RESOURCE_ROOT;self.q=queue.Queue();self.proc=None;self.batch=None;self.current_config=None;self.canvas=None
        self.v={k:tk.StringVar(value=v) for k,v in {'scale_min':'','scale_max':'','sample_type':'empirical','data':'','layout':'wide','sheet':'0','id':'','wave_column':'','waves':'T1,T2,T3,T4,T5','times':'0,0.5,1,1.5,2','unit':'year','origin':'0','name':tr('心理变量'),'minimum':'1','missing':'-999','estimator':'MLR','mplus':default_mplus(),'residual':'free_by_wave','output':str(runs_dir()),'title':'Observed and model-implied growth','xlabel':'','ylabel':'Score'}.items()}
        self.forms={k:tk.BooleanVar(value=True) for k in FACTORS};self.fixed={f:tk.StringVar(value='free') for f in ('I','S','Q')};self.columns=[];self.mapping=[]
        top=ttk.Frame(root);top.pack(fill='x',padx=12,pady=8)
        ttk.Button(top,text=tr('← 返回首页'),command=self.go_home).pack(side='left',padx=(0,12))
        ttk.Label(top,text=tr('LGCM · 潜变量增长曲线模型'),font=('',19,'bold')).pack(side='left');ttk.Button(top,text=tr('使用手册'),command=lambda:open_manual(self.root)).pack(side='right');ttk.Button(top,text=tr('打开已有分析…'),command=self.reopen).pack(side='right',padx=8)
        self.book=ttk.Notebook(root);self.book.pack(fill='both',expand=True,padx=12,pady=8);self.pages=[]
        # Same seven-step workflow as CLPM/RI-CLPM; quality and export have subpages.
        main=[]
        for name in (tr('1 数据'),tr('2 变量映射'),tr('3 测量质量'),tr('4 模型设定'),tr('5 运行与拟合'),'6 Results Studio',tr('7 审核与导出')):
            f=ttk.Frame(self.book,padding=14);self.book.add(f,text=name);main.append(f)
        data_tabs=ttk.Notebook(main[0]);data_tabs.pack(fill='both',expand=True)
        data=ttk.Frame(data_tabs,padding=12);quality=ttk.Frame(data_tabs,padding=12);data_tabs.add(data,text=tr('导入与设置'));data_tabs.add(quality,text=tr('数据质量检查'));self.data_tabs=data_tabs
        self.pages=[scroll_form(data),scroll_form(main[1]),quality,main[2],scroll_form(main[3]),main[4],main[5],main[6],main[6]]
        self.build()
        for key in ('data','layout','sheet','id','wave_column','waves','times','minimum','missing','scale_min','scale_max'):
            self.v[key].trace_add('write',self.invalidate_quality)
        self.poll_job=self.root.after(150,self.poll);self.root.protocol('WM_DELETE_WINDOW',self.close)
    def entry(self,parent,label,key,row,choices=None):
        parent.columnconfigure(1,weight=1)
        ttk.Label(parent,text=label,wraplength=240,justify='left').grid(row=row,column=0,sticky='w',pady=7)
        w=ttk.Combobox(parent,textvariable=self.v[key],values=choices,state='readonly',width=36) if choices is not None else ttk.Entry(parent,textvariable=self.v[key],width=44)
        w.grid(row=row,column=1,sticky='ew',padx=8);return w
    def text(self,parent):
        return readable_text(parent)
    def build(self):
        p=self.pages[0];self.entry(p,tr('数据文件'),'data',0);ttk.Button(p,text=tr('选择数据文件…'),command=self.choose).grid(row=0,column=2)
        self.entry(p,tr('数据格式'),'layout',1,['wide','long']).bind('<<ComboboxSelected>>',lambda e:self.map_widgets())
        self.entry(p,tr('Excel 工作表（名称或从 0 起的序号）'),'sheet',2);ttk.Button(p,text=tr('重新读取列名'),command=self.read_columns).grid(row=2,column=2)
        self.entry(p,tr('结果保存位置'),'output',3);ttk.Button(p,text=tr('浏览…'),command=lambda:self.folder('output')).grid(row=3,column=2)
        bind_choices(self.entry(p,tr('数据性质'),'sample_type',4,[]),self.v['sample_type'],[('empirical',tr('真实数据')),('simulated',tr('模拟数据'))])
        ttk.Button(p,text=tr('载入模拟示例'),command=self.load_demo).grid(row=4,column=2,padx=8)
        ttk.Label(p,text=tr('准备时复制原始数据快照；每个候选有独立目录。重新估计会创建新批次。\n本阶段仅支持连续总分；不把个体不同时间自动合并成共同时间。'),wraplength=800).grid(row=5,column=0,columnspan=3,sticky='w',pady=20)
        p=self.pages[1];self.idbox=self.entry(p,tr('被试 ID 列'),'id',0,[]);self.wavebox=self.entry(p,tr('波次列（长表）'),'wave_column',1,[])
        for i,(label,key) in enumerate([(tr('构念显示名称'),'name'),(tr('波次编码（逗号分隔，3–8个）'),'waves'),(tr('真实测量时间（逗号分隔）'),'times'),(tr('时间单位'),'unit'),(tr('截距参考时间'),'origin')],2):self.entry(p,label,key,i)
        ttk.Button(p,text=tr('按波次数刷新总分映射'),command=self.map_widgets).grid(row=7,column=1,sticky='w');self.map_frame=ttk.Frame(p);self.map_frame.grid(row=8,column=0,columnspan=3,sticky='ew');self.map_widgets()
        p=self.pages[2];controls=ttk.Frame(p);controls.pack(fill='x');ttk.Label(controls,text=tr('最低有效波次')).pack(side='left');ttk.Spinbox(controls,from_=1,to=8,textvariable=self.v['minimum'],width=5).pack(side='left',padx=8);ttk.Label(controls,text=tr('额外缺失编码（逗号分隔；可留空）')).pack(side='left');ttk.Entry(controls,textvariable=self.v['missing'],width=18).pack(side='left',padx=8);ttk.Button(controls,text=tr('检查数据与映射'),command=self.check).pack(side='left');self.quality_note=tk.StringVar(value=tr('完成变量映射后点击检查；不需先运行Mplus。'));ttk.Label(p,textvariable=self.quality_note,wraplength=1050).pack(anchor='w',pady=8)
        self.quality_wave=table(p);ttk.Label(p,text=tr('有效波次数分布（用于检查增长信息是否过少）')).pack(anchor='w');self.quality_patterns=table(p)
        p=self.pages[3];bar=ttk.Frame(p);bar.pack(fill='x')
        ttk.Button(bar,text=tr('刷新测量质量'),command=self.check).pack(side='left');ttk.Button(bar,text=tr('逐波选择题项（可选）'),command=self.pick_quality_items).pack(side='left',padx=8);ttk.Button(bar,text=tr('本页说明'),command=self.help).pack(side='left')
        bounds=ttk.Frame(p);bounds.pack(anchor='w',pady=8)
        for key,label in [('scale_min',tr('总分理论最小值')),('scale_max',tr('总分理论最大值'))]:ttk.Label(bounds,text=label).pack(side='left');ttk.Entry(bounds,textvariable=self.v[key],width=10).pack(side='left',padx=8)
        ttk.Label(p,text=tr('只有总分：显示跨波稳定性与分布检查，不伪装成信度或等值性。提供题项：计算各波内部一致性（α，完整个案法）；须先完成反向计分。'),wraplength=1050).pack(anchor='w',pady=8)
        ttk.Label(p,text=tr('各波内部一致性 / 数据可用性')).pack(anchor='w');self.reliability_table=table(p)
        ttk.Label(p,text=tr('总分跨波关联（逐对有效样本；不等于测量等值性）')).pack(anchor='w');self.stability_table=table(p)
        ttk.Label(p,text=tr('纵向测量等值性：本版LGCM尚未执行题项CFA。需要独立检验结构、载荷与截距等值；α高或跨波相关高均不能替代。'),wraplength=1050).pack(anchor='w',pady=8)
        p=self.pages[4]
        for i,(f,name) in enumerate(FORMS.items()):ttk.Checkbutton(p,text=name,variable=self.forms[f]).grid(row=i,column=0,sticky='w',pady=10)
        self.entry(p,tr('估计量'),'estimator',3,['MLR','ML']);self.entry(p,tr('观测残差方差'),'residual',4,['free_by_wave','equal_across_wave'])
        ttk.Label(p,text=tr('增长方差：填 free 或明确的非负固定值；0会同时固定相关协方差为0。\n下面设置用于所有选中候选的相应因子。'),wraplength=750).grid(row=5,column=0,columnspan=3,sticky='w',pady=12)
        for i,f in enumerate(('I','S','Q'),6):ttk.Label(p,text=f+tr(' 方差')).grid(row=i,column=0,sticky='w');ttk.Entry(p,textvariable=self.fixed[f],width=14).grid(row=i,column=1,sticky='w')
        ttk.Label(p,text=tr('条件 / 平行过程 / 多组：后续阶段开放。\n修改设置不会改写已冻结结果；需新建运行。')).grid(row=9,column=0,columnspan=3,sticky='w',pady=16)
        p=self.pages[5];bar=ttk.Frame(p);bar.pack(fill='x');ttk.Label(bar,text=tr('Mplus 程序')).pack(side='left');ttk.Entry(bar,textvariable=self.v['mplus'],width=55).pack(side='left');ttk.Button(bar,text=tr('浏览…'),command=self.choose_mplus).pack(side='left')
        bar=ttk.Frame(p);bar.pack(fill='x',pady=12)
        for label,cmd in [(tr('新建并准备'),lambda:self.start('prepare')),(tr('新建并运行全部'),lambda:self.start('all')),(tr('继续估计'),lambda:self.start('estimate')),(tr('读取输出并更新报告'),lambda:self.start('report')),(tr('取消运行'),self.cancel)]:ttk.Button(bar,text=label,command=cmd).pack(side='left',padx=4)
        self.log=self.text(p)
        p=self.pages[6];bar=ttk.Frame(p);bar.pack(fill='x');ttk.Label(bar,text=tr('候选模型')).pack(side='left');self.selected=tk.StringVar();self.selectbox=ttk.Combobox(bar,textvariable=self.selected,state='readonly');self.selectbox.pack(side='left',padx=6);self.selectbox.bind('<<ComboboxSelected>>',lambda e:self.show_result())
        for label,cmd in [(tr('刷新结果'),self.refresh),(tr('打开报告'),self.open_report),(tr('导入此候选.out'),self.import_out)]:ttk.Button(bar,text=label,command=cmd).pack(side='left',padx=4)
        self.studio=ResultsStudio(p,self.result_source)
        ttk.Button(self.studio.pages[tr('图形')],text=tr('编辑增长曲线显示'),command=self.edit_curve).pack(anchor='w')
        self.review_panel=ReviewPanel(self.pages[7],self.result_source,('measurement_comparability','missingness_MAR','sample_information','fit_and_residuals','time_units','noncausal_interpretation'),self.export,self.open_result_folder,lambda:bool(self.proc and self.proc.poll() is None))
        ttk.Button(self.review_panel.pages[tr('报告导出')],text=tr('保存当前设置 JSON'),command=self.save_config).pack(anchor='w',pady=16)
    def result_source(self):
        return self.dest() if self.batch and self.selected.get() else None
    def open_result_folder(self):
        p=self.result_source()
        if p:webbrowser.open(p.as_uri())
    def edit_curve(self):
        if not self.result_source():return
        win=tk.Toplevel(self.root);win.title(tr('增长曲线显示'));win.geometry('1100x760')
        edit=ttk.Frame(win);edit.pack(fill='x')
        for label,key in [(tr('标题'),'title'),(tr('横轴'),'xlabel'),(tr('纵轴'),'ylabel')]:ttk.Label(edit,text=label).pack(side='left');ttk.Entry(edit,textvariable=self.v[key],width=20).pack(side='left')
        ttk.Button(edit,text=tr('保存图和图注'),command=self.save_figure).pack(side='left')
        self.plot_frame=ttk.Frame(win);self.plot_frame.pack(fill='both',expand=True);self.plot()
    def load_demo(self):
        if self.proc and self.proc.poll() is None:return self.error(tr('请先等待当前运行结束或取消，再载入示例'))
        try:
            folder=self.appdir/'examples'/'lgcm';c=localize_example(read_json(folder/'config.json'));data=folder/c['data_file']
            if not data.is_file():raise ValueError(tr('示例数据文件缺失：')+str(data))
            values={'data':str(data),'sample_type':'simulated','layout':c['layout'],'sheet':str(c.get('sheet',0)),
                    'id':c['id'],'wave_column':c.get('wave_column') or '', 'name':c['constructs'][0]['name'],
                    'waves':','.join(c['waves']),'times':','.join(map(str,c['times'])),'unit':c['time_unit'],
                    'origin':str(c['time_origin']),'minimum':str(c['lgcm']['missing']['min_observed_waves']),
                    'missing':','.join(map(str,c['missing_codes'])),'estimator':c['estimator'],'residual':'free_by_wave'}
            for key,value in values.items():self.v[key].set(value)
            self.quality_items=c.get('quality_settings',{}).get('item_columns',[])
            self.v['scale_min'].set('');self.v['scale_max'].set('')
            self.read_columns()
            for variable,column in zip(self.mapping,c['constructs'][0]['columns']):variable.set(column)
            for variable in self.forms.values():variable.set(True)
            for variable in self.fixed.values():variable.set('free')
            self.check();select_page(self.book,self.pages[1])
            self.log.insert('end',tr('已载入SIMULATED示例并填写全部映射；可直接选择“新建并运行全部”。\n'))
        except Exception as e:self.error(e)
    def go_home(self):
        if self.proc and self.proc.poll() is None:return self.error(tr('模型仍在运行。请先取消或等待结束，再返回首页。'))
        self.stop_polling()
        if self.on_back:self.on_back()
        else:
            self.root.destroy()
            from .home import main
            main()
    def stop_polling(self):
        if self.poll_job is not None:
            self.root.after_cancel(self.poll_job);self.poll_job=None
    def folder(self,key):
        p=filedialog.askdirectory()
        if p:self.v[key].set(p)
    def choose_mplus(self):
        p=filedialog.askopenfilename()
        if p:self.v['mplus'].set(p)
    def choose(self):
        p=filedialog.askopenfilename(filetypes=[('Data','*.csv *.xlsx')])
        if p:self.v['data'].set(p);self.read_columns()
    def read_columns(self):
        try:
            p=Path(self.v['data'].get());sheet=self.v['sheet'].get();sheet=int(sheet) if sheet.isdigit() else sheet
            d=pd.read_excel(p,sheet_name=sheet,nrows=0) if p.suffix.lower()=='.xlsx' else pd.read_csv(p,nrows=0,encoding='utf-8-sig');self.columns=list(d.columns)
            self.idbox.configure(values=self.columns);self.wavebox.configure(values=self.columns)
            if not self.v['id'].get() and self.columns:self.v['id'].set(self.columns[0])
            self.map_widgets()
        except Exception as e:self.error(e)
    def map_widgets(self):
        old=[v.get() for v in self.mapping]
        for w in self.map_frame.winfo_children():w.destroy()
        waves=[w.strip() for w in self.v['waves'].get().split(',')];names=waves if self.v['layout'].get()=='wide' else [tr('各波共用总分列')];self.mapping=[]
        for i,name in enumerate(names[:8]):
            v=tk.StringVar(value=old[i] if i<len(old) else '');self.mapping.append(v);v.trace_add('write',self.invalidate_quality);ttk.Label(self.map_frame,text=name).grid(row=i,column=0,sticky='w');ttk.Combobox(self.map_frame,textvariable=v,values=self.columns,state='readonly',width=50).grid(row=i,column=1,sticky='w',padx=8,pady=2)
    def config(self,model_checks=True):
        vs={k:v.get().strip() for k,v in self.v.items()};sheet=int(vs['sheet']) if vs['sheet'].isdigit() else vs['sheet'];candidates=[]
        for f,on in self.forms.items():
            if not on.get():continue
            v=candidate(f);v['observed_residuals']['variance']=vs['residual']
            for factor in FACTORS[f]:
                val=self.fixed[factor].get().strip();v['processes'][0]['factor_variances'][factor]={'mode':'free'} if val=='free' else {'mode':'fixed','value':float(val)}
            candidates.append(v)
        c={'schema_version':'lgcm-v1','model_id':MODEL,'language':interface_language(),'project':'LGCM','sample_type':vs.get('sample_type','empirical'),'data_file':str(Path(vs['data']).resolve()),'output_dir':str(Path(vs['output']).resolve()/('LGCM_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))),'file_format':Path(vs['data']).suffix[1:].lower(),'sheet':sheet,'id':vs['id'],'layout':vs['layout'],'wave_column':vs['wave_column'],'waves':[v.strip() for v in vs['waves'].split(',')],'times':[float(v) for v in vs['times'].split(',')],'time_unit':vs['unit'],'time_origin':float(vs['origin']),'constructs':[{'id':'score','name':vs['name'],'columns':[v.get() for v in self.mapping]}],'estimator':vs['estimator'],'mplus_executable':vs['mplus'],'missing_codes':[float(v) for v in vs['missing'].split(',') if v.strip()],'lgcm':{'candidates':candidates,'covariates':[],'grouping':None,'measurement':{'enabled':False},'missing':{'score_strategy':'likelihood','min_observed_waves':int(vs['minimum'])}}}
        c['quality_settings']={'scale_min':float(vs['scale_min']) if vs.get('scale_min') else None,'scale_max':float(vs['scale_max']) if vs.get('scale_max') else None,'item_columns':getattr(self,'quality_items',[])}
        validate(c,model_checks=model_checks);return c
    def check(self):
        try:
            c=self.config(model_checks=False);d,m=load(c,Path.cwd(),model_checks=False);self.render_quality(c,d,m,Path.cwd())
        except Exception as e:self.error(e)
    def invalidate_quality(self,*args):
        if not hasattr(self,'quality_note'):return
        self.quality_note.set(tr('设置已改变：请重新检查数据/测量质量，以下旧结果已清空。'))
        for widget in (self.quality_wave,self.quality_patterns,self.reliability_table,self.stability_table):widget.delete(*widget.get_children())
    def render_quality(self,c,d,meta,base):
        with using(run_language(c)):q=assess_quality(c,d,meta,base)
        self.quality_note.set(q['notes'])
        for widget,key in [(self.quality_wave,'wave'),(self.quality_patterns,'patterns'),(self.reliability_table,'reliability'),(self.stability_table,'stability')]:fill_table(widget,q[key])
    def pick_quality_items(self):
        waves=[v.strip() for v in self.v['waves'].get().split(',')]
        if len(self.quality_items)!=len(waves):self.quality_items=[[] for _ in waves]
        win=tk.Toplevel(self.root);win.title(tr('逐波题项：先完成反向计分'));win.geometry('850x550');notebook=ttk.Notebook(win);notebook.pack(fill='both',expand=True);boxes=[]
        for k,wave in enumerate(waves):
            f=ttk.Frame(notebook);notebook.add(f,text=wave);box=tk.Listbox(f,selectmode='extended',exportselection=False);box.pack(fill='both',expand=True)
            for i,col in enumerate(self.columns):
                box.insert('end',col)
                if col in self.quality_items[k]:box.selection_set(i)
            boxes.append(box)
        def save():
            self.quality_items=[[box.get(i) for i in box.curselection()] for box in boxes];win.destroy();self.invalidate_quality();self.check()
        ttk.Label(win,text=tr('Cmd/Ctrl多选。每波至少2题；这里只计算内部一致性，不会把题项加入增长模型。')).pack(pady=8);ttk.Button(win,text=tr('保存并检查'),command=save).pack(pady=8)
    def start(self,stage):
        if self.proc and self.proc.poll() is None:return self.error(tr('正在运行，请等待或取消'))
        try:
            if stage in ('all','prepare'):
                c=self.config();self.batch=Path(c['output_dir']);self.batch.mkdir(parents=True);cfg=self.batch/'request_config.json';write_json(cfg,c);self.current_config=c
            else:
                if not self.batch:raise ValueError(tr('请先准备或打开批次'))
                c=read_json(self.batch/'batch_config.json');c['mplus_executable']=self.v['mplus'].get().strip();cfg=self.batch/'resume_config.json';write_json(cfg,c)
            self.log.insert('end','\n'+stage+tr('：')+str(self.batch)+'\n');select_page(self.book,self.pages[5])
            self.proc=subprocess.Popen(cli_command(stage,'--config',cfg),cwd=str(cfg.parent),env=child_env(run_language(read_json(cfg))),**popen_options(),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
            def read(proc):
                for line in proc.stdout:self.q.put(('log',line))
                proc.stdout.close();self.q.put(('done',proc.wait()))
            threading.Thread(target=read,args=(self.proc,),daemon=True).start()
        except Exception as e:self.error(e)
    def poll(self):
        try:
            while True:
                kind,msg=self.q.get_nowait()
                if kind=='log':self.log.insert('end',msg);self.log.see('end')
                else:self.log.insert('end',tr('进程结束：')+str(msg)+'\n');self.refresh()
        except queue.Empty:pass
        self.poll_job=self.root.after(150,self.poll)
    def cancel(self):
        if self.proc and self.proc.poll() is None:
            if os.name=='nt':subprocess.run(['taskkill','/PID',str(self.proc.pid),'/T','/F'],capture_output=True,**popen_options())
            else:self.proc.terminate()
            self.log.insert('end',tr('已请求取消；正在终止Mplus并保存状态。\n'))
    def reopen(self):
        p=filedialog.askdirectory(title=tr('选择含batch_manifest.json的LGCM批次'))
        if not p:return
        try:self.batch=Path(p);self.current_config=read_json(self.batch/'batch_config.json');self.refresh();select_page(self.book,self.pages[6])
        except Exception as e:self.error(e)
    def refresh(self):
        if not self.batch or not (self.batch/'batch_manifest.json').exists():return
        m=read_json(self.batch/'batch_manifest.json');names=list(m['candidates']);self.selectbox.configure(values=names)
        if self.selected.get() not in names:self.selected.set(names[0])
        self.show_result()
    def dest(self):
        if not self.batch or not self.selected.get():raise ValueError(tr('请先打开批次并选择候选'))
        return self.batch/'candidates'/self.selected.get()
    def show_result(self):
        try:
            out=self.dest();self.studio.refresh();self.review_panel.refresh()
            if (out/'analysis_spec.json').exists():
                frozen=read_json(out/'analysis_spec.json');data,meta=load(frozen,out,model_checks=False);self.render_quality(frozen,data,meta,out)
        except Exception as e:self.error(e)
    def plot(self):
        for child in self.plot_frame.winfo_children():child.destroy()
        out=self.dest()
        if not (out/'analysis_result.json').exists():return
        c=read_json(out/'analysis_spec.json');r=read_json(out/'analysis_result.json');settings=read_json(out/'display_settings.json') if (out/'display_settings.json').exists() else {}
        for key in ('title','xlabel','ylabel'):self.v[key].set(settings.get(key,{'title':'Observed and model-implied growth','xlabel':'Time ('+c['time_unit']+')','ylabel':'Score'}[key]))
        with using(run_language(c)):fig,_,_=curve(c,pd.read_csv(out/'table2_descriptives.csv'),r['parameters'],settings,r['diagnostics']['publishable'])
        self.canvas=FigureCanvasTkAgg(fig,master=self.plot_frame);self.canvas.draw();NavigationToolbar2Tk(self.canvas,self.plot_frame);self.canvas.get_tk_widget().pack(fill='both',expand=True)
    def save_figure(self):
        try:
            out=self.dest();project=Project(out)
            with project.lock():
                c=project.frozen_config()
                from ..core.workflow import code_hash
                project.verify(c,out,code_hash());m=project.load();r=read_json(out/'analysis_result.json')
                from ..core.io import sha256
                if sha256(out/'model.out')!=r['raw_output_hash'] or sha256(out/'analysis_result.json')!=m['artifacts']['analysis_result.json']['sha256']:raise ValueError(tr('结果被修改，不能更新图形'))
                write_json(out/'display_settings.json',{k:self.v[k].get() for k in ('title','xlabel','ylabel')});
                with using(run_language(c)):results(c,out)
                project.update(artifacts=project.collect())
            self.plot();self.studio.refresh()
        except Exception as e:self.error(e)
    def open_report(self):
        try:
            p=self.dest()/'report_zh.html'
            if not p.exists():raise ValueError(tr('报告尚未生成'))
            webbrowser.open(p.as_uri())
        except Exception as e:self.error(e)
    def import_out(self):
        if self.proc and self.proc.poll() is None:return self.error(tr('请等待运行结束'))
        p=filedialog.askopenfilename(filetypes=[('Mplus output','*.out')])
        if not p:return
        try:
            from ..models.lgcm.batch import import_output
            import_output(self.batch,self.selected.get(),p);self.refresh()
        except Exception as e:self.error(e)
    def export(self):
        try:
            from ..core.export import export_report_package
            p=filedialog.asksaveasfilename(defaultextension='.zip',initialfile='LGCM_report.zip')
            if p:export_report_package(self.dest(),p);messagebox.showinfo(tr('完成'),tr('已导出：')+p)
        except Exception as e:self.error(e)
    def save_config(self):
        try:
            c=self.config();p=filedialog.asksaveasfilename(defaultextension='.json')
            if p:write_json(p,c)
        except Exception as e:self.error(e)
    def help(self):
        win=tk.Toplevel(self.root);win.title(tr('LGCM 模块指南'));win.geometry('820x720');t=self.text(win);set_document(t,HELP)
    def close(self):
        if self.proc and self.proc.poll() is None:self.error(tr('请先取消运行，待进程结束后关闭，以保留状态。'));return
        self.stop_polling();self.root.destroy()
    def error(self,e):messagebox.showerror('LGCM',str(e))
