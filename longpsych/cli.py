from .i18n import tr,trf,using,run_language
from pathlib import Path
import argparse,sys,signal
from .bootstrap import registry,DEFAULT_MODEL
from .core.workflow import Workflow
from .core.io import read_json
from .runtime import RESOURCE_ROOT

def main(argv=None):
    # The GUI reads child output as UTF-8; a pipe on Windows would otherwise use the ANSI code page and fail on Chinese text.
    for stream in (sys.stdout,sys.stderr):
        if stream is not None and hasattr(stream,'reconfigure'):stream.reconfigure(encoding='utf-8',errors='replace')
    ap=argparse.ArgumentParser(description=tr('LongPsych 本地分析流程'))
    ap.add_argument('stage',choices=['prepare','fit','estimate','report','all','models'])
    ap.add_argument('--config',default=str(RESOURCE_ROOT/'examples/dsem/config.json'))
    ap.add_argument('--model',default=None)
    args=ap.parse_args(argv);models=registry()
    if args.stage=='models':
        for info in models.list():print(info.id,info.version,info.name)
        return 0
    try:
        path=Path(args.config).resolve();c=read_json(path)
        if (args.model or c.get('model_id'))=='lgcm.continuous':
            from .models.lgcm.batch import execute
            def interrupted(signum,frame):raise KeyboardInterrupt(tr('用户取消'))
            signal.signal(signal.SIGTERM,interrupted)
            result=execute(args.stage,c,path.parent)
        else:result=Workflow(models).execute(args.stage,args.model or c.get('model_id',DEFAULT_MODEL),c,path.parent)
        with using(run_language(c)):print(tr('完成；当前状态：')+result['state'])
        return 0
    except KeyboardInterrupt:
        print(tr('运行已取消；已完成结果保留。'),file=sys.stderr);return 130
    except Exception as e:
        print(type(e).__name__+': '+str(e),file=sys.stderr);return 1
if __name__=='__main__':raise SystemExit(main())
