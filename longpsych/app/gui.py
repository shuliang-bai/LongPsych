from ..i18n import tr,trf,interface_language,language_of
from .result_ui import ResultsStudio,ReviewPanel
"""Local Tk UI; no server, uploads, or JSON editing required."""
from pathlib import Path
import csv, datetime, json, os, queue, subprocess, sys, threading
import tkinter as tk
from .common_ui import configure_window,return_home,readable_text,set_document,scroll_form,table,fill_table,open_manual,bind_choices
from tkinter import ttk, filedialog, messagebox

from .. import __version__
from ..runtime import RESOURCE_ROOT as ROOT,runs_dir,cli_command,child_env,popen_options,default_mplus
from ..core.io import semantic_config
from ..core.export import export_report_package
NONE=tr('（不使用）')

def build_config(values, demographics, output):
    if not Path(values['data']).is_file(): raise ValueError(tr('请先选择一个CSV数据文件。'))
    cols=[values[k] for k in ('id','time','x','y')]
    if any(not x or x==NONE for x in cols) or len(set(cols))!=4:
        raise ValueError(tr('请选择四个不同的列：被试编号、时间、X、Y。'))
    slots=int(values['slots']); chains=int(values['chains']); iterations=int(values['iterations'])
    if slots<2 or chains<2 or iterations<100: raise ValueError(tr('计划次数至少2，链数至少2，最小迭代次数至少100。'))
    if not values['xlabel'].strip() or not values['ylabel'].strip(): raise ValueError(tr('请填写X和Y的显示名称。'))
    def bounds(key):
        lo=values.get(key+'min','').strip(); hi=values.get(key+'max','').strip()
        if not lo and not hi: return None
        if not lo or not hi: raise ValueError(tr('量表范围须同时填写最小值和最大值，或同时留空。'))
        a,b=float(lo),float(hi)
        if not a<b: raise ValueError(tr('量表最小值必须小于最大值。'))
        return [a,b]
    codes=[]
    for v in values.get('missing','').replace('，',',').split(','):
        v=v.strip()
        if v:
            try: codes.append(float(v))
            except ValueError: codes.append(v)
    return {'language':interface_language(),'project':values.get('name',tr('DSEM研究')).strip() or tr('DSEM研究'),
      'sample_type':'SIMULATED DATA' if values['sample']==tr('模拟数据') else 'REAL DATA',
      'data_file':str(Path(values['data']).resolve()),'output_dir':str(Path(output).resolve()),
      'id':values['id'],'time':values['time'],'planned_slots':slots,'time_unit':values['unit'],
      'missing_codes':codes,'x':{'column':values['x'],'label':values['xlabel'],'range':bounds('x')},
      'y':{'column':values['y'],'label':values['ylabel'],'range':bounds('y')},'demographics':demographics,
      'estimation':{'chains':chains,'min_iterations':iterations,'seed':int(values['seed']),'random_effect_covariance':values.get('recov','free')},
      'mplus_executable':values['mplus'].strip() or None}

class App:
    def __init__(self,root,on_back=None):
        self.on_back=on_back;self.poll_job=None
        configure_window(root)
        self.root=root; root.title(tr('LongPsych · DSEM · v')+__version__); root.geometry('1240x880'); root.minsize(1050,720)
        style=ttk.Style(); style.theme_use('clam'); style.configure('TButton',padding=7); style.configure('TNotebook.Tab',padding=(18,8))
        self.v={}; self.combos={}; self.demo_rows=[]; self.demographics=[]; self.events=queue.Queue(); self.busy=False; self.active=None; self.process=None
        default={'name':tr('我的DSEM研究'),'data':'','id':'','time':'','x':'','y':'','xlabel':'','ylabel':'','slots':'40','unit':tr('一天（每日一次）'),
          'sample':tr('真实数据'),'xmin':'','xmax':'','ymin':'','ymax':'','missing':'-999','chains':'4','iterations':'10000','seed':'20260928','recov':'free','mplus':default_mplus(),
          'outputbase':str(runs_dir())}
        for k,val in default.items(): self.v[k]=tk.StringVar(value=val)
        header=ttk.Frame(root,padding=(20,16)); header.pack(fill='x')
        ttk.Button(header,text=tr('← 返回首页'),command=lambda:return_home(self)).pack(anchor='w',pady=(0,8))
        ttk.Button(header,text=tr('用户指南'),command=lambda:open_manual(self.root,'dsem')).pack(anchor='e')
        ttk.Label(header,text=tr('DSEM · 动态结构方程模型'),font=('',20,'bold')).pack(anchor='w')
        ttk.Label(header,text=tr('选择数据 → 指定变量 → 运行分析 → 查看图表与报告。无需编辑配置文件。')).pack(anchor='w',pady=(6,0))
        self.tabs=ttk.Notebook(root); self.tabs.pack(fill='both',expand=True,padx=18)
        self.data_tab=ttk.Frame(self.tabs,padding=16); self.demo_tab=ttk.Frame(self.tabs,padding=16); self.run_tab=ttk.Frame(self.tabs,padding=16); self.out_tab=ttk.Frame(self.tabs,padding=16)
        for f,title in [(self.data_tab,tr('1 数据与变量')),(self.demo_tab,tr('2 人口学')),(self.run_tab,tr('3 运行与拟合')),(self.out_tab,'4 Results Studio')]: self.tabs.add(f,text=title)
        self.review_tab=ttk.Frame(self.tabs,padding=16);self.tabs.add(self.review_tab,text=tr('5 审核与导出'))
        self.data_tab=scroll_form(self.data_tab);self.demo_tab=scroll_form(self.demo_tab)
        self.data_ui(); self.demo_ui(); self.run_ui(); self.output_ui()
        self.status=tk.StringVar(value=tr('先点击“载入模拟示例”，或选择你自己的CSV文件。'))
        ttk.Label(root,textvariable=self.status,padding=14,wraplength=1000).pack(side='bottom',fill='x',before=self.tabs)
        self.poll_job=root.after(150,self.poll); root.protocol('WM_DELETE_WINDOW',self.close)
    def entry(self,parent,label,key,row,col=0,width=24):
        ttk.Label(parent,text=label).grid(row=row,column=col,sticky='w',padx=5,pady=6)
        e=ttk.Entry(parent,textvariable=self.v[key],width=width); e.grid(row=row,column=col+1,sticky='ew',padx=5,pady=6); return e
    def combo(self,parent,label,key,row,col=0,values=()):
        ttk.Label(parent,text=label).grid(row=row,column=col,sticky='w',padx=5,pady=6)
        e=ttk.Combobox(parent,textvariable=self.v[key],values=values,state='readonly',width=24); e.grid(row=row,column=col+1,sticky='ew',padx=5,pady=6); self.combos[key]=e
        return e
    def data_ui(self):
        top=ttk.Frame(self.data_tab); top.pack(fill='x')
        ttk.Button(top,text=tr('选择数据文件…'),command=self.choose_data).pack(side='left')
        ttk.Button(top,text=tr('载入模拟示例'),command=self.demo).pack(side='left',padx=8)
        ttk.Button(top,text=tr('打开已有分析…'),command=self.load_project).pack(side='left')
        ttk.Label(self.data_tab,textvariable=self.v['data'],wraplength=950).pack(anchor='w',pady=9)
        grid=ttk.Frame(self.data_tab); grid.pack(fill='x'); grid.columnconfigure(1,weight=1); grid.columnconfigure(3,weight=1)
        self.entry(grid,tr('研究名称'),'name',0); self.combo(grid,tr('数据性质'),'sample',0,2,[tr('真实数据'),tr('模拟数据')])
        self.combo(grid,tr('被试 ID 列'),'id',1); self.combo(grid,tr('时间列（计划测量序号）'),'time',1,2)
        self.combo(grid,tr('变量 X 列'),'x',2).bind('<<ComboboxSelected>>',lambda e:self.v['xlabel'].set(self.v['x'].get()))
        self.entry(grid,tr('X 显示名称'),'xlabel',2,2)
        self.combo(grid,tr('变量 Y 列'),'y',3).bind('<<ComboboxSelected>>',lambda e:self.v['ylabel'].set(self.v['y'].get()))
        self.entry(grid,tr('Y 显示名称'),'ylabel',3,2)
        self.entry(grid,tr('每人计划测量次数'),'slots',4); self.entry(grid,tr('一个时间间隔代表'),'unit',4,2)
        self.entry(grid,tr('X 最小值（可留空）'),'xmin',5); self.entry(grid,tr('X 最大值（可留空）'),'xmax',5,2)
        self.entry(grid,tr('Y 最小值（可留空）'),'ymin',6); self.entry(grid,tr('Y 最大值（可留空）'),'ymax',6,2)
        self.entry(grid,tr('缺失值编码（逗号分隔）'),'missing',7)
        ttk.Label(self.data_tab,text=tr('适用范围：双变量连续得分、共同计划时间网格、一阶滞后。时间列须为1开始的计划序号；漏测后不要重新编号。日期字符串、隔夜不等间隔及三变量中介需另行处理。'),wraplength=930).pack(anchor='w',pady=15)
        ttk.Label(self.data_tab,text=tr('示例数据：ID + 时间 + X + Y + 年龄/性别等。一行是一个人一次测量。人口学变量下一页选择。'),wraplength=930).pack(anchor='w')
    def demo_ui(self):
        ttk.Label(self.demo_tab,text=tr('选择需要描述的人口学变量。按唯一被试计数；同一个人的人口学信息应保持一致。'),wraplength=930).pack(anchor='w')
        form=ttk.Frame(self.demo_tab); form.pack(fill='x',pady=10)
        self.democol=tk.StringVar(); self.demolabel=tk.StringVar(); self.demotype=tk.StringVar(value=tr('连续型（如年龄）'))
        self.democombo=ttk.Combobox(form,textvariable=self.democol,state='readonly',width=22); self.democombo.pack(side='left')
        ttk.Entry(form,textvariable=self.demolabel,width=20).pack(side='left',padx=8)
        ttk.Combobox(form,textvariable=self.demotype,state='readonly',values=[tr('连续型（如年龄）'),tr('分类（如性别）')],width=20).pack(side='left')
        ttk.Button(form,text=tr('添加'),command=self.add_demo).pack(side='left',padx=8)
        self.democombo.bind('<<ComboboxSelected>>',lambda e:self.demolabel.set(self.democol.get()))
        self.demotree=ttk.Treeview(self.demo_tab,columns=('column','label','type'),show='headings',height=7)
        for key,label in [('column',tr('数据列')),('label',tr('显示名称')),('type',tr('类型'))]: self.demotree.heading(key,text=label)
        self.demotree.pack(fill='x'); ttk.Button(self.demo_tab,text=tr('删除选中变量'),command=self.remove_demo).pack(anchor='w',pady=8)
        ttk.Label(self.demo_tab,text=tr('分类变量默认原样显示编码（如1、2），不会猜测其含义。若希望显示“男、女”等名称，请在CSV中用实际类别文本编码。已加载项目的原有编码映射会保留。'),wraplength=930).pack(anchor='w',pady=12)
    def run_ui(self):
        g=ttk.Frame(self.run_tab); g.pack(fill='x'); g.columnconfigure(1,weight=1)
        self.entry(g,tr('结果保存位置'),'outputbase',0,width=70); ttk.Button(g,text=tr('浏览…'),command=self.choose_output).grid(row=0,column=2)
        self.entry(g,tr('Mplus 程序'),'mplus',1,width=70); ttk.Button(g,text=tr('浏览…'),command=self.choose_mplus).grid(row=1,column=2)
        self.entry(g,tr('链数'),'chains',2); self.entry(g,tr('最小迭代次数'),'iterations',3); self.entry(g,tr('随机种子'),'seed',4)
        self.combo(g,tr('随机效应协方差'),'recov',5);bind_choices(self.combos['recov'],self.v['recov'],[('free',tr('自由估计（推荐）')),('zero',tr('固定为 0（简化模型）'))])
        ttk.Label(self.run_tab,text=tr('不安装Mplus也能完成准备。完整估计需要可运行DSEM的Mplus版本与许可；Mac请选择应用包内命令行可执行程序，或填写可用的mplus命令。'),wraplength=930).pack(anchor='w',pady=8)
        b=ttk.Frame(self.run_tab); b.pack(fill='x',pady=8)
        self.buttons=[]
        for text,stage in [(tr('新建并准备'),'prepare'),(tr('新建并运行全部'),'all'),(tr('继续估计'),'estimate'),(tr('读取输出并更新报告'),'report')]:
            button=ttk.Button(b,text=text,command=lambda s=stage:self.start(s)); button.pack(side='left',padx=(0,8)); self.buttons.append(button)
        self.log=tk.Text(self.run_tab,height=9,wrap='word'); self.log.pack(fill='both',expand=True)
    def output_ui(self):
        self.studio=ResultsStudio(self.out_tab,lambda:self.active)
        self.review_panel=ReviewPanel(self.review_tab,lambda:self.active,('trace_plots','psr','longer_run','priors','time_structure','stationarity','missingness','model_fit'),self.export_reports,self.open_folder,lambda:self.busy)

    def load_columns(self,path):
        with open(path,encoding='utf-8-sig',newline='') as f: cols=next(csv.reader(f))
        if len(cols)<4: raise ValueError(tr('CSV至少需要4列，且第一行为列名。'))
        if len(set(cols))!=len(cols) or any(not c for c in cols): raise ValueError(tr('列名不能为空或重复。'))
        for k in ['id','time','x','y']: self.combos[k]['values']=cols; self.v[k].set('')
        self.democombo['values']=cols; self.v['data'].set(str(Path(path).resolve())); self.demographics=[]; self.refresh_demo(); self.active=None
        return cols
    def choose_data(self):
        if self.busy: return
        path=filedialog.askopenfilename(filetypes=[('CSV','*.csv')])
        if path:
            try: self.load_columns(path); self.v['sample'].set(tr('真实数据')); self.status.set(tr('数据列已载入，请选择ID、时间、X和Y。'))
            except Exception as e: messagebox.showerror(tr('无法载入'),str(e))
    def demo(self):
        if self.busy: return
        try:
            self.load_columns(ROOT/'examples/dsem/demo_SIMULATED.csv')
            for k,v in {'name':tr('DSEM模拟演示'),'id':'id','time':'day','x':'status','y':'selfesteem','xlabel':tr('当日被尊重感'),'ylabel':tr('当日自尊'),'slots':'40','unit':tr('一天（每日一次）'),'sample':tr('模拟数据'),'xmin':'','xmax':'','ymin':'','ymax':''}.items(): self.v[k].set(v)
            self.demographics=[{'column':'age','label':tr('年龄'),'type':'continuous'},{'column':'sex','label':tr('性别编码'),'type':'categorical'}]; self.refresh_demo(); self.status.set(tr('模拟数据已填好。去“3 运行与拟合”点击“新建并准备”即可。'))
        except Exception as e: messagebox.showerror(tr('错误'),str(e))
    def refresh_demo(self):
        for x in self.demotree.get_children(): self.demotree.delete(x)
        for i,d in enumerate(self.demographics): self.demotree.insert('', 'end',iid=str(i),values=(d['column'],d['label'],tr('连续型') if d['type']=='continuous' else tr('分类')))
    def add_demo(self):
        col=self.democol.get()
        if not col: return
        if any(d['column']==col for d in self.demographics): return
        self.demographics.append({'column':col,'label':self.demolabel.get().strip() or col,'type':'continuous' if self.demotype.get().startswith(tr('连续')) else 'categorical'}); self.refresh_demo()
    def remove_demo(self):
        selected=self.demotree.selection()
        for i in sorted(map(int,selected),reverse=True): self.demographics.pop(i)
        self.refresh_demo()
    def choose_output(self):
        path=filedialog.askdirectory()
        if path: self.v['outputbase'].set(path)
    def choose_mplus(self):
        path=filedialog.askopenfilename(title=tr('选择Mplus可执行程序'))
        if path: self.v['mplus'].set(path)
    def values(self): return {k:v.get() for k,v in self.v.items()}
    def start(self,stage):
        if self.busy: return
        try:
            if stage in ('report','estimate'):
                if not self.active: raise ValueError(tr('先运行准备步骤，或打开已有分析。'))
                cfg=json.loads((self.active/'settings.json').read_text(encoding='utf-8'))
                current=build_config(self.values(),self.demographics,self.active)
                if semantic_config(cfg)!=semantic_config(current): raise ValueError(tr('界面设置与当前分析不同。请恢复原设置，或新建分析后重新估计。'))
                if stage=='report' and not (self.active/'model.out').exists(): raise ValueError(tr('还没有model.out。请先完成Mplus估计。'))
                if stage=='estimate' and not current['mplus_executable']: raise ValueError(tr('请先选择Mplus可执行程序。'))
                (self.active/'settings.json').write_text(json.dumps(current,ensure_ascii=False,indent=2),encoding='utf-8')
            else:
                folder=Path(self.v['outputbase'].get()).expanduser()/datetime.datetime.now().strftime('run_%Y%m%d_%H%M%S_%f')
                cfg=build_config(self.values(),self.demographics,folder)
                if stage=='all' and not cfg['mplus_executable']: raise ValueError(tr('请先选择Mplus可执行程序，或先运行不需要Mplus的准备步骤。'))
                folder.mkdir(parents=True); (folder/'settings.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding='utf-8'); self.active=folder
            self.busy=True
            for b in self.buttons: b.state(['disabled'])
            self.status.set(tr('正在运行。模型估计可能需要较长时间，日志会持续更新。')); self.log.delete('1.0','end')
            threading.Thread(target=self.worker,args=(stage,self.active),daemon=True).start()
        except Exception as e: messagebox.showerror(tr('请检查设置'),str(e))
    def worker(self,stage,folder):
        try:
            proc=subprocess.Popen(cli_command(stage,'--config',folder/'settings.json'),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',env=child_env(language_of(folder)),**popen_options())
            self.process=proc
            with open(folder/'run.log','a',encoding='utf-8') as log:
                for line in proc.stdout: self.events.put(('log',line)); log.write(line); log.flush()
            code=proc.wait(); self.events.put(('done',code))
        except Exception as e: self.events.put(('log',str(e)+'\n')); self.events.put(('done',1))
        finally: self.process=None
    def poll(self):
        try:
            while True:
                kind,value=self.events.get_nowait()
                if kind=='log': self.log.insert('end',value); self.log.see('end')
                else:
                    self.busy=False
                    for b in self.buttons: b.state(['!disabled'])
                    self.status.set(tr('完成。可在“4 结果”查看文件。模型结果仍需诊断核查。') if value==0 else tr('运行未成功；请查看日志中的原因。已有准备文件仍可查看。'))
                    self.refresh_files()
                    if value==0: self.tabs.select(self.out_tab)
        except queue.Empty: pass
        self.poll_job=self.root.after(150,self.poll)
    def refresh_files(self):
        self.studio.refresh();self.review_panel.refresh()

    def open_path(self,p):
        try:
            if sys.platform=='win32': os.startfile(str(p))
            else: subprocess.Popen(['open' if sys.platform=='darwin' else 'xdg-open',str(p)])
        except Exception as e: messagebox.showerror(tr('无法打开'),str(e))
    def open_folder(self):
        if self.active: self.open_path(self.active)
    def load_project(self):
        if self.busy: return
        path=filedialog.askdirectory(title=tr('选择LongPsych分析文件夹'))
        if not path: return
        try:
            folder=Path(path)
            if (folder/'project_manifest.json').exists():
                c=json.loads((folder/'analysis_spec.json').read_text(encoding='utf-8'))
                c['data_file']=str(folder/'data/input.csv'); c['output_dir']=str(folder)
                (folder/'settings.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf-8')
            else:
                raise ValueError(tr('请选择LongPsych v0.3生成的文件夹。旧版请在v0.2中打开，或重新导入CSV建立新项目。'))
            self.load_columns(c['data_file'])
            vals={'name':c['project'],'id':c['id'],'time':c['time'],'x':c['x']['column'],'y':c['y']['column'],'xlabel':c['x']['label'],'ylabel':c['y']['label'],
            'slots':str(c['planned_slots']),'unit':c['time_unit'],'sample':tr('模拟数据') if c['sample_type']=='SIMULATED DATA' else tr('真实数据'),
            'missing':','.join(map(str,c['missing_codes'])),'chains':str(c['estimation']['chains']),'iterations':str(c['estimation']['min_iterations']),
            'seed':str(c['estimation']['seed']),'recov':c['estimation'].get('random_effect_covariance','zero'),'mplus':c['mplus_executable'] or '', 'outputbase':str(folder.parent)}
            for k in ['x','y']:
                bounds=c[k].get('range'); vals[k+'min']=str(bounds[0]) if bounds else ''; vals[k+'max']=str(bounds[1]) if bounds else ''
            for k,v in vals.items(): self.v[k].set(v)
            if Path(c['output_dir']).resolve()!=folder.resolve(): raise ValueError(tr('此项目已移动位置。请新建分析，避免读取其他路径下的结果。'))
            self.demographics=c['demographics']; self.refresh_demo(); self.active=folder; self.refresh_files(); self.status.set(tr('已打开已有分析，可查看文件或读取输出并更新报告。'))
        except Exception as e: messagebox.showerror(tr('无法载入项目'),str(e))
    def export_reports(self):
        if self.busy or not self.active: return
        path=filedialog.asksaveasfilename(title=tr('导出报告包（不含原始数据与ID映射）'),defaultextension='.zip',filetypes=[('ZIP','*.zip')])
        if not path: return
        try:
            export_report_package(self.active,path)
            messagebox.showinfo(tr('已导出'),tr('已导出表格、图片与文字报告。'))
        except Exception as e:messagebox.showerror(tr('导出未完成'),str(e))
    def close(self):
        if self.busy:
            messagebox.showinfo(tr('分析仍在运行'),tr('请等待分析结束后再关闭窗口，以保留完整日志。')); return
        self.root.destroy()

def main():
    root=tk.Tk(); App(root); root.mainloop()
if __name__=='__main__': main()
