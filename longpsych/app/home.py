from ..i18n import tr,trf,LANGUAGES,interface_language,set_interface_language,user_settings,save_user_setting
import sys
import tkinter as tk
from tkinter import ttk
from .common_ui import set_app_icon,open_manual,open_doc
from .. import __version__

def reload_pages():
    # Page modules translate their labels when imported; drop them so the next page uses the new language.
    for name in [n for n in sys.modules if n.startswith('longpsych.app.') and n!=__name__]:del sys.modules[name]

GUIDE='''第一次使用？按下面 5 步，用随附的模拟数据先走一遍，大约 10 分钟。
1. 选模块：在首页按研究问题选择方法。
   · 两个或多个变量是否互相预测（2–6 波）→ CLPM；想分离稳定的个体间差异 → RI-CLPM（至少 3 波）
   · 一个变量随时间如何变化、个体变化速度是否不同 → LGCM
   · 日记或经验取样数据中的个体内关系 → MLM（多层回归与中介）或 DSEM（双变量 VAR(1)）
2. 载入示例：在模块的第 1 页（数据）点“载入模拟示例”，不必准备自己的数据。
3. 核对设置：依次点击上方的步骤页，查看软件自动填好的设置；第一次可以全部保留默认值。
4. 运行：在“运行与拟合”页选择 Mplus 程序（软件通常会自动找到），点“新建并运行全部”。
5. 看结果并导出：在 Results Studio 查看表格、图形和报告草稿，在“审核与导出”页完成审核并导出论文材料 ZIP（不含原始数据和 ID）。
走通一遍后，再在第 1 页导入自己的 CSV 或 Excel 数据，按同样步骤分析（模拟数据的结果不是研究发现）。没有 Mplus 时，可以用“新建并准备”生成语法并检查数据。
每次分析都保存在“文稿（Documents）/LongPsych/runs”下的新文件夹中；报告语言跟随创建分析时的界面语言。想看带截图的步骤，点下方“图文快速上手”；各方法的详细说明见“用户指南”，各模块右上角的“用户指南”按钮也会直接打开对应章节。'''

def show_guide(root):
    win=tk.Toplevel(root);win.title(tr('新手指南'));win.geometry('780x600');win.transient(root)
    buttons=ttk.Frame(win);buttons.pack(side='bottom',pady=8)
    ttk.Button(buttons,text=tr('图文快速上手'),command=lambda:open_doc('LongPsych_快速上手.html')).pack(side='left',padx=6)
    ttk.Button(buttons,text=tr('用户指南'),command=lambda:open_manual(root)).pack(side='left',padx=6)
    ttk.Button(buttons,text=tr('开始使用'),command=win.destroy).pack(side='left',padx=6)
    # Tk word-wrapping keeps a whole Chinese sentence together, so Chinese text wraps by character.
    text=tk.Text(win,wrap='char' if interface_language()=='zh' else 'word',padx=14,pady=12,spacing3=8,font='TkTextFont');bar=ttk.Scrollbar(win,command=text.yview);text.configure(yscrollcommand=bar.set)
    text.insert('1.0',tr(GUIDE));text.configure(state='disabled');bar.pack(side='right',fill='y');text.pack(fill='both',expand=True)
    return win

def show_citation(root):
    from ..citation import citation_text
    win=tk.Toplevel(root);win.title(tr('如何引用'));win.geometry('720x460')
    def copy():root.clipboard_clear();root.clipboard_append(citation_text())
    ttk.Button(win,text=tr('复制'),command=copy).pack(side='bottom',pady=8)
    text=tk.Text(win,wrap='word',padx=12,pady=10);text.insert('1.0',citation_text());text.configure(state='disabled');text.pack(fill='both',expand=True)

def main():
    # Each page owns one event loop; returning never nests another mainloop.
    page='home'
    while page is not None:
        root=tk.Tk();set_app_icon(root);next_page=[None]
        def navigate(target):
            next_page[0]=target;root.destroy()
        if page=='home':
            root.title('LongPsych · v'+__version__);root.geometry('640x520')
            ttk.Label(root,text=tr('LongPsych 分析工作台'),font=('',22,'bold')).pack(pady=26)
            ttk.Label(root,text=tr('选择方法模块。所有变量和输出均在窗口中设置。')).pack(pady=6)
            for key,label in [('clpm',tr('CLPM · 2–4构念 · 2–6波')),('riclpm',tr('RI-CLPM · 2–4构念 · 3–6波')),('lgcm',tr('LGCM · 单构念 · 3–8波')),('dsem',tr('DSEM · 双变量 VAR(1)')),('mlm',tr('MLM · 日记多层回归与中介'))]:
                ttk.Button(root,text=label,command=lambda target=key:navigate(target)).pack(pady=8)
            bar=ttk.Frame(root);bar.pack(side='bottom',pady=14)
            ttk.Label(bar,text='语言 / Language').pack(side='left',padx=6)
            choice=tk.StringVar(value=LANGUAGES[interface_language()])
            box=ttk.Combobox(bar,textvariable=choice,values=list(LANGUAGES.values()),state='readonly',width=10);box.pack(side='left')
            def change_language(event=None):
                lang=next(k for k,v in LANGUAGES.items() if v==choice.get())
                if lang==interface_language():return
                set_interface_language(lang);reload_pages();navigate('home')
            box.bind('<<ComboboxSelected>>',change_language)
            ttk.Button(bar,text=tr('新手指南'),command=lambda:show_guide(root)).pack(side='left',padx=(16,0))
            ttk.Button(bar,text=tr('如何引用'),command=lambda:show_citation(root)).pack(side='left',padx=(8,0))
            if not user_settings().get('guide_shown'):
                # Shown once, on the first launch; the button keeps it reachable afterwards.
                save_user_setting('guide_shown',True);root.after(300,lambda:show_guide(root))
        elif page in ('clpm','riclpm'):
            from .clpm_gui import CLPMApp
            app=CLPMApp(root,on_back=lambda:navigate('home'))
            if page=='riclpm':app.v['model_kind'].set('RI-CLPM');app.model_changed()
        elif page=='lgcm':
            from .lgcm_gui import LGCMApp
            LGCMApp(root,on_back=lambda:navigate('home'))
        elif page=='mlm':
            from .mlm_gui import MLMApp
            MLMApp(root,on_back=lambda:navigate('home'))
        else:
            from .gui import App
            App(root,on_back=lambda:navigate('home'))
        root.mainloop();page=next_page[0]
