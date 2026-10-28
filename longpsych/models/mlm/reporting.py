from ...i18n import tr,trf
import html
import pandas as pd
from matplotlib.figure import Figure
from scipy.stats import chi2
from ...core.io import read_json,sha256
from ...core.readable import document,markdown
from .parser import parse
from .syntax import generate

def results(c,out):
    result=read_json(out/'analysis_result.json');meta=read_json(out/'mlm_metadata.json');rows=result['parameters'];diag=result['diagnostics'];aliases={k.upper():v for k,v in meta['aliases'].items()}
    aliases.update({'IW':tr('个体内间接效应 a×b'),'IB':tr('个体间间接效应 a×b'),'TW':tr('个体内总效应 c′+ab'),'TB':tr('个体间总效应 c′+ab'),'SL':tr('个体内X随机斜率')})
    levels={'WITHIN':tr('个体内'),'BETWEEN':tr('个体间'),'DERIVED':tr('派生效应')}
    sections={'ON':tr('回归路径'),'WITH':tr('协方差'),'Means':tr('均值'),'Intercepts':tr('截距'),'Variances':tr('方差'),'Residual Variances':tr('残差方差'),'New/Additional Parameters':tr('间接与总效应')}
    records=[]
    for r in rows:
        label=(aliases.get(r['target'],r['target'])+' ← ' if r['section']=='ON' else (aliases.get(r['target'],r['target'])+' ↔ ' if r['section']=='WITH' else ''))+aliases.get(r['term'],r['term'])
        records.append({tr('层面'):levels.get(r['level'],r['level']),tr('类型'):(tr('固定约束') if r.get('fixed') else sections.get(r['section'],r['section'])),tr('参数'):label,tr('估计值'):r['estimate'],tr('标准误'):r.get('se'),'p':r.get('p'),tr('95%下限'):r.get('ci_lower'),tr('95%上限'):r.get('ci_upper')})
    params=pd.DataFrame(records);params.to_csv(out/'table4_mlm_parameters.csv',index=False,encoding='utf-8-sig')
    effects=params[params[tr('类型')]==tr('间接与总效应')];effects.to_csv(out/'table5_mlm_indirect.csv',index=False,encoding='utf-8-sig')
    models=[];aux={}
    for block,label in [('null',tr('M0 空模型')),('controls',tr('M1 控制变量'))]:
        folder=out/'blocks'/block
        if (folder/'model.out').exists():
            p=read_json(folder/'provenance.json')
            if p['output_sha256']!=sha256(folder/'model.out'):raise ValueError(tr('分步模型输出已改变'))
            rr,dd=parse(folder/'model.out',generate(c,meta,block),meta['analysis_rows']);aux[block]=(rr,dd)
            models.append({tr('模型'):label,tr('分析记录数'):meta['analysis_rows'],tr('被试数'):meta['persons'],'logLik':dd['loglikelihood'],tr('参数数'):dd['n_parameters'],'AIC':dd['AIC'],'BIC':dd['BIC'],tr('必要检查通过'):dd['publishable']})
    models.append({tr('模型'):'M2 '+{'regression':tr('随机截距回归'),'random_slope':tr('随机斜率回归'),'mediation':tr('多层中介')}[c['mode']],tr('分析记录数'):meta['analysis_rows'],tr('被试数'):meta['persons'],'logLik':diag['loglikelihood'],tr('参数数'):diag['n_parameters'],'AIC':diag['AIC'],'BIC':diag['BIC'],tr('必要检查通过'):diag['publishable']})
    comparisons=pd.DataFrame(models);comparisons[tr('比较说明')]=''
    for i in range(1,len(comparisons)):
        reason=tr('MLR不使用普通似然比卡方检验')
        if c['mode']=='mediation':reason=tr('中介增加结局方程，与回归步骤的AIC/BIC和似然不能直接比较')
        elif i==len(comparisons)-1 and c['mode']=='random_slope':reason=tr('随机方差不能小于0，普通卡方差异p值不准确，不自动计算')
        elif c.get('estimator','MLR')=='ML':
            a,b=models[i-1],models[i];df=(b[tr('参数数')]-a[tr('参数数')]) if a[tr('参数数')] is not None and b[tr('参数数')] is not None else 0
            if a[tr('必要检查通过')] and b[tr('必要检查通过')] and df>0 and a['logLik'] is not None and b['logLik'] is not None:
                stat=2*(b['logLik']-a['logLik'])
                if stat>=0:comparisons.loc[i,'LR χ²']=stat;comparisons.loc[i,tr('差异df')]=df;comparisons.loc[i,tr('差异p')]=chi2.sf(stat,df);reason=tr('同样本、同结局固定效应嵌套ML比较')
                else:reason=tr('似然顺序异常，不能进行差异检验')
            else:reason=tr('参数差或模型诊断不支持差异检验')
        comparisons.loc[i,tr('比较说明')]=reason
    comparisons.to_csv(out/'table3_mlm_steps.csv',index=False,encoding='utf-8-sig')
    icc=None
    if 'null' in aux:
        rr,dd=aux['null'];v={r['level']:r['estimate'] for r in rr if r['term']=='YY' and r['section'] in ('Variances','Residual Variances')}
        if dd['publishable'] and all(k in v and v[k]>=0 for k in ('WITHIN','BETWEEN')) and sum(v.values())>0:icc=v['BETWEEN']/(v['WITHIN']+v['BETWEEN'])
    text=tr('# 多层日记模型结果\n\n')+trf('{0}；X={1}，Y={2}{3}。\n\n',c['sample_type'],c['x'],c['y'],trf('，M={0}',c['m']) if c['mode']=='mediation' else '')
    text+=trf('共同分析样本：{0} 人、{1} 条记录；因缺失排除 {2} 条，因仅剩一次有效测量排除 {3} 条。\n\n', meta['persons'], meta['analysis_rows'], meta['excluded_missing_rows'], meta['excluded_singleton_rows'])
    text+=tr('空模型 ICC：')+(f'{icc:.3f}' if icc is not None else tr('未获得可解释估计'))+tr('。\n\n')
    notes=[w for w in diag.get('warnings',[]) if w not in diag['required_failures']]
    if not diag['publishable']:text+=tr('必要自动检查未通过，以下仅为诊断参数，不生成效应结论。\n\n')+'\n'.join(map(str,diag['required_failures']))+'\n\n'
    elif notes:text+=tr('必要自动检查通过，但Mplus输出了警告；须逐条核查后再报告结果，并人工检查模型假设与时间依赖。\n\n')
    else:text+=tr('必要自动检查通过，仍须人工检查模型假设与时间依赖。\n\n')
    if notes:text+=tr('Mplus输出警告（须逐条核查后再报告结果）：')+'\n'+'\n'.join('- '+w for w in notes)+'\n\n'
    if diag['publishable']:
        for r in rows:
            if (r['section']=='ON' and r['term'] in ('XW','XB','XX','MM')) or (r['section']=='Means' and r['term']=='SL') or (r['level']=='DERIVED' and r['term'] in ('IW','IB')):
                if r.get('ci_lower') is not None:text+=trf('- {0} {1}：B={2:.3f}，95% CI [{3:.3f}, {4:.3f}]。\n',levels.get(r['level']),(aliases.get(r['target'],r['target'])+' ← ' if r['section']=='ON' else '')+aliases.get(r['term'],r['term']),r['estimate'],r['ci_lower'],r['ci_upper'])
    text+=tr('\n均为非标准化参数。区间为Delta法/正态近似区间，不是bootstrap。个体内与个体间关联不能互相替代；同日中介不能证明时间先后或因果机制。\n')
    (out/'results_zh.md').write_text(text,encoding='utf-8');methods=(out/'methods_zh.md').read_text();(out/'report_zh.md').write_text(methods+'\n'+text,encoding='utf-8')
    tables=''
    for title,frame in [(tr('Table 3 分步模型'),comparisons),(tr('Table 4 参数'),params),(tr('Table 5 间接效应'),effects)]:tables+='<h2>'+title+'</h2><div class="table-wrap">'+frame.to_html(index=False,na_rep='—',float_format=lambda v:f'{v:.3f}',escape=True)+'</div>'
    (out/'report_zh.html').write_text(document(tr('日记多层模型'),markdown(text)+tables+markdown(methods)),encoding='utf-8')
    plotted=[r for r in rows if (r['section']=='ON' or (r['section']=='Means' and r['term']=='SL')) and r.get('ci_lower') is not None]
    fig=Figure(figsize=(9,max(4,len(plotted)*.32+1)));ax=fig.subplots()
    for i,r in enumerate(plotted):ax.plot([r['ci_lower'],r['ci_upper']],[i,i],color='#287986');ax.scatter([r['estimate']],[i],color='#287986')
    from matplotlib import font_manager
    fonts={f.name for f in font_manager.fontManager.ttflist};font=next((f for f in ['Microsoft YaHei','PingFang SC','Noto Sans CJK SC','Arial Unicode MS'] if f in fonts),'DejaVu Sans')
    ax.set_yticks(range(len(plotted)),[levels[r['level']]+': '+aliases.get(r['target'],r['target'])+' ← '+aliases.get(r['term'],r['term']) for r in plotted],fontfamily=font);ax.axvline(0,color='gray',linestyle='--');ax.set_xlabel('Unstandardized estimate and 95% CI');ax.set_title(('SIMULATED DATA | ' if c['sample_type']=='SIMULATED DATA' else '')+('MLM estimates' if diag['publishable'] else 'DIAGNOSTIC ONLY'));fig.tight_layout();fig.savefig(out/'figure1_mlm_effects.png',dpi=180);fig.savefig(out/'figure1_mlm_effects.svg')
    (out/'captions_zh.md').write_text(tr('图1：非标准化路径估计及95%区间。WITHIN为个体内，BETWEEN为个体间。别名对应：')+ tr('；').join(k+'='+v for k,v in aliases.items())+tr('。'),encoding='utf-8')
    if c['mode']=='mediation':
        from .plotting import mediation_figure
        mediation_figure(c,rows,diag,out)
        caption=tr('图2：多层中介路径图。上半部分为个体间，下半部分为个体内；箭头标注非标准化 a、b、c′，各层单独列出间接效应及 Delta 法95%区间。')
        with (out/'captions_zh.md').open('a',encoding='utf-8') as f:f.write('\n\n'+caption)
        graphic=tr('<h2>Figure 2 · 多层中介路径图</h2><figure><img src="figure2_mlm_mediation.png" alt="个体间与个体内中介路径图" style="width:100%;max-width:1100px"><figcaption>')+caption+'</figcaption></figure>'
        (out/'report_zh.html').write_text(document(tr('日记多层模型'),markdown(text)+graphic+tables+markdown(methods)),encoding='utf-8')
    return out/'report_zh.md' 
