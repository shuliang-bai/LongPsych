from ...i18n import tr,trf
from pathlib import Path
from ...core.contracts import ModelInfo,EligibilityResult,Bundle,AnalysisResult
from ...core.io import read_json,write_json,sha256
from .config import MODEL,FACTORS,validate
from .data import load
from .syntax import generate
from .identification import assess
from .parser import parse,check_spec,diagnose
from .reporting import preliminary,results
from .quality import assess as assess_quality

class LGCMPlugin:
    def get_model_info(self):return ModelInfo(MODEL,'0.1.0',name=tr('LGCM · 单构念、3–8波连续总分'))
    def get_required_inputs(self):return {'layout':['wide','long'],'constructs':[1,1],'waves':[3,8]}
    def get_default_settings(self):return {'estimator':'MLR','time_origin':0}
    def check_eligibility(self,c):
        try:validate(c,resolved=True)
        except (ValueError,TypeError,KeyError) as e:return EligibilityResult('unsupported',[{'message':str(e)}])
        return EligibilityResult('needs_review',[{'message':tr('需要核查测量可比性、缺失机制、识别、样本信息量及估计诊断')}])
    def check_data(self,c,base):return load(c,base)[1]
    def prepare_data(self,c,base,out):
        out=Path(out);d,meta=load(c,base);syntax,index=generate(c)
        meta['identification']=assess(c,c['lgcm']['candidates'][0]);meta['candidate']=c['lgcm']['candidates'][0]
        write_json(out/'lgcm_metadata.json',meta);write_json(out/'parameter_index.json',index)
        d.fillna(-999999).to_csv(out/'model.dat',index=False,header=False,sep=' ',float_format='%.12g')
        (out/'model.inp').write_text(syntax,encoding='ascii');preliminary(c,d,meta,out)
        quality=assess_quality(c,d,meta,base)
        for key,name in [('wave','table2_quality.csv'),('patterns','table2_effective_waves.csv'),('reliability','table5_reliability.csv'),('stability','table5_stability.csv')]:quality[key].to_csv(out/name,index=False,encoding='utf-8-sig')
        return Bundle(out,meta)
    def get_prepared_files(self,b):return [b.directory/v for v in ('model.inp','model.dat','lgcm_metadata.json','parameter_index.json','table1_sample.csv','table2_descriptives.csv','table2_quality.csv','table2_effective_waves.csv','table5_reliability.csv','table5_stability.csv')]
    def generate_syntax(self,b):return b.directory/'model.inp'
    def parse_output(self,path):
        path=Path(path);c=read_json(path.parent/'analysis_spec.json');validate(c,resolved=True)
        expected,index=generate(c);check_spec(path,expected);raw=parse(path);meta=read_json(path.parent/'lgcm_metadata.json')
        if raw['estimator']!=c['estimator']:raise ValueError(tr('输出估计量与冻结配置不一致'))
        if raw['N']!=meta['analysis_n']:raise ValueError(tr('输出样本数与准备数据不一致'))
        raw.update(diagnose(raw,index,FACTORS[c['lgcm']['candidates'][0]['processes'][0]['form']]))
        rows=raw.pop('parameters');return AnalysisResult(rows,raw,sha256(path))
    def generate_results(self,c,b):return results(c,b.directory)
    def generate_tables(self,b):return sorted(b.directory.glob('table*.csv'))
    def generate_figures(self,b):return sorted(b.directory.glob('figure*.png'))+sorted(b.directory.glob('figure*.svg'))
    def generate_methods(self,b):return b.directory/'methods_zh.md'
    def run_reporting_check(self,b):
        d=read_json(b.directory/'analysis_result.json')['diagnostics']
        return {'automatic_convergence_verified':False,'publishable':d['publishable'],'required_failures':d['required_failures'],
                'items':[{'id':k,'status':'manual_review_required'} for k in ('measurement_comparability','missingness_MAR','sample_information','fit_and_residuals','time_units','noncausal_interpretation')]}
