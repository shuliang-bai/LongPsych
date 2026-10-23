from ...i18n import tr,trf
from pathlib import Path
import numpy as np
import pandas as pd
from ...core.io import digest
from ..clpm.data import read_source
from .config import validate

def load(c,base,model_checks=True):
    needed=validate(c,model_checks=model_checks);raw=read_source(dict(c,sheet=c.get('sheet') or 0),base)
    if any(v not in raw for v in needed):raise ValueError(tr('映射列不存在：')+str([v for v in needed if v not in raw]))
    if raw.empty or raw[c['id']].isna().any():raise ValueError(tr('数据为空或ID缺失'))
    x=c['constructs'][0];waves=c['waves'];long=c['layout']=='long'
    if long:
        wc=c['wave_column'];raw[wc]=raw[wc].astype('string')
        if raw[wc].isna().any() or not set(raw[wc]).issubset(set(waves)):raise ValueError(tr('存在未映射/缺失波次，请检查编码'))
        if raw.duplicated([c['id'],wc]).any():raise ValueError(tr('同一ID×wave重复'))
        idx=pd.Index(raw[c['id']].unique(),name=c['id'])
        data={f'Y{k+1}':raw.loc[raw[wc]==w].set_index(c['id'])[x['columns'][0]].reindex(idx) for k,w in enumerate(waves)}
    else:
        if raw[c['id']].duplicated().any():raise ValueError(tr('宽表每个ID只能一行'))
        raw=raw.set_index(c['id']);idx=raw.index;data={f'Y{k+1}':raw[col] for k,col in enumerate(x['columns'])}
    d=pd.DataFrame(data,index=idx)
    for col in d:
        original=d[col];num=pd.to_numeric(original,errors='coerce')
        if (original.notna() & num.isna()).any() or np.isinf(num).any():raise ValueError(tr('总分须为有限数值：')+col)
        num=num.replace(c.get('missing_codes',[]),np.nan)
        if (num==-999999).any():raise ValueError(tr('-999999保留作内部缺失码，不能作为有效值'))
        d[col]=num
    count=d.notna().sum(axis=1);keep=count>=c['lgcm']['missing']['min_observed_waves'];d=d.loc[keep]
    if len(d)<3:raise ValueError(tr('符合纳入规则的样本少于3；无法估计'))
    for col in d:
        if d[col].count()<2 or d[col].nunique()<2:raise ValueError(tr('纳入样本中某波无足够有效变异：')+col)
    meta={'input_n':len(idx),'analysis_n':len(d),'excluded_n':int((~keep).sum()),'all_missing_n':int((count==0).sum()),'one_wave_n':int((count[keep]==1).sum()),
          'n_by_wave':[int(d[v].count()) for v in d],'aliases':list(d.columns),'times':c['times'],'time_origin':c['time_origin'],'time_unit':c['time_unit'],
          'sample_hash':digest({'ids':list(map(str,d.index)),'values':[[None if pd.isna(v) else format(float(v),'.12g') for v in row] for row in d.values]}),
          'warnings':[tr('最低有效波次只是一项纳入规则，不能保证增长信息充分；MAR需结合研究设计判断。')]}
    return d,meta
