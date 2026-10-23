from ..i18n import tr,trf
from pathlib import Path
from datetime import datetime,timezone
import uuid,shutil,platform,sys,contextlib,os
from dataclasses import asdict
from .io import read_json,write_json,sha256,digest,semantic_config,local_path
from .. import __version__

def now():return datetime.now(timezone.utc).isoformat()

class Project:
    def __init__(self,directory):self.path=Path(directory).resolve();self.manifest_path=self.path/'project_manifest.json'
    @contextlib.contextmanager
    def lock(self):
        self.path.mkdir(parents=True,exist_ok=True);p=self.path/'.run.lock'
        try:fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
        except FileExistsError:raise RuntimeError(tr('该分析已被占用，或上次异常中断留下锁文件。确认没有进程运行后再移除.run.lock。'))
        try:
            with os.fdopen(fd,'w') as f:f.write(str(os.getpid()))
            yield
        finally:p.unlink(missing_ok=True)
    def create(self,c,base,info,code_hash):
        if self.manifest_path.exists():raise ValueError(tr('此目录已有LongPsych分析，请使用继续估计/报告，或新建目录。'))
        if (self.path/'model.out').exists():raise ValueError(tr('目录已有模型输出；请新建目录，以免错误关联旧结果。'))
        source=(Path(base)/c['data_file']).resolve()
        if not source.is_file():raise ValueError(tr('原始数据不存在'))
        data=self.path/('data/input.xlsx' if c.get('file_format')=='xlsx' else 'data/input.csv');data.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,data)
        snapshot=dict(c,data_file=str(data.relative_to(self.path)),output_dir='.')
        write_json(self.path/'analysis_spec.json',snapshot)
        m={'schema_version':1,'longpsych_version':__version__,'project_id':str(uuid.uuid4()),'analysis_id':str(uuid.uuid4()),'run_id':str(uuid.uuid4()),
         'created_at':now(),'state':'draft','history':[],'model':asdict(info),'code_hash':code_hash,
         'data':{'path':str(data.relative_to(self.path)),'sha256':sha256(data)},'config_hash':digest(semantic_config(c)),
         'spec_hash':sha256(self.path/'analysis_spec.json'),'source_origin':{'path':str(source),'sha256':sha256(source)},
         'environment':{'python':sys.version,'platform':platform.platform()},'artifacts':{},'output_provenance':None,'errors':[]}
        write_json(self.manifest_path,m);return m
    def load(self):return read_json(self.manifest_path)
    def update(self,**fields):
        m=self.load();m.update(fields);write_json(self.manifest_path,m);return m
    def state(self,state,**fields):
        m=self.load();m['state']=state;m['history'].append({'state':state,'at':now()});m.update(fields);write_json(self.manifest_path,m)
    def verify(self,c,base,code_hash):
        m=self.load()
        if m['code_hash']!=code_hash:raise ValueError(tr('程序版本已变化；不能静默重用旧运行。请保留原版本或显式迁移。'))
        if digest(semantic_config(c))!=m['config_hash']:raise ValueError(tr('分析设置与冻结配置不同；请新建分析。'))
        if sha256(self.path/'analysis_spec.json')!=m['spec_hash']:raise ValueError(tr('冻结配置文件已被修改。'))
        data=local_path(self.path,m['data']['path'])
        if sha256(data)!=m['data']['sha256']:raise ValueError(tr('数据快照已被修改；停止读取旧结果。'))
        source=(Path(base)/c['data_file']).resolve()
        if source.exists() and sha256(source)!=m['data']['sha256']:raise ValueError(tr('所选数据与冻结快照不同；请新建分析。'))
        for name,expected in m.get('prepared_hashes',{}).items():
            if expected and sha256(local_path(self.path,name))!=expected:raise ValueError(name+tr('已被修改，不能继续本次运行。'))
        return m
    def frozen_config(self):return read_json(self.path/'analysis_spec.json')
    def collect(self):
        skip={'project_manifest.json','.run.lock','run.log','core_events.log'}
        return {str(p.relative_to(self.path)):{'sha256':sha256(p),'bytes':p.stat().st_size} for p in sorted(self.path.rglob('*')) if p.is_file() and p.name not in skip and not p.is_symlink()}
