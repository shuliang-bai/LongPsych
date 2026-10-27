from ...i18n import tr,trf
from itertools import combinations
from pathlib import Path
import pandas as pd
from ...core.contracts import ModelInfo,AnalysisResult
from ...core.io import read_json,write_json,sha256
from ..clpm.plugin import CLPMPlugin
from ..clpm.data import validate
from ..clpm.parser import parse
from .syntax import MODEL,panel,within,intercept

class RICLPMPlugin(CLPMPlugin):
    def get_model_info(self):
        return ModelInfo(MODEL,'0.1.0',name=tr('RI-CLPM · 2–4构念、3–6波连续总分'))
    def get_required_inputs(self):
        return {'layout':['wide','long'],'constructs':[2,4],'waves':[3,6],'outcome_types':['continuous']}
    def get_default_settings(self):
        return {'estimator':'MLR','bootstrap':2000,'covariate_scope':'random_intercepts'}
    def prepare_data(self,c,base,out):
        validate(c)
        bundle=super().prepare_data(c,base,out);out=Path(out);meta=bundle.summary
        for k,x in enumerate(c['constructs']):
            meta['labels'][intercept(k)]=x['name']+tr(' · 随机截距（个体间）')
            for t,w in enumerate(c['waves']):meta['labels'][within(k,t)]=trf('{0} · {1} · 个体内偏离', x["name"], w)
        write_json(out/'clpm_metadata.json',meta)
        (out/'model.inp').write_text(panel(c,meta),encoding='ascii')
        old=(out/'methods_zh.md').read_text(encoding='utf-8')
        measurement=old[old.index(tr('测量质量：')):] if tr('测量质量：') in old else tr('未运行独立题项CFA；总分模型不能直接检验测量等值性。')
        method=trf('# 方法草稿\n\n数据性质：{0}。采用{1}波、{2}构念的连续总分RI-CLPM。各观测总分分解为波次均值、稳定个体间随机截距及个体内偏离；两类因子载荷固定为1，观测残差方差固定为0，潜变量均值/截距固定为0，波次观测均值自由估计。该总分分解未单独估计测量误差。\n\n随机截距的方差及相互协方差自由估计。随机截距与个体内成分正交。基线个体内方差/协方差、后续创新方差/同期协方差自由估计；各后续个体内成分回归于前一波全部个体内成分。使用MODEL=NOCOV关闭其他默认协方差。\n\n估计量：{3}。总分缺失在MAR和模型正确等假设下由似然处理。时不变协变量：{4}；仅预测随机截距（个体间层面）。协变量缺失者排除，分类协变量须预先数值/虚拟编码。本版不支持时变协变量或协变量预测个体内成分。\n\n非标准化自回归跨间隔相等：{5}；非标准化交叉滞后跨间隔相等：{6}；不据此宣称标准化系数相等。软件要求至少3个波次；只有3波时模型能估计，但信息量有限，结果可能不稳定。\n\n', c.get('sample_type',tr('未声明')), len(c['waves']), len(c['constructs']), c.get('estimator','MLR'), ', '.join(c.get('covariates',[])) or tr('无'), c.get('equal_ar',False), c.get('equal_cross',False))
        method += (trf('预先指定的连续三波间接效应仅沿个体内路径估计。使用ML，请求{0}次百分位bootstrap；标准化与非标准化95%区间均从Mplus原始输出提取。\n\n', c['bootstrap']) if c.get('indirect') else tr('未请求个体内纵向间接效应。\n\n'))
        method += measurement.replace(tr('总分CLPM'),tr('总分RI-CLPM'))+tr('\n独立的题项CFA不等于多指标潜变量RI-CLPM；本模型仍分析连续总分。\n\n语法依据：https://jeroendmulder.github.io/RI-CLPM/mplus.html\n')
        (out/'methods_zh.md').write_text(method,encoding='utf-8')
        p=out/'captions_zh.md';s=p.read_text(encoding='utf-8')
        s=s.replace(tr('模型中全部ON路径和同期WITH参数'),tr('个体内ON路径、同期WITH及个体间随机截距参数'))
        s=s.replace(tr('指定三波间接效应'),tr('指定三波个体内间接效应'))
        s=s.replace(tr('C编号对应构念；T编号对应映射波次'),tr('W编号表示构念的个体内成分；RI表示随机截距；T编号对应映射波次。图中省略观测分解的固定载荷'))
        p.write_text(s+tr('\n表6：非标准化随机截距方差及个体内方差/创新方差；有协变量时随机截距方差为条件残差方差。\n'),encoding='utf-8')
        return bundle
    def parse_output(self,path):
        path=Path(path);c=read_json(path.parent/'analysis_spec.json');validate(c);raw=parse(path)
        if raw['estimator']!=c.get('estimator','MLR'):raise ValueError(tr('输出估计量与冻结设置不一致'))
        n=len(c['constructs']);waves=len(c['waves']);stds=('unstandardized','STDYX')
        complete=('estimate','se','p','ci_lower','ci_upper')
        found={(r['source'],r['target'],r['operator'],r['standardization']) for r in raw['direct'] if all(k in r for k in complete)}
        for std in stds:
            for t in range(1,waves):
                for a in range(n):
                    for b in range(n):
                        if (within(a,t-1).upper(),within(b,t).upper(),'ON',std) not in found:
                            raise ValueError(tr('未完整提取RI-CLPM个体内滞后路径及95% CI'))
            for nodes in [[within(k,t).upper() for k in range(n)] for t in range(waves)]+[[intercept(k).upper() for k in range(n)]]:
                for a,b in combinations(nodes,2):
                    if not any((x,y,'WITH',std) in found for x,y in ((a,b),(b,a))):raise ValueError(tr('未完整提取RI-CLPM个体内/个体间协方差'))
            for k in range(n):
                for v in range(len(c.get('covariates',[]))):
                    if (f'V{v+1}',intercept(k).upper(),'ON',std) not in found:raise ValueError(tr('未完整提取随机截距协变量路径'))
        expected={intercept(k).upper() for k in range(n)}|{within(k,t).upper() for k in range(n) for t in range(waves)}
        variances=[r for r in raw['variances'] if r['target'] in expected]
        if any(not any(r['target']==v and r['standardization']=='unstandardized' and all(k in r for k in complete) for r in variances) for v in expected):
            raise ValueError(tr('未完整提取随机截距与个体内方差及95% CI；不能确认RI分解'))
        if any(r['estimate']<0 for r in variances if r['standardization']=='unstandardized'):
            raise ValueError(tr('RI-CLPM出现负方差（不适当解）；停止生成路径与中介结论，请检查原始输出'))
        if any(any(term in warning.upper() for term in ('NOT POSITIVE DEFINITE','NON-POSITIVE','STANDARD ERRORS OF THE MODEL PARAMETER ESTIMATES COULD NOT')) for warning in raw['warnings']):
            raise ValueError(tr('RI-CLPM存在非正定矩阵或标准误不可计算；停止生成结论，请检查原始输出'))
        if c.get('indirect'):
            if raw['bootstrap_requested']!=int(c['bootstrap']) or not raw['percentile_bootstrap_requested'] or not raw['bootstrap_completed']:
                raise ValueError(tr('缺少匹配的bootstrap执行记录或百分位CI请求'))
            for t,a,m,b in c['indirect']:
                for std in stds:
                    matches=[r for r in raw['indirect'] if (r['source'],r['mediator'],r['target'],r['standardization'])==(within(a,t).upper(),within(m,t+1).upper(),within(b,t+2).upper(),std) and all(k in r for k in ('estimate','ci_lower','ci_upper'))]
                    if len(matches)!=1:raise ValueError(tr('未提取指定个体内中介的标准化/非标准化bootstrap区间'))
        for row in raw['direct']:
            row['level']='between' if row['target'].startswith('RI') else 'within'
        raw['variances']=variances;raw['automatic_convergence_verified']=False;raw['model']='RI-CLPM'
        return AnalysisResult(raw['direct'],{k:v for k,v in raw.items() if k!='direct'},sha256(path))
    def generate_results(self,c,bundle):
        data=read_json(bundle.directory/'analysis_result.json');meta=read_json(bundle.directory/'clpm_metadata.json')
        # Variance components are reported in original units; standardized unit
        # variances have undefined Mplus p/z sentinels and are not tests.
        rows=[r for r in data['diagnostics']['variances'] if r['standardization']=='unstandardized']
        for row in rows:
            row['label']=meta['labels'].get(row['target'].lower(),row['target'])
            row['level']='between' if row['target'].startswith('RI') else 'within'
        pd.DataFrame(rows).to_csv(bundle.directory/'table6_variance_components.csv',index=False,encoding='utf-8-sig')
        return super().generate_results(c,bundle)
