"""Continuous diary data, complete-case common sample and explicit level checks."""
from ...i18n import tr,trf
from pathlib import Path
import numpy as np
import pandas as pd
MODEL='mlm.diary.continuous'

def validate(c):
    if c.get('mode') not in ('regression','random_slope','mediation'):raise ValueError(tr('请选择多层回归、随机斜率或1-1-1中介'))
    if c.get('estimator','MLR') not in ('ML','MLR'):raise ValueError(tr('估计量只支持 ML / MLR'))
    cols=[c.get(k,'') for k in ('id','time','x','y')]+([c.get('m','')] if c['mode']=='mediation' else [])+c.get('covariates',[])
    if any(not x for x in cols) or len(set(cols))!=len(cols):raise ValueError(tr('ID、时间、X、M、Y和协变量须分别映射非空且不重复的列'))
    if len(c.get('covariates',[]))>8:raise ValueError(tr('最多8个被试层面数值协变量'))
    if c.get('sample_type') not in ('REAL DATA','SIMULATED DATA'):raise ValueError(tr('请声明真实/模拟数据'))
    return cols

def read(c,base):
    p=Path(base)/c['data_file']
    d=pd.read_excel(p,sheet_name=c.get('sheet',0),dtype={c['id']:'string'}) if p.suffix.lower()=='.xlsx' else pd.read_csv(p,dtype={c['id']:'string'})
    return d.dropna(how='all').dropna(axis=1,how='all')

def load(c,base):
    cols=validate(c);raw=read(c,base)
    absent=[x for x in cols if x not in raw]
    if absent:raise ValueError(tr('缺少映射列：')+', '.join(absent))
    d=raw[cols].copy();d=d.replace(c.get('missing_codes',[]),np.nan)
    if d[c['id']].isna().any() or d[c['id']].str.strip().eq('').any():raise ValueError(tr('ID缺失，不能确定聚类'))
    numeric=[x for x in cols if x!=c['id']]
    for col in numeric:
        values=pd.to_numeric(d[col],errors='coerce')
        invalid=d[col].notna() & (values.isna() | ~np.isfinite(values))
        if invalid.any():raise ValueError(trf('{0} 存在非数值/无穷值；Excel行：', col)+','.join(str(i+2) for i in d.index[invalid][:8]))
        d[col]=values
    if d[c['time']].isna().any():raise ValueError(tr('时间序号缺失，请核对'))
    duplicate=d.duplicated([c['id'],c['time']],keep=False)
    if duplicate.any():raise ValueError(tr('同一ID和时间重复；Excel行：')+','.join(str(i+2) for i in d.index[duplicate][:12])+tr('。请核对原记录，不自动去重。'))
    for col in c.get('covariates',[]):
        bad=d.groupby(c['id'])[col].nunique(dropna=True)>1
        if bad.any():raise ValueError(trf('被试层面协变量 {0} 在 {1} 人内不一致，请核对；不自动取第一条', col, int(bad.sum())))
    quality=pd.DataFrame([{tr('变量'):col,tr('记录数'):len(d),tr('缺失数'):int(d[col].isna().sum())} for col in cols])
    d=d.dropna().copy();before=len(d)
    counts=d.groupby(c['id']).size();d=d[d[c['id']].isin(counts[counts>=2].index)].copy()
    if d[c['id']].nunique()<3:raise ValueError(tr('完整记录后至少需要3个被试且每人至少2次；这只是计算门槛，不代表功效足够'))
    d=d.sort_values([c['id'],c['time']]);groups=d.groupby(c['id']);people=groups.first()
    for col in [c['x'],c['y']]+([c['m']] if c['mode']=='mediation' else []):
        if float(groups[col].var().fillna(0).mean())<=1e-12:raise ValueError(col+tr('没有个体内变异，不适合当前个体内模型'))
        if float(groups[col].mean().var())<=1e-12:raise ValueError(col+tr('没有可用的个体间变异'))
    aliases={'sid':tr('匿名聚类编号'),'tt':tr('个体内中心化时间'),'xx':c['x'],'yy':c['y'],'xw':c['x']+tr('（个体内偏离）'),'xb':c['x']+tr('（个体平均）')}
    out=pd.DataFrame(index=d.index);out['sid']=pd.factorize(d[c['id']],sort=True)[0]+1
    out['tt']=d[c['time']]-groups[c['time']].transform('mean');out['xx']=d[c['x']];out['yy']=d[c['y']]
    out['xw']=d[c['x']]-groups[c['x']].transform('mean');out['xb']=groups[c['x']].transform('mean')-groups[c['x']].mean().mean()
    if c['mode']=='mediation':out['mm']=d[c['m']];aliases['mm']=c['m']
    for i,col in enumerate(c.get('covariates',[]),1):
        if people[col].nunique()<2:raise ValueError(col+tr('没有被试间变异'))
        out[f'z{i}']=d[col]-people[col].mean();aliases[f'z{i}']=col
    # Detect rank deficiency before handing singular design matrices to Mplus.
    controls=[f'z{i}' for i in range(1,len(c.get('covariates',[]))+1)]
    between=out.groupby('sid').first()[['xb']+controls].to_numpy();within=out[['xw']+(['tt'] if c.get('time_trend',True) else [])].to_numpy()
    if np.linalg.matrix_rank(np.c_[np.ones(len(between)),between])<between.shape[1]+1:raise ValueError(tr('个体间预测变量完全共线，请调整协变量'))
    if np.linalg.matrix_rank(within)<within.shape[1]:raise ValueError(tr('个体内X与时间项无变异或完全共线'))
    n=groups.size();warnings=[]
    if len(n)<30:warnings.append(tr('被试数少于30，请特别评估估计稳定性和研究功效；不是自动排除规则。'))
    metadata={'input_rows':len(raw),'analysis_rows':len(out),'persons':len(n),'excluded_missing_rows':len(raw)-before,'excluded_singleton_rows':before-len(out),'min_observations':int(n.min()),'max_observations':int(n.max()),'aliases':aliases,'names':list(out.columns),'warnings':warnings}
    return out,metadata,quality
