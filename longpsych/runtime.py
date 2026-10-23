"""Paths and child-process helpers that work both from source and inside a packaged app."""
from pathlib import Path
import os,shutil,subprocess,sys

FROZEN=bool(getattr(sys,'frozen',False))
# Packaged builds ship docs/examples next to the bundled code (PyInstaller _MEIPASS); source runs use the project folder.
RESOURCE_ROOT=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parents[1]))
CLI_NAME='longpsych-cli'+('.exe' if os.name=='nt' else '')

def user_home():
    """Writable folder for analyses. LONGPSYCH_HOME overrides ~/Documents/LongPsych."""
    custom=os.environ.get('LONGPSYCH_HOME')
    if custom:return Path(custom).expanduser()
    docs=Path.home()/'Documents'
    return (docs if docs.is_dir() else Path.home())/'LongPsych'

def runs_dir():
    path=user_home()/'runs'
    try:path.mkdir(parents=True,exist_ok=True)
    except OSError:pass
    return path

def cli_command(*args):
    """Command that runs the pipeline CLI in a child process."""
    if FROZEN:return [str(Path(sys.executable).with_name(CLI_NAME)),*map(str,args)]
    return [sys.executable,'-u',str(RESOURCE_ROOT/'pipeline.py'),*map(str,args)]

def child_env(language=None):
    """Environment for a child run; `language` is the run's frozen language (messages and reports)."""
    env=dict(os.environ);env['PYTHONIOENCODING']='utf-8';env['PYTHONUTF8']='1';env['PYTHONUNBUFFERED']='1'
    if language:env['LONGPSYCH_LANG']=language
    return env

def popen_options():
    """Hide console windows that Windows would otherwise open for child processes."""
    return {'creationflags':subprocess.CREATE_NO_WINDOW} if os.name=='nt' else {}

def default_mplus():
    """Best guess at the Mplus command-line program; empty when none is found."""
    found=shutil.which('mplus') or shutil.which('Mplus')
    if found:return found
    if os.name=='nt':
        candidates=[Path(os.environ.get(k,''))/'Mplus'/'Mplus.exe' for k in ('ProgramFiles','ProgramFiles(x86)') if os.environ.get(k)]
    else:candidates=[Path('/Applications/Mplus/mplus'),Path('/opt/mplus/mplus')]
    return next((str(p) for p in candidates if p.is_file()),'')
