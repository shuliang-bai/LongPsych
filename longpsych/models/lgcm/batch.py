"""Independent immutable candidate projects, using the existing Core workflow."""
from ...i18n import tr,trf,using,run_language
from pathlib import Path
import copy,shutil
import pandas as pd
from ...core.io import read_json,write_json,digest,semantic_config,sha256
from ...core.project import Project,now
from ...core.workflow import Workflow
from .config import MODEL,validate

def summarize(root):
    root=Path(root);manifest=read_json(root/'batch_manifest.json');rows=[]
    for name,status in manifest['candidates'].items():
        path=root/'candidates'/name;r={'candidate':name,**status,'regular_LRT':tr('未执行：被检验的随机增长方差不能小于0，普通卡方差异检验的p值不准确')}
        if (path/'analysis_result.json').exists() and status['state']=='rendered':
            result=read_json(path/'analysis_result.json');meta=read_json(path/'lgcm_metadata.json')
            r.update(result['diagnostics']['fit'],N=meta['analysis_n'],sample_hash=meta['sample_hash'],publishable=result['diagnostics']['publishable'],source=result['source'],output_hash=result['raw_output_hash'])
        rows.append(r)
    frame=pd.DataFrame(rows)
    good=[r for r in rows if r.get('publishable')]
    same=len({r['sample_hash'] for r in good})<=1
    for r in rows:r['comparable']=bool(r.get('publishable') and same)
    pd.DataFrame(rows).to_csv(root/'table3_model_comparison.csv',index=False,encoding='utf-8-sig')
    return rows

def execute(stage,c,base):
    config_path=Path(base).resolve()/c['output_dir']/'batch_config.json'
    try:lang=run_language(read_json(config_path)) if stage not in ('prepare','fit','all') else run_language(c)
    except (OSError,ValueError):lang=run_language(c)
    with using(lang):return _execute(stage,c,base)
def _execute(stage,c,base):
    validate(c);base=Path(base).resolve();root=(base/c['output_dir']).resolve();project=Project(root)
    with project.lock():
        mf=root/'batch_manifest.json';config_path=root/'batch_config.json'
        if stage in ('prepare','fit','all'):
            if mf.exists():raise ValueError(tr('批次已存在；请用estimate/report继续，或新建运行'))
            frozen=copy.deepcopy(c);frozen['data_file']=str((base/c['data_file']).resolve());frozen['output_dir']=str(root)
            write_json(config_path,frozen);m={'state':'preparing','created_at':now(),'config_hash':digest(semantic_config(c)),'batch_config_hash':sha256(config_path),'candidates':{v['id']:{'state':'pending'} for v in c['lgcm']['candidates']}}
            write_json(mf,m)
        else:
            m=read_json(mf)
            if digest(semantic_config(c))!=m['config_hash'] or sha256(config_path)!=m['batch_config_hash']:raise ValueError(tr('批次配置已变化，请新建分析'))
            frozen=read_json(config_path)
            frozen['mplus_executable']=c.get('mplus_executable',frozen.get('mplus_executable'))
        from ...bootstrap import registry
        for v in frozen['lgcm']['candidates']:
            name=v['id'];dest=root/'candidates'/name;child=copy.deepcopy(frozen);child['output_dir']=str(dest);child['lgcm']['candidates']=[v]
            # A rendered candidate is verified again on report, never overwritten by estimation.
            if stage=='estimate' and m['candidates'][name]['state']=='rendered':continue
            child_stage=stage
            try:
                if stage=='estimate' and (dest/'model.out').exists():child_stage='report'
                Workflow(registry()).execute(child_stage,MODEL,child,base)
                if child_stage=='estimate':Workflow(registry()).execute('report',MODEL,child,base)
                m['candidates'][name]={'state':Project(dest).load()['state']}
            except KeyboardInterrupt:
                if (dest/'project_manifest.json').exists():Project(dest).state('interrupted')
                m['candidates'][name]={'state':'interrupted','error':tr('用户取消；保留已完成候选')};m['state']='interrupted';write_json(mf,m);summarize(root);raise
            except Exception as e:
                m['candidates'][name]={'state':'failed','error':str(e)};print(name+tr('失败：')+str(e),flush=True)
            write_json(mf,m)
        states=[s['state'] for s in m['candidates'].values()];m['state']='completed' if all(s=='rendered' for s in states) else ('prepared' if all(s=='prepared' for s in states) else 'needs_attention')
        write_json(mf,m);summarize(root);return m

def import_output(root,candidate_id,source):
    root=Path(root).resolve();source=Path(source).resolve()
    with Project(root).lock():
        m=read_json(root/'batch_manifest.json')
        if candidate_id not in m['candidates']:raise ValueError(tr('候选不属于本批次'))
        frozen=read_json(root/'batch_config.json')
        if sha256(root/'batch_config.json')!=m['batch_config_hash']:raise ValueError(tr('批次配置已改变'))
        dest=root/'candidates'/candidate_id
        if (dest/'model.out').exists():raise ValueError(tr('已有输出，不能覆盖；请新建导入批次'))
        from .plugin import LGCMPlugin
        from .syntax import generate
        from .parser import check_spec
        from ...core.workflow import code_hash
        c=Project(dest).frozen_config();Project(dest).verify(c,dest,code_hash());check_spec(source,generate(c)[0])
        shutil.copyfile(source,dest/'model.out')
        write_json(dest/'external_import.json',{'source':'external_unverified','sha256':sha256(source),'at':now()})
        from ...bootstrap import registry
        try:
            Workflow(registry()).execute('report',MODEL,c,dest);m['candidates'][candidate_id]={'state':'rendered'}
        except Exception as e:m['candidates'][candidate_id]={'state':'failed','error':str(e)};raise
        finally:
            m['state']='completed' if all(s['state']=='rendered' for s in m['candidates'].values()) else 'needs_attention';write_json(root/'batch_manifest.json',m);summarize(root)
