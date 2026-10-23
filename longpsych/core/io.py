from ..i18n import tr,trf
from pathlib import Path
import hashlib,json,os,tempfile

def sha256(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(value): return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def write_json(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix='.'+path.name,dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def read_json(path): return json.loads(Path(path).read_text(encoding='utf-8'))
def semantic_config(c): return {k:v for k,v in c.items() if k not in ('data_file','output_dir','mplus_executable','language')}
def local_path(root,relative):
    root=Path(root).resolve(); p=(root/relative).resolve()
    if p!=root and root not in p.parents:raise ValueError(tr('项目路径超出项目目录'))
    return p
