"""Human-readable views. Statistical source files remain unchanged."""
from ...i18n import tr,trf,Texts
import pandas as pd
from .config import FORMS
LABELS=Texts({'input_n':'原始人数','analysis_n':'纳入人数','excluded_n':'排除人数','all_missing_n':'全部波次缺失人数','one_wave_n':'仅一波有效人数','wave':'波次','time':'实际时间','n_valid':'有效人数','mean':'均值','sd':'标准差','min':'最小值','max':'最大值','skew':'偏度','excess_kurtosis':'超额峰度','missing_n':'缺失人数','candidate':'候选模型','state':'运行状态','error':'失败原因','N':'样本量','chi_square':'χ²','df':'自由度','CFI':'CFI','TLI':'TLI','RMSEA':'RMSEA','RMSEA_CI90_lower':'RMSEA 90%下限','RMSEA_CI90_upper':'RMSEA 90%上限','SRMR':'SRMR','AIC':'AIC','BIC':'BIC','publishable':'必要检查','comparable':'可比较','source':'结果来源','section':'参数类型','lhs':'参数','rhs':'关联参数','estimate':'估计值','se':'标准误','ci_lower':'95%下限','ci_upper':'95%上限','p':'p值','fixed':'是否固定','standardization':'尺度'})
STATES=Texts({'rendered':'报告已生成','prepared':'已准备','pending':'待运行','failed':'运行失败','interrupted':'已中断','estimated':'已估计','parsed':'已解析'})
SECTIONS=Texts({'Means':'增长均值','Variances':'增长方差','Residual Variances':'观测残差方差','WITH':'增长协方差','Intercepts':'观测截距','BY':'固定载荷'})
FACTORS=Texts({'I':'I · 参考时间水平','S':'S · 线性变化','Q':'Q · 二次变化'})
REVIEW=Texts({'measurement_comparability':('测量可比性','确认各波测量同一构念、计分一致；本版未执行题项等值性检验。'),'missingness_MAR':('缺失机制','结合失访原因判断似然缺失处理的MAR假设是否合理。'),'sample_information':('样本信息量','检查纳入人数、各波有效人数，以及仅一波有效者的比例。'),'fit_and_residuals':('拟合与残差','综合拟合指标、残差和不适当解判断；不能只看正常结束。'),'time_units':('时间与单位','确认实际间隔、单位和截距参考时间与研究设计一致。'),'noncausal_interpretation':('解释注意事项','增长趋势和关联不直接证明因果关系。')})

def table_view(frame,kind):
    f=frame.copy()
    if kind=='parameters':
        if 'standardization' in f:f=f.loc[f.standardization=='unstandardized']
        if 'section' in f:f=f.loc[f.section.isin(['Means','Variances','Residual Variances','WITH'])]
        columns=['section','lhs','rhs','estimate','se','ci_lower','ci_upper','p','fixed']
    elif kind=='comparison':columns=['candidate','state','N','chi_square','df','CFI','TLI','RMSEA','SRMR','AIC','BIC','publishable','comparable','source','error']
    else:columns=[k for k in f.columns if k in LABELS]
    f=f[[k for k in columns if k in f]]
    for k in f:
        if k=='candidate':f[k]=f[k].map(lambda v:FORMS.get(v,v))
        elif k=='state':f[k]=f[k].map(lambda v:STATES.get(v,v))
        elif k=='section':f[k]=f[k].map(lambda v:SECTIONS.get(v,v))
        elif k in ('lhs','rhs'):f[k]=f[k].map(lambda v:FACTORS.get(v,v))
        elif k=='source':f[k]=f[k].map({'internal_bound':tr('本机绑定输出'),'external_unverified':tr('外部待核查')})
        elif k in ('publishable','comparable','fixed'):
            f[k]=f[k].map(lambda v:'—' if pd.isna(v) else ((tr('通过（仍需人工审阅）') if v else tr('未通过，停止结论')) if k=='publishable' else (tr('是') if v else tr('否'))))
        elif k=='p':f[k]=f[k].map(lambda v:'—' if pd.isna(v) else ('<.001' if v<.001 else f'{v:.3f}'))
        elif pd.api.types.is_numeric_dtype(f[k]):f[k]=f[k].map(lambda v:'—' if pd.isna(v) else (str(int(v)) if k.endswith('_n') or k in ('N','df','n_valid','missing_n') else f'{v:.3f}'))
    return f.fillna('—').rename(columns=dict(LABELS.items()))

def review_text(review):
    if not review:return tr('尚未生成审阅结果。请先估计并生成报告。')
    failures=review.get('required_failures',[])
    text=tr('自动检查：')+(tr('未通过，停止生成增长结论。') if failures else (tr('必要检查通过，仍需完成下列人工审阅。') if review.get('publishable') else tr('结果尚待核查。')))+'\n\n'
    if failures:text+=tr('需要处理的问题：\n')+'\n'.join('• '+str(v) for v in failures)+'\n\n'
    text+=tr('人工审阅清单（尚未由软件独立验证）\n\n')
    for item in review.get('items',[]):
        title,helptext=REVIEW.get(item['id'],(item['id'],tr('请结合研究设计和原始输出核查。')));text+='□ '+title+'\n'+helptext+'\n\n'
    return text+tr('必要检查通过不代表自动证明收敛、测量可比性或因果关系。')

def quality_text(meta):
    return '\n'.join(LABELS[k]+tr('：')+str(meta[k]) for k in ('input_n','analysis_n','excluded_n','all_missing_n','one_wave_n'))+tr('\n各波有效人数：')+ tr('、').join(map(str,meta['n_by_wave']))+'\n\n'+'\n'.join(meta.get('warnings',[]))
