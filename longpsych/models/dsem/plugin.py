from ...i18n import tr,trf
from pathlib import Path
from dataclasses import asdict
from .legacy import pipeline as legacy
from ...core.contracts import ModelInfo,EligibilityResult,Bundle,AnalysisResult
from ...core.io import sha256,read_json

class DSEMPlugin:
    """Compatibility adapter. prepare/report remain bundled in this release."""
    def get_model_info(self):
        return ModelInfo('dsem.bivariate.var1','0.3.0',name=tr('双变量连续型 DSEM · VAR(1)'))
    def get_required_inputs(self):
        return {'layout':'long','roles':['id','time','x','y'],'outcome_types':['continuous'],
                'time':'integer scheduled slots starting at 1','demographics':'optional, invariant within participant'}
    def get_default_settings(self):
        return {'chains':4,'min_iterations':10000,'seed':20260928,'lag':1}
    def check_eligibility(self,c):
        issues=[]
        if c.get('planned_slots',0)<2:return EligibilityResult('unsupported',[{'rule':'implementation.time_slots','message':tr('计划时点至少2个；这不是统计充分性门槛。')}])
        if len({c.get('id'),c.get('time'),c.get('x',{}).get('column'),c.get('y',{}).get('column')})!=4:
            return EligibilityResult('unsupported',[{'rule':'implementation.roles','message':tr('四个映射角色必须来自不同列。')}])
        issues.append({'rule':'manual.statistical_suitability','message':tr('软件支持不等于统计适用性已确认。仍需核查连续型测量、间隔、个体内变异、平稳性与样本信息量。')})
        return EligibilityResult('needs_review',issues)
    def check_data(self,c,base):
        d=legacy.load_data(c,base)
        if d.empty:raise ValueError(tr('数据没有观测行'))
        return {'rows':len(d),'participants':int(d[c['id']].nunique()),'status':'structural_checks_passed'}
    def prepare_data(self,c,base,out):
        out=Path(out);out.mkdir(parents=True,exist_ok=True)
        return Bundle(out,legacy.prepare(c,base,out))
    def generate_syntax(self,bundle):return bundle.directory/'model.inp'
    def parse_output(self,path):
        frame,text=legacy.parse_mplus(Path(path));parameters=[]
        mapping={'AX':('x','x'),'AY':('y','y'),'XY':('x','y'),'YX':('y','x')}
        for row in frame.to_dict(orient='records'):
            source,target=mapping[row['parameter']]
            parameters.append({**row,'source':source,'target':target,'lag':1,'substantive_level':'within_person',
              'mplus_section':'Between Level / Means or Intercepts','parameter_type':'population_mean_random_slope',
              'estimate_kind':'software_reported','interval_type':'equal_tail_credible','interval_level':.95,'standardization':'unstandardized'})
        return AnalysisResult(parameters,{'normal_termination':True,'automatic_convergence_verified':False,
            'warning_lines':[s.strip() for s in text.splitlines() if 'WARNING' in s or 'ERROR' in s]},sha256(path))
    def generate_tables(self,bundle):return sorted(bundle.directory.glob('table*.csv'))
    def generate_figures(self,bundle):return sorted(bundle.directory.glob('figure*.png'))
    def generate_methods(self,bundle):return bundle.directory/'methods_zh.md'
    def generate_results(self,c,bundle):
        legacy.report(c,bundle.directory)
        return bundle.directory/'report_zh.md'
    def run_reporting_check(self,bundle):
        keys=['trace_plots','psr','longer_run','priors','time_structure','stationarity','missingness','model_fit']
        path=bundle.directory/'review.json';review=read_json(path) if path.exists() else {}
        return {'automatic_convergence_verified':False,'items':[{'id':key,'status':'manual_pass' if review.get(key) is True else 'unknown',
            'evidence':'legacy_manual_checkbox','evidence_attachment':None} for key in keys]}
