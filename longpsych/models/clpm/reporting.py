from ...i18n import tr,trf
from itertools import combinations
from pathlib import Path
import html
import numpy as np
import pandas as pd
from scipy.stats import pearsonr
from matplotlib import font_manager
from matplotlib.figure import Figure
from matplotlib.patches import FancyArrowPatch
from .data import alias

def stars(p):return '***' if p<.001 else '**' if p<.01 else '*' if p<.05 else ''
def ptext(p):return '<.001' if p<.001 else f'{p:.3f}'
def table_html(df,decimals=3):return df.to_html(index=False,escape=True,float_format=lambda v:f'{v:.{decimals}f}')
def preliminary(c,d,people,meta,out):
    cols=meta['score_aliases']+meta['covariate_aliases'];x=d[cols];labels=meta['labels'];dec=int(c.get('decimals',3))
    stats=pd.DataFrame({'variable':[labels[v] for v in cols],'N':x.count().values,'M':x.mean().values,'SD':x.std().values,'missing_n':x.isna().sum().values})
    stats.to_csv(out/'table1_descriptives.csv',index=False,encoding='utf-8-sig')
    corr=pd.DataFrame(index=[labels[v] for v in cols],columns=[labels[v] for v in cols],dtype=object)
    ns=pd.DataFrame(index=corr.index,columns=corr.columns,dtype=float);pv=ns.copy()
    for i,a in enumerate(cols):
        for j,b in enumerate(cols):
            pairs=x[[a,b]].dropna() if a!=b else x[[a]].dropna();ns.iloc[i,j]=len(pairs)
            if a==b:corr.iloc[i,j]='1';pv.iloc[i,j]=0;continue
            if len(pairs)>=3 and pairs.iloc[:,0].nunique()>1 and pairs.iloc[:,1].nunique()>1:
                r,p=pearsonr(pairs.iloc[:,0],pairs.iloc[:,1]);corr.iloc[i,j]=f'{r:.{dec}f}'+(stars(p) if c.get('correlation_stars',True) else '');pv.iloc[i,j]=p
            else:corr.iloc[i,j]='NA'
    corr.to_csv(out/'table1_correlations.csv',encoding='utf-8-sig');ns.to_csv(out/'table1_pairwise_n.csv',encoding='utf-8-sig');pv.to_csv(out/'table1_correlation_p.csv',encoding='utf-8-sig')
    display=stats.copy()
    if c.get('mean_sd','separate')=='combined':
        display['M ± SD']=[f'{m:.{dec}f} ± {s:.{dec}f}' for m,s in zip(display.M,display.SD)];display=display.drop(columns=['M','SD'])
    combined=display.set_index('variable').join(corr).reset_index()
    combined.to_csv(out/'table1_publication.csv',index=False,encoding='utf-8-sig')
    demo=[]
    for spec in c.get('demographics',[]):
        s=people[spec['column']];label=spec.get('label',spec['column'])
        if spec['type']=='continuous':
            z=pd.to_numeric(s,errors='raise');demo.append({'variable':label,'category':'','N':z.count(),'M':z.mean(),'SD':z.std(),'percent_valid':np.nan,'missing_n':z.isna().sum()})
        else:
            for value,count in s.value_counts().items():demo.append({'variable':label,'category':value,'N':count,'M':np.nan,'SD':np.nan,'percent_valid':100*count/s.count(),'missing_n':s.isna().sum()})
    pd.DataFrame(demo,columns=['variable','category','N','M','SD','percent_valid','missing_n']).to_csv(out/'table0_demographics.csv',index=False,encoding='utf-8-sig')
    (out/'participants_zh.md').write_text(trf('原始样本 {0} 人；全部总分缺失 {1} 人；其余样本中协变量缺失排除 {2} 人。分析样本 {3} 人。人口学统计以分析样本为分母；分类比例以该人口学变量非缺失人数为分母，编码不作推断。\n', meta['input_n'], meta['all_scores_missing_n'], meta['missing_covariate_excluded_n'], meta['analysis_n']),encoding='utf-8')
    fig=Figure(figsize=(8,4));ax=fig.subplots();ax.imshow(x.isna().mean().to_numpy()[None,:],vmin=0,vmax=1,cmap='Blues',aspect='auto');ax.set_xticks(range(len(cols)),cols,rotation=60);ax.set_yticks([0],['Missing proportion']);fig.tight_layout();fig.savefig(out/'figure1_missingness.png',dpi=160)

def diagram(c,meta,rows=None,options=None):
    ri=c.get('model_id')=='riclpm.panel.continuous'
    from ..riclpm.syntax import within,intercept
    node=within if ri else alias
    title='RI-CLPM' if ri else 'CLPM'
    opt={'ar':True,'cross':True,'within':True,'standardized':True,'stars':True,'p':False,'ci':False,'covariates':False,'nonsignificant':'fade',**(options or {})}
    available={f.name for f in font_manager.fontManager.ttflist}
    font=next((f for f in ['Microsoft YaHei','PingFang SC','Noto Sans CJK SC','Arial Unicode MS'] if f in available),'DejaVu Sans')
    n=len(c['constructs']);w=len(c['waves']);fig=Figure(figsize=(max(9,w*3.4),max(5,n*2.2)))
    ax=fig.subplots();pos={node(k,t).upper():(t*3,-k*2) for t in range(w) for k in range(n)}
    if ri:
        for k in range(n):pos[intercept(k).upper()]=(-3,-k*2)
    cov=meta['covariate_aliases']
    if opt['covariates']:
        for i,v in enumerate(cov):pos[v.upper()]=((i+1)*3*(w-1)/(len(cov)+1),2)
    std='STDYX' if opt['standardized'] else 'unstandardized';selected=[r for r in (rows or []) if r['standardization']==std]
    if rows is None:
        for t in range(1,w):
            for a in range(n):
                for b in range(n):selected.append({'source':node(a,t-1).upper(),'target':node(b,t).upper(),'operator':'ON'})
        for t in range(w):
            for a,b in combinations(range(n),2):selected.append({'source':node(a,t).upper(),'target':node(b,t).upper(),'operator':'WITH'})
        if ri:
            for a,b in combinations(range(n),2):selected.append({'source':intercept(a).upper(),'target':intercept(b).upper(),'operator':'WITH'})
        for t in range(w):
            if not t or c.get('covariate_scope','all')=='all':
                for a in range(n):
                    for v in cov:selected.append({'source':v.upper(),'target':intercept(a).upper() if ri else node(a,t).upper(),'operator':'ON'})
    hidden=0
    for r in selected:
        a,b=r['source'],r['target'];op=r['operator']
        if a not in pos or b not in pos:continue
        within=op=='WITH';is_cov=a.lower() in cov
        same=a.split('T')[0]==b.split('T')[0]
        if (within and not opt['within']) or (not within and not is_cov and not opt['ar' if same else 'cross']):continue
        nonsig=r.get('p',0)>=.05
        if nonsig and opt['nonsignificant']=='hide':hidden+=1;continue
        alpha=.2 if nonsig and opt['nonsignificant']=='fade' else .85
        x,y=pos[a];xx,yy=pos[b];rad=.32 if within else (.10 if y!=yy else 0)
        patch=FancyArrowPatch((x,y),(xx,yy),arrowstyle='<->' if within else '-|>',connectionstyle=f'arc3,rad={rad}',mutation_scale=12,shrinkA=29,shrinkB=29,linewidth=1.1,color='#567184' if within else '#203d55',alpha=alpha);ax.add_patch(patch)
        if 'estimate' in r:
            label=f"{r['estimate']:.2f}"+(stars(r['p']) if opt['stars'] else '')
            if opt['p']:label+=(' p < .001' if r['p']<.001 else ' p = '+ptext(r['p']))
            if opt['ci'] and 'ci_lower' in r:label+=f" [{r['ci_lower']:.2f},{r['ci_upper']:.2f}]"
            f=.32 if y<yy else .68
            ax.text(x+(xx-x)*f,(y+(yy-y)*f)-rad*.8,label,fontsize=7,alpha=alpha,bbox={'facecolor':'white','edgecolor':'none','alpha':.8},ha='center')
    for v,(x,y) in pos.items():
        ax.text(x,y,v,ha='center',va='center',fontsize=10,bbox={'boxstyle':'round,pad=.65','fc':'#f0f6fa','ec':'#658297'})
    for t in range(w):ax.text(t*3,1,str(c['waves'][t]),ha='center',weight='bold',fontfamily=font)
    ax.set_xlim(-4.2 if ri else -1.2,(w-1)*3+1.2);ax.set_ylim(-2*(n-1)-1.2,3 if opt['covariates'] else 1.6);ax.axis('off')
    legend='; '.join(f'{"W" if ri else "C"}{k+1}: {x["name"]}' for k,x in enumerate(c['constructs']))
    fig.suptitle(title+' · '+('STDYX' if opt['standardized'] else 'Unstandardized') if rows is not None else title+' · specification preview (no estimates)',fontsize=12)
    fig.text(.04,.025,legend+(' | RI: between; W: within; fixed loadings omitted' if ri else '')+'\n'+f'Covariates {"shown" if opt["covariates"] else "omitted from figure"}; nonsignificant: {opt["nonsignificant"]}; hidden paths: {hidden}.',fontsize=8,wrap=True,fontfamily=font)
    fig.subplots_adjust(bottom=.16,top=.9)
    return fig

def results(c,meta,parsed,out):
    ri=c.get('model_id')=='riclpm.panel.continuous';title='RI-CLPM' if ri else 'CLPM';prefix='W' if ri else 'C'
    direct=pd.DataFrame(parsed['direct']);ind=pd.DataFrame(parsed['indirect']);fit=pd.DataFrame([parsed['fit']])
    for df in (direct,ind):
        if df.empty:continue
        for col in ('source','target','mediator'):
            if col in df:df[col+'_label']=df[col].map(lambda s:meta['labels'].get(s.lower(),s))
        if 'p' in df:df['p_display']=df.p.map(ptext)
        if 'ci_lower' in df:df['CI_excludes_zero']=(df.ci_lower*df.ci_upper>0)
        df['interval_type']='percentile bootstrap' if c.get('indirect') else 'symmetric frequentist'
    # Readable variable names first; the Mplus codes (C1T1, V1, ...) stay as later columns for tracing.
    direct,ind=[df[[x for x in df if x.endswith('_label')]+[x for x in df if not x.endswith('_label')]] for df in (direct,ind)]
    direct.to_csv(out/'table4_direct_effects.csv',index=False,encoding='utf-8-sig')
    if not ind.empty:ind.to_csv(out/'table5_indirect_effects.csv',index=False,encoding='utf-8-sig')
    fit.to_csv(out/'table3_model_fit.csv',index=False,encoding='utf-8-sig')
    import json
    settings=out/'diagram_display.json'
    opt=json.loads(settings.read_text()) if settings.exists() else c.get('diagram',{})
    fig=diagram(c,meta,parsed['direct'],opt);fig.savefig(out/'figure2_paths.png',dpi=220);fig.savefig(out/'figure2_paths.svg')
    f=parsed['fit'];text=[tr('# 结果草稿'),tr('数据性质：')+c.get('sample_type',tr('未声明')), (tr('RI-CLPM将稳定个体间差异与个体内偏离分开建模；滞后路径及间接效应描述个体内纵向关联，不自动构成因果证据。随机截距参数及其协变量路径属于个体间层面。') if ri else tr('CLPM估计总体纵向关联，未分离稳定个体差异与个体内波动；路径与间接效应均不自动构成因果证据。')),
      tr('## 模型拟合'), tr('；').join(f'{k}={v if v is not None else tr("未提取")}' for k,v in f.items())+tr('。'),
      tr('该模型自由度为0，整体拟合指标不能用于评价拟合优劣。') if f.get('df')==0 else tr('需结合残差、理论、估计警告及样本信息量综合判断拟合；本工具不自动判定通过。')]
    if (out/'table2_measurement.csv').exists():
        mt=pd.read_csv(out/'table2_measurement.csv')
        text+=[tr('## 测量质量'), tr('测量模型状态：')+tr('；').join(str(row['Model'])+' — '+str(row['status']) for _,row in mt.iterrows())+tr('。见表2；本软件不自动认定测量等值成立。')]
    if parsed['warnings']:text+=[tr('输出包含估计警告；下列结果尚不能直接用于发表。')]+parsed['warnings']
    for a,b in combinations(range(len(c['constructs'])),2):
        text+=['## '+c['constructs'][a]['name']+' ↔ '+c['constructs'][b]['name']]
        for r in parsed['direct']:
            if r['standardization']!='STDYX' or r['operator']!='ON' or 'estimate' not in r:continue
            if {r['source'].split('T')[0],r['target'].split('T')[0]}!={f'{prefix}{a+1}',f'{prefix}{b+1}'}:continue
            text+=[trf('{0} → {1}：β={2:.3f}，p {3}，95% CI [{4:.3f}, {5:.3f}]。这是控制模型内其他预测变量后的纵向关联。', meta['labels'][r['source'].lower()], meta['labels'][r['target'].lower()], r['estimate'], ('< .001' if r['p']<.001 else '= '+ptext(r['p'])), r.get('ci_lower',float('nan')), r.get('ci_upper',float('nan')))]
    if not ind.empty:text+=[tr('## 纵向间接效应'),trf('使用ML及{0}次请求的百分位bootstrap；输出记录成功次数为{1}，仍须核对原始诊断。标准化与非标准化间接效应分别列于表5；CI不含0不等同于已确立因果中介。未作多重检验校正。', c['bootstrap'], parsed.get('bootstrap_completed',tr('未提取')))]
    (out/'results_zh.md').write_text('\n\n'.join(text),encoding='utf-8')
    manuscript='\n\n'.join((out/p).read_text(encoding='utf-8') for p in ('participants_zh.md','methods_zh.md','results_zh.md','captions_zh.md'))
    (out/'report_zh.md').write_text(manuscript,encoding='utf-8')
    parts=['<!doctype html><meta charset="utf-8"><title>LongPsych '+title+' · Draft</title><style>body{font:15px sans-serif;margin:40px;max-width:1500px}table{border-collapse:collapse;font-size:12px}td,th{border-bottom:1px solid #ddd;padding:7px}pre{white-space:pre-wrap}img{max-width:100%}</style><h1>LongPsych '+title+tr(' · 待核查草稿</h1><pre>')+html.escape(manuscript)+'</pre>']
    for p in sorted(out.glob('table*.csv')):
        frame=pd.read_csv(p);render=table_html(frame,int(c.get('decimals',3)))
        if p.name=='table5_indirect_effects.csv' and 'CI_excludes_zero' in frame:
            # Bold complete evidence-bearing rows, not just a selected p value.
            import re
            chunks=re.findall(r'<tr>.*?</tr>',render,re.S)
            for i,bold in enumerate(frame.CI_excludes_zero):
                if bold and i+1<len(chunks):render=render.replace(chunks[i+1],chunks[i+1].replace('<tr>','<tr style="font-weight:bold">'))
        parts+=['<h2>'+html.escape(p.stem)+'</h2>'+render]
    parts+=['<img src="figure2_paths.png" alt="Panel model path diagram">']
    (out/'report_zh.html').write_text('\n'.join(parts),encoding='utf-8')
