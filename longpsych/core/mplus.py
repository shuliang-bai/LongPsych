from ..i18n import tr,trf
from pathlib import Path
import re,shutil,subprocess
from .io import sha256
from ..runtime import popen_options

def run_mplus(executable,syntax,workdir):
    if not executable:raise ValueError(tr('准备已完成。请配置Mplus程序，或在Mplus中手动运行生成的语法。'))
    located=shutil.which(executable)
    if not located:raise ValueError(tr('找不到Mplus可执行程序：')+executable)
    out=Path(workdir)/'model.out'
    if out.exists():raise ValueError(tr('本次运行已有model.out，不覆盖；重新估计请新建运行。'))
    with (Path(workdir)/'mplus_process.log').open('w',encoding='utf-8') as f:
        proc=subprocess.Popen([located,Path(syntax).name],cwd=workdir,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',**popen_options())
        try:
            for line in proc.stdout:print(line,end='',flush=True);f.write(line);f.flush()
            code=proc.wait()
        except BaseException:
            proc.terminate();proc.wait();raise
        finally:
            proc.stdout.close()
    if code:raise RuntimeError(trf('Mplus进程退出码为{0}；查看mplus_process.log。', code))
    if not out.exists():raise RuntimeError(tr('Mplus未生成model.out；退出码0不等于估计成功。'))
    return {'source':'internal_bound','executable':str(Path(located).resolve()),'output_sha256':sha256(out),
        'syntax_sha256':sha256(syntax),'data_sha256':sha256(Path(workdir)/'model.dat'),
        'note':tr('由本次进程生成并绑定；不代表诊断已通过或软件身份已独立认证。')}

# Phrases that mark an improper or untrustworthy solution; Mplus wraps them across lines, so match whole messages.
SERIOUS=('NOT POSITIVE DEFINITE','NON-POSITIVE','COULD NOT','NOT CONVERGE','NO CONVERGENCE','DID NOT TERMINATE','SADDLE POINT','NOT TRUSTWORTHY','*** ERROR')

def output_warnings(text,limit=600):
    """Complete Mplus warning and error messages, one string each (a '*** WARNING' block or an indented WARNING paragraph)."""
    paragraphs=[[]]
    for line in text.splitlines():
        if line.strip():paragraphs[-1].append(line)
        elif paragraphs[-1]:paragraphs.append([])
    found=[];block=None
    def add(parts):
        msg=re.sub(r'\s+',' ',' '.join(parts)).strip();found.append(msg if len(msg)<=limit else msg[:limit].rstrip()+' …')
    def close():
        if block:add(block)
    for lines in paragraphs:
        if not lines:continue
        if block is not None and (not lines[0][:1].isspace() or lines[0].lstrip().startswith('***') or re.match(r'\s*\d+ (WARNING|ERROR)\(S\) FOUND',lines[0])):close();block=None
        starred=block is not None
        for line in lines:
            s=line.strip()
            if re.match(r'\d+ (WARNING|ERROR)\(S\) FOUND',s):close();block=None;continue
            if s.startswith(('*** WARNING','*** ERROR')):close();block=[s];starred=True;continue
            if block is not None:block.append(s)
        if not starred:
            msg=' '.join(l.strip() for l in lines)
            if re.match(r'(WARNING|ERROR)\b',msg) or is_serious(msg):add(lines)
    close()
    return found

def is_serious(message):return any(k in message.upper() for k in SERIOUS)
