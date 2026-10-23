# PyInstaller spec: builds LongPsych (desktop app) plus longpsych-cli (pipeline helper the app runs analyses with).
# Build from the project root:  pyinstaller --noconfirm packaging/longpsych.spec
import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules,copy_metadata

ROOT=Path(SPECPATH).parent
sys.path.insert(0,str(ROOT))
from longpsych import __version__

# Ship sources too: run manifests hash longpsych/**/*.py, so they must exist on disk inside the app.
datas=[(str(ROOT/name),name) for name in ('docs','examples','knowledge','longpsych')]
datas+=[(str(ROOT/name),'.') for name in ('LICENSE','THIRD_PARTY_NOTICES.md')]
# Run manifests record dependency versions through importlib.metadata.
for package in ('numpy','pandas','matplotlib','scipy','openpyxl'):datas+=copy_metadata(package)
# Figures are saved as PNG and SVG (PDF/EPS from the plot toolbar); backends are imported lazily, so list them.
hidden=collect_submodules('longpsych')+['matplotlib.backends.backend_tkagg','matplotlib.backends.backend_agg','matplotlib.backends.backend_svg','matplotlib.backends.backend_pdf','matplotlib.backends.backend_ps','openpyxl','scipy']
excludes=['PyQt5','PyQt6','PySide2','PySide6','IPython','jupyter','notebook','pytest']
icon=None
for candidate in (ROOT/'packaging'/'icon.icns',ROOT/'packaging'/'icon.ico'):
    if candidate.exists() and candidate.suffix==('.icns' if sys.platform=='darwin' else '.ico'):icon=str(candidate)

def analysis(script):
    return Analysis([str(ROOT/script)],pathex=[str(ROOT)],datas=datas,hiddenimports=hidden,excludes=excludes,noarchive=False)

gui=analysis('launch.py');cli=analysis('pipeline.py')
gui_exe=EXE(PYZ(gui.pure),gui.scripts,[],exclude_binaries=True,name='LongPsych',console=False,icon=icon,
    argv_emulation=False,target_arch=None)
cli_exe=EXE(PYZ(cli.pure),cli.scripts,[],exclude_binaries=True,name='longpsych-cli',console=True,icon=icon)
coll=COLLECT(gui_exe,gui.binaries,gui.datas,cli_exe,cli.binaries,cli.datas,name='LongPsych')
if sys.platform=='darwin':
    app=BUNDLE(coll,name='LongPsych.app',icon=icon,bundle_identifier='org.longpsych.app',
        info_plist={'CFBundleShortVersionString':__version__,'CFBundleVersion':__version__,
                    'CFBundleDisplayName':'LongPsych','NSHighResolutionCapable':True,'LSMinimumSystemVersion':'11.0'})
