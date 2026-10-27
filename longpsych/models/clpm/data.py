"""Validated continuous-score panel data; never infer category coding."""
from ...i18n import tr,trf
from pathlib import Path
import numpy as np
import pandas as pd

MODEL='clpm.panel.continuous'
def alias(k,t):return f'c{k+1}t{t+1}'
def validate(c):
    w=c['waves']; cs=c['constructs']
    ri=c.get('model_id')=='riclpm.panel.continuous'
    if ri and len(w)<3:raise ValueError(tr('RI-CLPM至少需要3波'))
    if not 2<=len(w)<=6 or not 2<=len(cs)<=4:raise ValueError(tr('支持2–6波、2–4个构念'))
    if len(set(w))!=len(w):raise ValueError(tr('波次编码必须唯一'))
    times=c.get('times',list(range(len(w))))
    if len(times)!=len(w) or not np.isfinite(times).all() or not all(b>a for a,b in zip(times,times[1:])):raise ValueError(tr('测量时间须为严格递增的数值'))
    if len(set(x['name'] for x in cs))!=len(cs) or any(not x['name'].strip() for x in cs):raise ValueError(tr('构念名称须非空且唯一'))
    layout=c.get('layout','wide')
    if layout not in ('wide','long'):raise ValueError(tr('数据格式须为wide或long'))
    cols=[]
    for x in cs:
        v=x['columns']
        if len(v)!=(len(w) if layout=='wide' else 1):raise ValueError(tr('请映射每波总分；长表每构念映射一列'))
        cols+=v
        if c.get('measurement',{}).get('enabled'):
            items=x.get('items',[])
            if len(items)!=(len(w) if layout=='wide' else 1) or any(len(z)<3 for z in items) or len(set(map(len,items)))!=1:raise ValueError(tr('连续题项CFA要求每构念至少3题，逐波对应、题数一致'))
            cols += [v for row in items for v in row]
    cov=c.get('covariates',[])
    allcols=cols+cov+[c['id']]+([c['wave_column']] if layout=='long' else [])
    roles=[(c.get('id',''),tr('ID列'))]
    if layout=='long':roles.append((c.get('wave_column',''),tr('长表波次列')))
    for x in cs:
        for t,col in enumerate(x['columns']):roles.append((col,trf('{0} / {1} 总分', x['name'], w[t] if layout=='wide' else tr('长表'))))
        if c.get('measurement',{}).get('enabled'):
            for t,row in enumerate(x.get('items',[])):
                for j,col in enumerate(row):roles.append((col,trf('{0} / {1} 第{2}题', x['name'], w[t] if layout=='wide' else tr('长表'), j+1)))
    roles.extend((col,tr('协变量')) for col in cov)
    empty=[role for col,role in roles if not str(col).strip()]
    used={}
    for col,role in roles:
        if col:used.setdefault(col,[]).append(role)
    duplicates=[str(col)+tr('：')+tr('、').join(labels) for col,labels in used.items() if len(labels)>1]
    if empty or duplicates:raise ValueError(tr('映射需要修正：')+(tr('未选择 ')+ tr('、').join(empty)+tr('。') if empty else '')+(tr('重复使用 ')+ tr('；').join(duplicates)+tr('。总分、题项、ID和协变量不能共用列。') if duplicates else ''))
    if ri:
        if c.get('covariate_scope')!='random_intercepts':raise ValueError(tr('RI-CLPM须显式选择random_intercepts：时不变协变量仅预测随机截距'))
    elif c.get('covariate_scope','all') not in ('baseline','all'):raise ValueError(tr('协变量范围无效'))
    if c.get('estimator','MLR') not in ('ML','MLR'):raise ValueError(tr('仅支持ML或MLR'))
    if c.get('indirect',[]) and c.get('estimator','MLR')!='ML':raise ValueError(tr('bootstrap中介请显式选择ML估计'))
    if c.get('indirect',[]) and not 200<=int(c.get('bootstrap',2000))<=50000:raise ValueError(tr('bootstrap次数支持200–50000；应检查区间稳定性'))
    for p in c.get('indirect',[]):
        if len(p)!=4:raise ValueError(tr('中介路径格式错误'))
        t,a,m,b=p
        if not 0<=t<len(w)-2 or any(not 0<=i<len(cs) for i in (a,m,b)):raise ValueError(tr('中介须为连续三波的有效构念路径'))
    if c.get('equal_ar') or c.get('equal_cross'):
        if len(w)<3 or not np.allclose(np.diff(times),np.diff(times)[0]):raise ValueError(tr('本版跨波等值约束要求至少3波且等间隔'))
    return allcols

def read_source(c,base):
    p=Path(base)/c['data_file']; fmt=c.get('file_format',p.suffix.lower().lstrip('.'))
    if fmt=='xlsx':return pd.read_excel(p,sheet_name=c.get('sheet',0),dtype={c['id']:'string'})
    if fmt!='csv':raise ValueError(tr('支持CSV和.xlsx'))
    return pd.read_csv(p,dtype={c['id']:'string'},encoding='utf-8-sig')

def load(c,base):
    needed=validate(c); raw=read_source(c,base)
    extra=[d['column'] for d in c.get('demographics',[])]
    if c['id'] in extra or (c.get('layout')=='long' and c['wave_column'] in extra):raise ValueError(tr('ID和波次标识不能作为人口学变量导出'))
    if any(x not in raw for x in needed+extra):raise ValueError(tr('映射列不存在，请重新选择'))
    if raw.empty or raw[c['id']].isna().any():raise ValueError(tr('数据为空或ID缺失'))
    raw=raw.replace(c.get('missing_codes',[]),np.nan)
    if raw[c['id']].isna().any():raise ValueError(tr('ID不能是缺失编码'))
    cols={}; labels={}; items={}; w=c['waves']; long=c.get('layout')=='long'
    if long:
        wc=c['wave_column']
        if raw.duplicated([c['id'],wc]).any():raise ValueError(tr('同一ID和波次重复'))
        if raw[wc].isna().any() or not set(raw[wc].astype(str)).issubset(set(map(str,w))):raise ValueError(tr('存在未映射或缺失波次；请明确选择全部波次'))
        idx=pd.Index(raw[c['id']].unique(),name=c['id'])
        for col in c.get('covariates',[])+extra:
            if (raw.groupby(c['id'])[col].nunique(dropna=True)>1).any():raise ValueError(tr('时不变变量在同一人内变化：')+col)
        persons=raw.groupby(c['id'],sort=False).first().reindex(idx)
        def series(col,t):return raw.loc[raw[wc].astype(str)==str(w[t])].set_index(c['id'])[col].reindex(idx)
    else:
        if raw[c['id']].duplicated().any():raise ValueError(tr('宽表每个ID只能一行'))
        persons=raw.set_index(c['id']);idx=persons.index
        def series(col,t):return persons[col]
    for t in range(len(w)):
        for k,x in enumerate(c['constructs']):
            a=alias(k,t);cols[a]=series(x['columns'][0 if long else t],t);labels[a]=f"{x['name']} · {w[t]}"
            if c.get('measurement',{}).get('enabled'):
                items[a]=[]
                for j,col in enumerate(x['items'][0 if long else t]):
                    v=f'i{k+1}w{t+1}n{j+1}'
                    if len(v)>8:raise ValueError(tr('每构念最多99题'))
                    cols[v]=series(col,t);items[a].append(v);labels[v]=col
    for i,col in enumerate(c.get('covariates',[])):cols[f'v{i+1}']=persons[col];labels[f'v{i+1}']=col
    d=pd.DataFrame(cols,index=idx)
    for col in d:
        original=d[col]; numeric=pd.to_numeric(original,errors='coerce')
        if (original.notna() & numeric.isna()).any() or np.isinf(numeric).any():raise ValueError(tr('模型变量须为有限数值；分类协变量需预先编码：')+labels[col])
        if (numeric==-999999).any():raise ValueError(tr('-999999为内部缺失编码，请更改原始有效值'))
        if numeric.count()<2 or numeric.nunique()<2:raise ValueError(tr('变量无足够非缺失变异：')+labels[col])
        d[col]=numeric
    scores=[alias(k,t) for t in range(len(w)) for k in range(len(c['constructs']))]
    cov=[f'v{i+1}' for i in range(len(c.get('covariates',[])))]
    keep=d[scores].notna().any(axis=1)
    # Fixed covariates are conditioned on. Exclude explicitly; never imply FIML imputes them.
    complete=d[cov].notna().all(axis=1) if cov else pd.Series(True,index=idx)
    included=keep & complete
    summary={'input_n':len(d),'all_scores_missing_n':int((~keep).sum()),'missing_covariate_excluded_n':int((keep & ~complete).sum()),'analysis_n':int(included.sum()),'missing_score_cells':int(d.loc[included,scores].isna().sum().sum()),'labels':labels,'score_aliases':scores,'covariate_aliases':cov,'items':items}
    if included.sum()<3:raise ValueError(tr('筛选后不足3人，无法分析（能运行不代表样本量足够）'))
    selected=d.loc[included].copy()
    for col in scores+cov+[v for group in items.values() for v in group]:
        if selected[col].nunique()<2:raise ValueError(tr('筛选后变量无变异：')+labels[col])
    return selected,persons.loc[included],summary
