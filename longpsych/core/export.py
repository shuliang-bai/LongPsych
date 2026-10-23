from ..i18n import tr,trf
from pathlib import Path
import zipfile
from .project import Project
from .io import sha256
from ..citation import citation_text

def export_report_package(directory,destination):
    """Report-only whitelist. No CSV rows, raw data, model.dat, ID maps or absolute-path manifests."""
    project=Project(directory);m=project.load();dest=Path(destination).resolve()
    if project.path==dest or project.path in dest.parents:raise ValueError(tr('导出文件请放在分析文件夹之外'))
    allowed=[]
    for p in project.path.iterdir():
        if p.is_symlink() or not p.is_file():continue
        if (p.name.startswith('table') and p.suffix=='.csv') or (p.name.startswith('figure') and p.suffix in ('.png','.svg')) or p.name in ('participants_zh.md','methods_zh.md','results_zh.md','report_zh.md','captions_zh.md','report_zh.html','diagram_display.json'):
            record=m.get('artifacts',{}).get(p.name)
            if not record or sha256(p)!=record['sha256']:raise ValueError(tr('产物未登记或已改变：')+p.name)
            allowed.append(p)
    if not allowed:raise ValueError(tr('尚无可导出的报告文件'))
    with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED) as z:
        for p in allowed:z.write(p,p.name)
        z.writestr('HOW_TO_CITE.txt',citation_text())
    return dest
