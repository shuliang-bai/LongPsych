from ..i18n import tr,trf,using,run_language
from pathlib import Path
from dataclasses import asdict
import hashlib,importlib.metadata,json
from .project import Project,now
from .io import write_json,sha256
from .contracts import Bundle
from .mplus import run_mplus

def code_hash():
    root=Path(__file__).resolve().parents[1];h=hashlib.sha256()
    for p in sorted(root.rglob('*.py')):h.update(str(p.relative_to(root)).encode());h.update(p.read_bytes())
    return h.hexdigest()

class Workflow:
    def __init__(self,registry):self.registry=registry
    def execute(self,stage,model_id,config,base):
        # A run keeps the language it was created in, whatever the interface language is later.
        spec=Path(base)/config['output_dir']/'analysis_spec.json'
        try:lang=run_language(json.loads(spec.read_text(encoding='utf-8'))) if stage not in ('prepare','fit','all') else run_language(config)
        except (OSError,ValueError):lang=run_language(config)
        with using(lang):return self._execute(stage,model_id,config,base)
    def _execute(self,stage,model_id,config,base):
        if stage not in ('prepare','fit','estimate','report','all'):raise ValueError(tr('不支持的运行阶段'))
        plugin=self.registry.get(model_id);project=Project(Path(base)/config['output_dir']);bundle=Bundle(project.path,{})
        with project.lock():
            if stage in ('prepare','fit','all') and project.manifest_path.exists():
                raise ValueError(tr('已有冻结运行。继续估计用estimate，读取用report；重跑请新建目录。'))
            try:
                if stage in ('prepare','fit','all'):
                    project.create(config,base,plugin.get_model_info(),code_hash());frozen=project.frozen_config()
                    eligibility=plugin.check_eligibility(frozen);write_json(project.path/'eligibility.json',asdict(eligibility))
                    if eligibility.status=='unsupported':raise ValueError(tr('当前插件不支持此配置：')+str(eligibility.issues))
                    checked=plugin.check_data(frozen,project.path);project.state('validated',data_checks=checked)
                    print(tr('数据结构检查通过；统计适用性仍需人工评估。'),flush=True)
                    bundle=plugin.prepare_data(frozen,project.path,project.path)
                    syntax=plugin.generate_syntax(bundle)
                    prepared_files=plugin.get_prepared_files(bundle) if hasattr(plugin,'get_prepared_files') else [p for p in project.path.rglob('*') if p.is_file() and p.name in ('model.inp','model.dat','prepared.json','clpm_metadata.json')]
                    if any(project.path not in p.resolve().parents or p.is_symlink() or not p.is_file() for p in prepared_files):raise ValueError(tr('准备文件必须属于当前项目且为普通文件'))
                    dependencies={name:importlib.metadata.version(name) for name in ('numpy','pandas','matplotlib')}
                    project.state('prepared',prepared_hashes={str(p.relative_to(project.path)):sha256(p) for p in prepared_files},dependencies=dependencies,
                        artifacts=project.collect())
                    print(tr('准备完成：数据快照、表图与模型语法已保存。'),flush=True)
                else:
                    existing=project.verify(config,base,code_hash())
                    if existing['model']['id']!=plugin.get_model_info().id or existing['model']['version']!=plugin.get_model_info().version:
                        raise ValueError(tr('插件与冻结运行不一致'))
                    if not existing.get('prepared_hashes'):
                        raise ValueError(tr('本项目尚未成功完成准备，请新建运行并修正数据或配置。'))
                    frozen=project.frozen_config()
                if stage in ('fit','estimate','all'):
                    project.state('running')
                    if hasattr(plugin,'run_auxiliary'):plugin.run_auxiliary(config,project.path)
                    provenance=run_mplus(config.get('mplus_executable'),plugin.generate_syntax(bundle),project.path)
                    project.state('estimated',output_provenance=provenance)
                if stage in ('report','all'):
                    output=project.path/'model.out'
                    if not output.exists():raise ValueError(tr('未找到model.out，请先运行Mplus。'))
                    m=project.load();provenance=m.get('output_provenance')
                    if provenance and provenance.get('source')=='internal_bound':
                        if provenance['output_sha256']!=sha256(output):raise ValueError(tr('本次绑定的输出已被替换；不能沿用其来源记录。'))
                    else:provenance={'source':'external_unverified','output_sha256':sha256(output),'note':tr('外部输出；尚未证明与本次语法和数据一致。')}
                    parsed=plugin.parse_output(output);parsed.source=provenance['source']
                    write_json(project.path/'analysis_result.json',asdict(parsed))
                    project.state('parsed',output_provenance=provenance)
                    plugin.generate_results(frozen,bundle)
                    review=plugin.run_reporting_check(bundle);write_json(project.path/'review_status.json',review)
                    files=plugin.generate_tables(bundle)+plugin.generate_figures(bundle)+[plugin.generate_methods(bundle)]
                    write_json(project.path/'artifact_index.json',{'files':[str(p.relative_to(project.path)) for p in files]})
                    # Metadata notice is a deliberate addition; numerical/statistical text stays in the legacy renderer.
                    notice=tr('外部导入的Mplus输出尚未验证与本项目匹配。以下为待核查结果草稿。') if provenance['source']=='external_unverified' else tr('输出已绑定本次Mplus调用；估计诊断仍需人工核查。')
                    for name in ('results_zh.md','report_zh.md'):
                        path=project.path/name
                        if path.exists():path.write_text('> '+notice+'\n\n'+path.read_text(encoding='utf-8'),encoding='utf-8')
                    html=project.path/'report_zh.html'
                    if html.exists():html.write_text(html.read_text(encoding='utf-8').replace('<h1>', '<p>'+notice+'</p><h1>',1),encoding='utf-8')
                    project.state('rendered',review_status=review,artifacts=project.collect())
                    print(tr('结果已生成。')+notice,flush=True)
                return project.load()
            except Exception as e:
                if project.manifest_path.exists():
                    m=project.load();errors=m.get('errors',[])+[{'at':now(),'stage':stage,'type':type(e).__name__,'message':str(e)}]
                    project.state('failed',errors=errors,artifacts=project.collect())
                raise
