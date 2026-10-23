from ..i18n import tr,trf,LANGUAGES,interface_language,set_interface_language
import sys
import tkinter as tk
from tkinter import ttk
from .common_ui import set_app_icon
from .. import __version__

def reload_pages():
    # Page modules translate their labels when imported; drop them so the next page uses the new language.
    for name in [n for n in sys.modules if n.startswith('longpsych.app.') and n!=__name__]:del sys.modules[name]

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
            ttk.Button(bar,text=tr('如何引用'),command=lambda:show_citation(root)).pack(side='left',padx=(16,0))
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
