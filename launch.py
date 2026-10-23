from pathlib import Path
import importlib.util,subprocess,sys
try:
 import tkinter as tk
 from tkinter import messagebox
except ImportError:
 print('Python缺少Tkinter。请安装包含Tcl/Tk的Python 3.10或更高版本。');input('按回车退出');raise SystemExit(1)
if not getattr(sys,'frozen',False):
 # Source runs install missing dependencies on request; packaged apps already contain them.
 root=tk.Tk();root.withdraw()
 missing=[p for p in ('numpy','pandas','matplotlib','scipy','openpyxl') if importlib.util.find_spec(p) is None]
 if missing:
  if not messagebox.askyesno('首次运行','缺少 '+', '.join(missing)+'。是否联网安装分析依赖？'):
   root.destroy();raise SystemExit(0)
  try:subprocess.run([sys.executable,'-m','pip','install','-r',str(Path(__file__).with_name('requirements.txt'))],check=True)
  except Exception as e:messagebox.showerror('安装未完成',str(e));root.destroy();raise SystemExit(1)
 root.destroy()
from longpsych.app.home import main
main()
