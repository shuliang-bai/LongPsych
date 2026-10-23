from ...i18n import tr,trf
from pathlib import Path
import html
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib import font_manager,rc_context
from ...core.io import read_json,write_json
from ...core.readable import markdown,document
from .predictions import predict
from .config import FORMS
from .presentation import table_view

def preliminary(c,d,meta,out):
    rows=[]
    for k,a in enumerate(d):
        v=d[a];rows.append({'wave':c['waves'][k],'time':c['times'][k],'n_valid':int(v.count()),'mean':v.mean(),'sd':v.std(),'min':v.min(),'max':v.max(),'skew':v.skew(),'excess_kurtosis':v.kurt(),'missing_n':int(v.isna().sum())})
    pd.DataFrame(rows).to_csv(out/'table2_descriptives.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame([{k:v for k,v in meta.items() if k.endswith('_n')}]).to_csv(out/'table1_sample.csv',index=False,encoding='utf-8-sig')
    method=trf('# LGCM 方法草稿\n\n数据性质：{0}。使用单构念连续总分的{1}，估计量{2}。实际时间：{3}，单位{4}；截距参考时间{5}。采用固定载荷增长因子，观测截距固定0。方差与残差约束见model.inp及lgcm_metadata.json。\n\n纳入至少{6}波有效总分的个体（N={7}）；各波N单独报告。总分缺失由似然处理，需MAR及模型正确等假设；不是均值填补。增长模型分析总分，未执行题项测量等值性检验；若提供题项，仅独立计算内部一致性α，不进入增长模型。该模型不提供因果识别。\n', c.get('sample_type',tr('未声明')), FORMS[c['lgcm']['candidates'][0]['processes'][0]['form']], c['estimator'], c['times'], c['time_unit'], c['time_origin'], c['lgcm']['missing']['min_observed_waves'], meta['analysis_n'])
    (out/'methods_zh.md').write_text(method,encoding='utf-8')

def curve(c,desc,rows,settings=None,publishable=True):
    settings=settings or {};fig=Figure(figsize=(settings.get('width',8),settings.get('height',5)),constrained_layout=True);ax=fig.add_subplot(111)
    ax.plot(desc['time'],desc['mean'],'o--',color='#596579',linewidth=1.5,markerfacecolor='white',label='Observed mean')
    grid=np.linspace(min(c['times']),max(c['times']),151);y=predict(c,rows,grid)
    if y is not None:ax.plot(grid,y,color='#267F83',linewidth=2.6,label='Model-implied mean'+(' (diagnostic only)' if not publishable else ''))
    ax.set(xlabel=settings.get('xlabel','Time ('+c['time_unit']+')'),ylabel=settings.get('ylabel','Score'),title=settings.get('title','Observed and model-implied growth'))
    available={f.name for f in font_manager.fontManager.ttflist}
    font=next((f for f in ['Microsoft YaHei','PingFang SC','Noto Sans CJK SC','Arial Unicode MS'] if f in available),'DejaVu Sans')
    for label in (ax.title,ax.xaxis.label,ax.yaxis.label):label.set_fontfamily(font)
    if c.get('sample_type')=='simulated':fig.suptitle('SIMULATED · illustrative data',fontsize=9,color='#596579')
    ax.set_xticks(c['times']);ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.18);ax.legend(frameon=False);ax.tick_params(labelsize=settings.get('font_size',11))
    for t,v,n in zip(desc['time'],desc['mean'],desc['n_valid']):ax.annotate('n='+str(n),(t,v),xytext=(0,9),textcoords='offset points',ha='center',fontsize=8,color='#596579')
    return fig,grid,y

def results(c,out):
    result=read_json(out/'analysis_result.json');raw=result['diagnostics'];rows=result['parameters'];settings=read_json(out/'display_settings.json') if (out/'display_settings.json').exists() else {}
    desc=pd.read_csv(out/'table2_descriptives.csv');fig,grid,y=curve(c,desc,rows,settings,raw['publishable'])
    with rc_context({'svg.fonttype':'none'}):
        for ext in ('png','svg'):fig.savefig(out/('figure1_growth.'+ext),dpi=180)
    # Aggregated data only; no participant-level trajectories are exported.
    pd.DataFrame({'time':grid,'predicted_mean':y if y is not None else np.full(len(grid),np.nan),'output_hash':result['raw_output_hash']}).to_csv(out/'table_figure1_predictions.csv',index=False,encoding='utf-8-sig')
    display=pd.DataFrame(rows);display.to_csv(out/'table4_growth_parameters.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame([raw['fit']]).to_csv(out/'table3_fit.csv',index=False,encoding='utf-8-sig')
    source=tr('本机Mplus输出已绑定本次调用；仍需核查估计诊断。') if result['source']=='internal_bound' else tr('外部导入输出，数据来源未能独立验证；仅为待核查草稿。')
    reasons=raw['required_failures'];status=(tr('必要自动检查通过，但Mplus输出了警告；须逐条核查后再报告结果。') if raw['warnings'] else tr('必要自动检查通过，仍需人工审阅。')) if raw['publishable'] else tr('停止生成增长结论：')+tr('；').join(reasons)
    text=tr('# LGCM 结果草稿\n\n')+source+'\n\n'+status+'\n\n'
    if c.get('sample_type')=='simulated':text+=tr('**SIMULATED：模拟示例，不是实证研究结果。**\n\n')
    if raw['publishable']:
        for r in rows:
            if r['section']=='Means' and r['standardization']=='unstandardized':
                p=r.get('p');ptext='<.001' if p==0 else ('='+format(p,'.3f') if p is not None else tr('不可用'))
                text+=trf('增长因子 {0} 均值={1:.3f}，95% CI [{2:.3f}, {3:.3f}]，p{4}。\n\n', r['lhs'], r['estimate'], r['ci_lower'], r['ci_upper'], ptext)
    if raw['fit'].get('df')==0:text+=tr('本模型df=0，整体拟合不能用于评价模型优劣。\n\n')
    if raw['warnings']:text+=tr('Mplus警告：')+tr('；').join(raw['warnings'])+'\n\n'
    text+=tr('曲线的点线是各波实际观察均值，实线由Mplus非标准化增长均值计算。两者可能因缺失样本构成或模型约束而不同。本版不绘制均值置信带，不默认外推；图不能代替拟合检查。I是参考时间水平，S是参考时间处的线性变化率，Q为二次项（如有），不单凭Q正负宣布U型。\n')
    (out/'results_zh.md').write_text(text,encoding='utf-8');(out/'report_zh.md').write_text((out/'methods_zh.md').read_text(encoding='utf-8')+'\n'+text,encoding='utf-8')
    views=[(tr('Table 1 样本'),table_view(pd.read_csv(out/'table1_sample.csv'),'sample')),(tr('Table 2 描述统计'),table_view(desc,'descriptives')),(tr('Table 3 模型拟合'),table_view(pd.DataFrame([raw['fit']]),'fit')),(tr('Table 4 增长参数（非标准化）'),table_view(display,'parameters'))]
    for filename,title in [('table2_quality.csv',tr('Table 2 附表：逐波数据质量')),('table2_effective_waves.csv',tr('Table 2 附表：有效波次分布')),('table5_reliability.csv',tr('Table 5 测量质量：内部一致性')),('table5_stability.csv',tr('Table 5 附表：跨波总分关联'))]:
        if (out/filename).exists():views.append((title,pd.read_csv(out/filename).fillna('—')))
    tables=''.join('<h2>'+title+'</h2><div class="table-wrap">'+frame.to_html(index=False,escape=True,na_rep='—')+'</div>' for title,frame in views)
    body=markdown(text)+tr('<div class="figure"><img src="figure1_growth.png" alt="观察均值与模型预测曲线"></div>')+tables+markdown((out/'methods_zh.md').read_text(encoding='utf-8'))
    doc=document(tr('LongPsych · LGCM 分析报告'),body)
    (out/'report_zh.html').write_text(doc,encoding='utf-8')
    return out/'report_zh.md'
