from ...i18n import tr,trf
from pathlib import Path
import shutil
from ...core.contracts import ModelInfo,EligibilityResult,Bundle,AnalysisResult
from ...core.io import read_json,write_json,sha256
from ...core.mplus import run_mplus
from .data import MODEL,validate,load
from .syntax import generate
from .parser import parse

class MLMPlugin:
    def get_model_info(self):return ModelInfo(MODEL,'0.1.0',name=tr('MLM 日记多层回归与1-1-1中介'))
    def get_required_inputs(self):return {'layout':'long','outcome':'continuous','cluster':'id'}
    def get_default_settings(self):return {'mode':'regression','estimator':'MLR','time_trend':True,'missing_codes':[-999]}
    def check_eligibility(self,c):
        try:validate(c)
        except (ValueError,KeyError) as e:return EligibilityResult('unsupported',[{'message':str(e)}])
        return EligibilityResult('needs_review',[{'message':tr('须核查连续得分、时间依赖、层级设定及同日中介的解释限制')}])
    def check_data(self,c,base):return load(c,base)[1]
    def prepare_data(self,c,base,out):
        d,meta,q=load(c,base);out=Path(out);write_json(out/'mlm_metadata.json',meta)
        d.to_csv(out/'model.dat',sep=' ',index=False,header=False,float_format='%.12g')
        (out/'model.inp').write_text(generate(c,meta),encoding='ascii')
        for block in ('null','controls'):
            folder=out/'blocks'/block;folder.mkdir(parents=True,exist_ok=True);shutil.copyfile(out/'model.dat',folder/'model.dat');(folder/'model.inp').write_text(generate(c,meta,block),encoding='ascii')
        import pandas as pd
        pd.DataFrame([{tr('指标'):k,tr('值'):v} for k,v in meta.items() if isinstance(v,(int,float))]).to_csv(out/'table1_mlm_sample.csv',index=False,encoding='utf-8-sig');q.to_csv(out/'table1_mlm_missing.csv',index=False,encoding='utf-8-sig')
        d.drop(columns=['sid']).describe().T.rename(index=meta['aliases']).to_csv(out/'table2_mlm_descriptives.csv',encoding='utf-8-sig',index_label=tr('变量'))
        methods=tr('# 多层模型方法\n\n数据性质：')+c['sample_type']+tr('。测量嵌套于被试。连续结局，Mplus ')+c.get('estimator','MLR')+tr(' 估计。\n\n')
        methods+=tr('所有步骤使用完整个案共同样本；对X、Y、时间、选定协变量及中介（如适用）缺失的行作删除；只剩1次有效测量的被试不进入模型。此策略不等同于FIML，缺失非随机可能引入偏差。\n\n')
        methods+=(tr('1-1-1固定斜率多层中介：X、M、Y在模型中进行潜在个体内/个体间分解。两个层面的M与Y条件残差协方差固定为0。间接效应分别为 aw×bw、ab×bb。95%区间为Mplus对MODEL CONSTRAINT的Delta法正态区间，不是bootstrap。\n\n') if c['mode']=='mediation' else tr('X分解为个人均值和相对个人均值的偏离；个人均值按被试等权总体均值中心化。随机截距；随机斜率模式另估计个体内X斜率方差及其与截距的协方差。\n\n'))
        methods+=tr('时间项（如选中）为个人均值中心化的线性时间趋势；被试层面协变量按被试等权均值中心化。该模型不包含自回归或滞后路径，不能据此推断次日效应；仍须检查序列相关。\n\n')
        methods+=tr('来源：[Mplus第9章](https://www.statmodel.com/usersguide/chapter9.shtml)；[Preacher等多层中介框架](https://www.statmodel.com/download/pzz_012610_for_web.pdf)。\n')
        (out/'methods_zh.md').write_text(methods,encoding='utf-8')
        return Bundle(out,meta)
    def get_prepared_files(self,b):return [p for p in b.directory.rglob('*') if p.is_file() and p.name in ('model.inp','model.dat','mlm_metadata.json')]
    def generate_syntax(self,b):return b.directory/'model.inp'
    def run_auxiliary(self,c,out):
        frozen=read_json(out/'analysis_spec.json');meta=read_json(out/'mlm_metadata.json')
        for block in ('null','controls'):
            folder=out/'blocks'/block;record=folder/'provenance.json'
            if (folder/'model.out').exists():
                if not record.exists() or read_json(record)['output_sha256']!=sha256(folder/'model.out'):raise ValueError(tr('辅助模型输出未绑定或已改变，请新建运行'))
            else:write_json(record,run_mplus(c.get('mplus_executable'),folder/'model.inp',folder))
            rows,diag=parse(folder/'model.out',generate(frozen,meta,block),meta['analysis_rows']);write_json(folder/'result.json',{'parameters':rows,'diagnostics':diag,'raw_output_hash':sha256(folder/'model.out')})
    def parse_output(self,path):
        path=Path(path);c=read_json(path.parent/'analysis_spec.json');meta=read_json(path.parent/'mlm_metadata.json');rows,diag=parse(path,generate(c,meta),meta['analysis_rows'])
        required=[('DERIVED','New/Additional Parameters','','IW'),('DERIVED','New/Additional Parameters','','IB')]+[(lev,'ON',target,term) for lev in ('WITHIN','BETWEEN') for target,term in [('MM','XX'),('YY','MM'),('YY','XX')]] if c['mode']=='mediation' else ([('BETWEEN','Means','','SL')] if c['mode']=='random_slope' else [('WITHIN','ON','YY','XW')])
        for key in required:
            if not any(tuple(r[k] for k in ('level','section','target','term'))==key for r in rows):diag['required_failures'].append(tr('缺少核心参数：')+str(key))
        diag['publishable']=not diag['required_failures'];return AnalysisResult(rows,diag,sha256(path))
    def generate_results(self,c,b):
        from .reporting import results
        return results(c,b.directory)
    def generate_tables(self,b):return sorted(b.directory.glob('table*.csv'))
    def generate_figures(self,b):return sorted(b.directory.glob('figure*.png'))
    def generate_methods(self,b):return b.directory/'methods_zh.md'
    def run_reporting_check(self,b):
        d=read_json(b.directory/'analysis_result.json')['diagnostics'];return {'publishable':d['publishable'],'required_failures':d['required_failures'],'automatic_convergence_verified':False,'items':[{'id':k,'status':'manual_review_required'} for k in ('time_structure','missingness','model_fit','noncausal_interpretation')]}
