from ..i18n import tr,trf
from pathlib import Path
import shutil,subprocess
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
