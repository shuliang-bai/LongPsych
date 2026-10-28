"""Shared desktop styling and read-only result tables."""
from ..i18n import tr,trf
from tkinter import ttk
from ..runtime import RESOURCE_ROOT

def bind_choices(box,var,options):
    """Show readable labels in a read-only combobox while `var` keeps the stored value (options: [(value,label)])."""
    labels=dict(options);values={label:value for value,label in options}
    box.configure(textvariable='',values=[label for _,label in options])
    def show(*args):box.set(labels.get(var.get(),var.get()))
    box.bind('<<ComboboxSelected>>',lambda event:var.set(values.get(box.get(),box.get())))
    var.trace_add('write',show);show()
    return box

def set_app_icon(root):
    try:
        import tkinter as tk
        root._app_icon=tk.PhotoImage(file=str(RESOURCE_ROOT/'longpsych'/'assets'/'icon.png'));root.iconphoto(True,root._app_icon)
    except Exception:pass  # an icon is cosmetic; never block the app on it

def configure_window(root):
    root.geometry('1240x880');root.minsize(1050,720)
    style=ttk.Style(root);style.theme_use('clam')
    style.configure('TButton',padding=7);style.configure('TNotebook.Tab',padding=(18,8))
    style.configure('Treeview',rowheight=29);style.configure('Treeview.Heading',font=('',11,'bold'))
    pending=[False]
    def wrap_labels():
        pending[0]=False
        def visit(parent):
            for child in parent.winfo_children():
                if isinstance(child,ttk.Label):
                    old=int(float(child.cget('wraplength') or 0))
                    if old>300:
                        width=max(320,min(880,parent.winfo_width()-32))
                        if old!=width:child.configure(wraplength=width,justify='left')
                visit(child)
        visit(root)
    def resized(event):
        if event.widget==root and not pending[0]:
            pending[0]=True;root.after_idle(wrap_labels)
    root.bind('<Configure>',resized,add='+')

def table(parent):
    area=ttk.Frame(parent);area.pack(fill='both',expand=True,pady=6)
    tree=ttk.Treeview(area,show='headings');ys=ttk.Scrollbar(area,orient='vertical',command=tree.yview);xs=ttk.Scrollbar(area,orient='horizontal',command=tree.xview)
    tree.configure(yscrollcommand=ys.set,xscrollcommand=xs.set);tree.grid(row=0,column=0,sticky='nsew');ys.grid(row=0,column=1,sticky='ns');xs.grid(row=1,column=0,sticky='ew');area.rowconfigure(0,weight=1);area.columnconfigure(0,weight=1)
    return tree

def fill_table(tree,frame):
    tree.delete(*tree.get_children());keys=[str(i) for i in range(len(frame.columns))];tree.configure(columns=keys)
    for key,label in zip(keys,frame.columns):tree.heading(key,text=label);tree.column(key,width=170,minwidth=95,stretch=False,anchor='center')
    for row in frame.fillna('—').itertuples(index=False,name=None):tree.insert('','end',values=list(row))

def return_home(app):
    from tkinter import messagebox
    if getattr(app,'busy',False):messagebox.showinfo(tr('任务运行中'),tr('请等待当前任务结束后返回首页。'));return
    job=getattr(app,'poll_job',None)
    if job is not None:app.root.after_cancel(job);app.poll_job=None
    callback=getattr(app,'on_back',None)
    if callback:callback()
    else:
        app.root.destroy()
        from .home import main
        main()


def readable_text(parent,height=None):
    import tkinter as tk
    from tkinter.scrolledtext import ScrolledText
    options={'wrap':'word','font':('',12),'padx':16,'pady':12,'spacing1':3,'spacing3':6,'relief':'flat','borderwidth':0,'background':'#ffffff'}
    if height is not None:options['height']=height
    text=ScrolledText(parent,**options);text.pack(fill='both',expand=True)
    text.tag_configure('h1',font=('',19,'bold'),spacing1=12,spacing3=12,foreground='#203f50')
    text.tag_configure('h2',font=('',15,'bold'),spacing1=14,spacing3=8,foreground='#203f50')
    text.tag_configure('h3',font=('',12,'bold'),spacing1=10,spacing3=6)
    text.tag_configure('bullet',lmargin1=12,lmargin2=30,spacing3=6)
    text.tag_configure('notice',foreground='#365b69',lmargin1=10,lmargin2=10,spacing3=10)
    text.tag_configure('strong',font=('',12,'bold'))
    text.tag_configure('code',font=('TkFixedFont',11),background='#f0f3f5',lmargin1=12,lmargin2=12)
    return text


def set_document(widget,content):
    """Render headings, paragraphs and emphasis without showing Markdown syntax."""
    import re
    widget.configure(state='normal');widget.delete('1.0','end');in_code=False
    for line in content.splitlines():
        if line.startswith('```'):in_code=not in_code;continue
        tag='code' if in_code else ''
        if not in_code:
            if line.startswith('# '):tag='h1';line=line[2:]
            elif line.startswith('## '):tag='h2';line=line[3:]
            elif line.startswith('### '):tag='h3';line=line[4:]
            elif line.startswith('> '):tag='notice';line=line[2:]
            elif len(line)<45 and line.endswith('？'):tag='h2'
            elif line.startswith(('- ','• ','□ ')):tag='bullet';line='• '+line[2:]
        for i,part in enumerate(re.split(r'\*\*(.*?)\*\*',line)):
            widget.insert('end',part,(tag,'strong') if i%2 else (tag,))
        widget.insert('end','\n',(tag,))
    widget.configure(state='disabled')


def scroll_form(parent):
    import tkinter as tk
    outer=ttk.Frame(parent);outer.pack(fill='both',expand=True)
    canvas=tk.Canvas(outer,highlightthickness=0,borderwidth=0);bar=ttk.Scrollbar(outer,orient='vertical',command=canvas.yview)
    xbar=ttk.Scrollbar(outer,orient='horizontal',command=canvas.xview)
    canvas.configure(yscrollcommand=bar.set,xscrollcommand=xbar.set);canvas.grid(row=0,column=0,sticky='nsew');bar.grid(row=0,column=1,sticky='ns');xbar.grid(row=1,column=0,sticky='ew');outer.rowconfigure(0,weight=1);outer.columnconfigure(0,weight=1)
    inside=ttk.Frame(canvas,padding=4);window=canvas.create_window((0,0),window=inside,anchor='nw')
    def resize(event=None):
        canvas.configure(scrollregion=canvas.bbox('all'));canvas.itemconfigure(window,width=max(canvas.winfo_width(),inside.winfo_reqwidth()))
    inside.bind('<Configure>',resize);canvas.bind('<Configure>',resize)
    return inside


def select_page(book,child):
    node=child
    while str(node) not in book.tabs():
        parent=node.winfo_parent()
        if not parent:raise ValueError(tr('找不到页面所属标签'))
        node=node.nametowidget(parent)
    book.select(node)


def doc_link(name,section=None):
    """Browser link to a bundled document in the interface language; section is an anchor such as 'lgcm'."""
    return (RESOURCE_ROOT/'docs'/tr(name)).as_uri()+('#'+section if section else '')

def open_doc(name,section=None):
    import json,tempfile,webbrowser
    from pathlib import Path
    target=doc_link(name,section)
    if section:
        # Windows and macOS drop the #anchor of file links, so open a small page that redirects to it.
        page=Path(tempfile.gettempdir())/'longpsych_open_doc.html'
        page.write_text(f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={target}"><script>location.replace({json.dumps(target)})</script>',encoding='utf-8')
        target=page.as_uri()
    webbrowser.open(target)

def open_manual(root,section=None):
    """Open the user guide, at the chapter of a module when section is given (clpm, ri-clpm, lgcm, dsem, mlm, troubleshooting)."""
    open_doc('LongPsych_用户指南.html',section)
