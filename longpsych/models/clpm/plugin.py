from ...i18n import tr,trf
from pathlib import Path
import shutil
import pandas as pd
from ...core.contracts import ModelInfo,EligibilityResult,Bundle,AnalysisResult
from ...core.io import read_json,write_json,sha256
from ...core.mplus import run_mplus,is_serious
from .data import MODEL,load,validate,alias
from .syntax import panel,measurement
from .parser import parse
from .reporting import preliminary,diagram,results

class CLPMPlugin:
    def get_model_info(self):return ModelInfo(MODEL,'0.4.0',name=tr('CLPM · 2–4构念、2–6波连续总分'))
    def get_required_inputs(self):return {'layout':['wide','long'],'constructs':[2,4],'waves':[2,6],'outcome_types':['continuous']}
    def get_default_settings(self):return {'estimator':'MLR','bootstrap':2000,'covariate_scope':'all'}
    def check_eligibility(self,c):
        try:validate(c)
        except (KeyError,ValueError,TypeError) as e:return EligibilityResult('unsupported',[{'message':str(e)}])
        return EligibilityResult('needs_review',[{'message':tr('连续性、可比性、时间间隔、缺失机制、识别与统计功效需研究者确认。')}])
    def check_data(self,c,base):return load(c,base)[2]
    def prepare_data(self,c,base,out):
        out=Path(out);out.mkdir(parents=True,exist_ok=True);d,people,meta=load(c,base)
        write_json(out/'clpm_metadata.json',meta)
        d[meta['score_aliases']+meta['covariate_aliases']].fillna(-999999).to_csv(out/'model.dat',header=False,index=False,sep=' ',float_format='%.12g')
        (out/'model.inp').write_text(panel(c,meta),encoding='ascii')
        preliminary(c,d,people,meta,out)
        fig=diagram(c,meta);fig.savefig(out/'figure0_specification.png',dpi=160)
        measurement_enabled=c.get('measurement',{}).get('enabled')
        if measurement_enabled:
            names=[v for values in meta['items'].values() for v in values]
            keep=d[names].notna().any(axis=1)
            meta['measurement_n']=int(keep.sum());write_json(out/'clpm_metadata.json',meta)
            for level in ('configural','metric','scalar'):
                dest=out/'measurement'/level;dest.mkdir(parents=True)
                d.loc[keep,names].fillna(-999999).to_csv(dest/'model.dat',header=False,index=False,sep=' ',float_format='%.12g')
                (dest/'model.inp').write_text(measurement(c,meta,level),encoding='ascii')
                write_json(dest/'prepared.json',{p:sha256(dest/p) for p in ('model.inp','model.dat')})
        boot=bool(c.get('indirect'))
        method=trf('# 方法草稿\n\n数据性质：{0}。采用{1}波、{2}构念的观测总分CLPM。每个后续波次回归于前一波全部构念；基线协方差及各后续波的残差协方差自由估计。总分均值/截距与方差/残差方差自由估计。\n\n估计量为{3}。总分缺失在MAR及模型正确等假设下由似然处理，未进行均值填补。基线总分作为随机变量建模。协变量作为固定预测变量，缺失者明确排除；分类协变量需由研究者事先数值/虚拟编码。\n\n协变量：{4}；作用范围：{5}。自回归跨间隔等值：{6}；交叉滞后跨间隔等值：{7}；约束针对非标准化系数，两个方向不相互约束。\n\n', c.get('sample_type',tr('未声明')), len(c['waves']), len(c['constructs']), c.get('estimator','MLR'), ', '.join(c.get('covariates',[])) or tr('无'), c.get('covariate_scope','all'), c.get('equal_ar',False), c.get('equal_cross',False))
        method+=trf('间接效应使用预先选定的连续三波路径，请求{0}次百分位bootstrap，区间由Mplus直接报告；不以路径乘积的普通Wald区间冒充bootstrap。\n\n', c.get('bootstrap',2000)) if boot else tr('未请求纵向间接效应。\n\n')
        method+=(tr('测量质量：针对连续题项的联合纵向CFA依次估计configural、metric和scalar模型；首题载荷固定为1，scalar模型仅基线因子均值固定为0，后续均值自由估计。相同题项跨波残差相关：')+str(c.get('measurement',{}).get('correlated_uniqueness',True))+tr('。这不自动证明总分CLPM已满足所有测量假设。\n') if measurement_enabled else tr('仅使用总分，不能直接检验纵向测量等值性；本次未执行等值性检验。\n'))
        (out/'methods_zh.md').write_text(method,encoding='utf-8')
        (out/'captions_zh.md').write_text(tr('表1：描述统计与Pearson相关；使用逐对有效样本，附有效N及未校正p值。分类协变量的M/SD和相关依赖研究者提供的数值编码。* p<.05，** p<.01，*** p<.001；输出的p=.000表示p<.001。\n\n表2：纵向测量等值性，Δ为当前更受限模型减前一模型；阈值只是提示。MLR卡方不能直接相减作常规差异检验。\n\n表3：模型拟合；df=0时不能据此评判拟合。\n\n表4：模型中全部ON路径和同期WITH参数，标准化(STDYX)与非标准化分别记录；后续WITH为残差协方差。\n\n表5（如有）：指定三波间接效应和Mplus报告的百分位bootstrap 95% CI；HTML加粗CI不含0的行。\n\n图2：路径图，C编号对应构念；T编号对应映射波次。显示设置见图注和diagram_display.json；省略路径不代表从模型删除。\n'),encoding='utf-8')
        return Bundle(out,meta)
    def generate_syntax(self,bundle):return bundle.directory/'model.inp'
    def run_auxiliary(self,c,out):
        if not c.get('measurement',{}).get('enabled'):return
        for level in ('configural','metric','scalar'):
            d=Path(out)/'measurement'/level;prepared=read_json(d/'prepared.json')
            manifest=read_json(Path(out)/'project_manifest.json')
            for name in ('model.inp','model.dat','prepared.json'):
                key=str((d/name).relative_to(Path(out)))
                if sha256(d/name)!=manifest['prepared_hashes'][key]:raise ValueError(tr('测量模型输入与项目快照不一致'))
            for p,h in prepared.items():
                if sha256(d/p)!=h:raise ValueError(tr('测量模型文件已变化，不能继续'))
            if (d/'provenance.json').exists() and (d/'model.out').exists():
                previous=read_json(d/'provenance.json')
                if previous['output_sha256']!=sha256(d/'model.out'):raise ValueError(tr('测量输出已变化'))
                parse(d/'model.out')
                continue
            provenance=run_mplus(c.get('mplus_executable'),d/'model.inp',d)
            write_json(d/'provenance.json',provenance)
    def parse_output(self,path):
        p=Path(path);c=read_json(p.parent/'analysis_spec.json');raw=parse(p)
        if raw['estimator']!=c.get('estimator','MLR'):raise ValueError(tr('输出估计量与冻结设置不一致或无法识别'))
        if c.get('indirect') and (raw['bootstrap_requested']!=int(c['bootstrap']) or not raw['percentile_bootstrap_requested'] or not raw['bootstrap_completed']):raise ValueError(tr('缺少匹配的bootstrap执行记录或百分位CI请求，不能标记为bootstrap结果'))
        expected={(alias(a,t-1).upper(),alias(b,t).upper(),std) for t in range(1,len(c['waves'])) for a in range(len(c['constructs'])) for b in range(len(c['constructs'])) for std in ('STDYX','unstandardized')}
        found={(r['source'],r['target'],r['standardization']) for r in raw['direct'] if r['operator']=='ON' and all(k in r for k in ('estimate','se','p','ci_lower','ci_upper'))}
        if not expected.issubset(found):raise ValueError(tr('未完整提取全部滞后路径和95% CI；请检查输出版本、估计设置及原始结果'))
        for t,a,m,b in c.get('indirect',[]):
            for std in ('STDYX','unstandardized'):
                matches=[r for r in raw['indirect'] if (r['source'],r['mediator'],r['target'],r['standardization'])==(alias(a,t).upper(),alias(m,t+1).upper(),alias(b,t+2).upper(),std) and all(k in r for k in ('estimate','ci_lower','ci_upper'))]
                if len(matches)!=1:raise ValueError(tr('未提取指定中介的标准化/非标准化bootstrap区间；停止生成中介结论'))
        meta=read_json(p.parent/'clpm_metadata.json')
        for t in range(len(c['waves'])):
            for k in range(len(c['constructs'])):
                for cov in meta['covariate_aliases'] if (not t or c.get('covariate_scope','all')=='all') else []:
                    if any((cov.upper(),alias(k,t).upper(),std) not in found for std in ('STDYX','unstandardized')):raise ValueError(tr('协变量路径未完整提取'))
        from itertools import combinations
        for t in range(len(c['waves'])):
            for a,b in combinations(range(len(c['constructs'])),2):
                for std in ('STDYX','unstandardized'):
                    matches=[r for r in raw['direct'] if r['operator']=='WITH' and r['standardization']==std and {r['source'],r['target']}=={alias(a,t).upper(),alias(b,t).upper()} and all(k in r for k in ('estimate','se','p','ci_lower','ci_upper'))]
                    if len(matches)!=1:raise ValueError(tr('同期协方差未完整提取'))
        if any(r.get('estimate',0)<0 for r in raw['variances'] if r['standardization']=='unstandardized'):
            raise ValueError(tr('CLPM出现负方差（不适当解）；停止生成路径与中介结论，请检查原始输出'))
        if any(is_serious(w) for w in raw['warnings']):
            raise ValueError(tr('CLPM存在非正定矩阵、标准误不可计算或未收敛等问题；停止生成结论，请检查原始输出'))
        raw['automatic_convergence_verified']=False
        return AnalysisResult(raw['direct'],{k:v for k,v in raw.items() if k!='direct'},sha256(p))
    def generate_tables(self,b):return sorted(b.directory.glob('table*.csv'))
    def generate_figures(self,b):return sorted(b.directory.glob('figure*.png'))
    def generate_methods(self,b):return b.directory/'methods_zh.md'
    def generate_results(self,c,b):
        out=b.directory;meta=read_json(out/'clpm_metadata.json');res=read_json(out/'analysis_result.json');raw=dict(res['diagnostics'],direct=res['parameters'])
        if c.get('measurement',{}).get('enabled'):
            rows=[];prev=None
            for level in ('configural','metric','scalar'):
                d=out/'measurement'/level
                if not (d/'model.out').exists():rows.append({'Model':level,'status':'not estimated'});prev=None;continue
                provenance=read_json(d/'provenance.json') if (d/'provenance.json').exists() else None
                if provenance and provenance['output_sha256']!=sha256(d/'model.out'):raise ValueError(tr('测量模型输出已被替换'))
                r=parse(d/'model.out')
                if r['estimator']!=c.get('measurement',{}).get('estimator','MLR'):raise ValueError(tr('测量模型输出估计量不匹配'))
                f=r['fit'];row={'Model':level,'N':meta.get('measurement_n'),**f,'status':'requires review' if r['warnings'] else 'normal termination; review needed','source':'internal_bound' if provenance else 'external_unverified'}
                if prev and all(f[k] is not None and prev[k] is not None for k in ('CFI','RMSEA')):
                    row.update(delta_CFI=f['CFI']-prev['CFI'],delta_RMSEA=f['RMSEA']-prev['RMSEA'])
                    row['threshold_hint']=(-row['delta_CFI']<=float(c.get('measurement',{}).get('cfi_tolerance',.01)) and row['delta_RMSEA']<=float(c.get('measurement',{}).get('rmsea_tolerance',.015)))
                rows.append(row);prev=f
            pd.DataFrame(rows).to_csv(out/'table2_measurement.csv',index=False,encoding='utf-8-sig')
        results(c,meta,raw,out)
        return out/'report_zh.md'
    def run_reporting_check(self,b):
        review=read_json(b.directory/'review.json') if (b.directory/'review.json').exists() else {}
        keys=['measurement','missingness','covariate_coding','time_spacing','identification','estimation_warnings','bootstrap_success','multiplicity','fit_residuals','noncausal_interpretation']
        return {'automatic_convergence_verified':False,'items':[{'id':k,'status':'manual_pass' if review.get(k) else 'unknown','evidence':'user checkbox; not independently verified'} for k in keys]}

def duplicate_ri_draft(c,out,base):
    """Copy mappings as a runnable RI configuration; estimation is a separate run."""
    if len(c['waves'])<3:raise ValueError(tr('RI-CLPM交接至少需要3波'))
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    ext=c.get('file_format','csv');shutil.copyfile(Path(base)/c['data_file'],out/('data.'+ext))
    draft=dict(c,model_id='riclpm.panel.continuous',data_file='data.'+ext,output_dir='.',covariate_scope='random_intercepts',status='ready_to_prepare')
    write_json(out/'ri_draft.json',draft)
    write_json(out/'config.json',{k:v for k,v in draft.items() if k!='status'})
    (out/'README.md').write_text(tr('RI-CLPM配置：已保留数据、构念、波次和中介映射；时不变协变量仅预测随机截距。可用pipeline.py all --config config.json运行；须配置Mplus。至少3波。CLPM结果不会当作RI-CLPM结果使用。'),encoding='utf-8')
    return out
