"""Descriptive quality checks, separate from model eligibility and inference."""
from ...i18n import tr,trf
import numpy as np
import pandas as pd
from ..clpm.data import read_source

def assess(c,d,meta,base):
    settings=c.get('quality_settings',{});lo=settings.get('scale_min');hi=settings.get('scale_max')
    if (lo is None)!=(hi is None) or (lo is not None and (not np.isfinite([lo,hi]).all() or lo>=hi)):raise ValueError(tr('量表理论范围须同时填最小/最大值，且最小值小于最大值'))
    rows=[];n=len(d)
    for k,col in enumerate(d):
        x=d[col].dropna();missing=n-len(x);outside=int(((x<lo)|(x>hi)).sum()) if lo is not None else None
        rows.append({tr('波次'):c['waves'][k],tr('有效人数'):len(x),tr('缺失人数'):missing,tr('缺失率(%)'):round(missing/n*100,2),tr('均值'):round(x.mean(),3),tr('标准差'):round(x.std(),3),tr('最小值'):x.min(),tr('最大值'):x.max(),tr('偏度'):round(x.skew(),3),tr('超额峰度'):round(x.kurt(),3),tr('超出理论范围'):outside if outside is not None else tr('未设置范围'),tr('最低分比例(%)'):round((x==lo).mean()*100,2) if lo is not None else tr('未设置范围'),tr('最高分比例(%)'):round((x==hi).mean()*100,2) if hi is not None else tr('未设置范围'),tr('处理建议'):tr('核对计分/录入及缺失码；不自动删除') if outside else (tr('检查缺失原因及各波样本构成') if missing else tr('本波无缺失；仍需核对计分'))})
    presence=d.notna();counts=presence.sum(axis=1)
    patterns=pd.DataFrame([{tr('有效波次数'):k,tr('人数'):int((counts==k).sum()),tr('占纳入样本(%)'):round((counts==k).mean()*100,2)} for k in range(1,len(d.columns)+1)])
    stability=[]
    for a in range(len(d.columns)):
        for b in range(a+1,len(d.columns)):
            pair=d.iloc[:,[a,b]].dropna();r=pair.iloc[:,0].corr(pair.iloc[:,1]) if len(pair)>=3 and pair.nunique().min()>1 else np.nan
            stability.append({tr('波次对'):c['waves'][a]+' → '+c['waves'][b],tr('配对有效人数'):len(pair),tr('Pearson相关'):round(r,3) if pd.notna(r) else tr('不可计算'),tr('含义'):tr('总分跨波关联；不是内部一致性或测量等值性证据')})
    reliability=[];items=settings.get('item_columns',[])
    raw=None
    if any(items):raw=read_source(dict(c,sheet=c.get('sheet') or 0),base)
    for k,w in enumerate(c['waves']):
        cols=items[k] if k<len(items) else []
        row={tr('波次'):w,tr('题项数'):len(cols),tr('完整作答人数'):'—','Cronbach α':tr('未提供题项'),tr('状态'):tr('只有总分，不能计算内部一致性'),tr('建议'):tr('若有题项，逐波选择列并确认反向计分；等值性仍需独立CFA')}
        if cols:
            if len(cols)<2 or len(set(cols))!=len(cols) or any(v not in raw for v in cols):raise ValueError(w+tr('至少选择2个不同且存在的题项列'))
            if c['id'] in cols or c.get('wave_column') in cols:raise ValueError(tr('ID和波次列不能作为题项'))
            part=raw[raw[c['id']].isin(d.index)]
            if c['layout']=='long':part=part[part[c['wave_column']].astype(str)==w]
            original=part[cols];numeric=original.apply(pd.to_numeric,errors='coerce')
            if (original.notna() & numeric.isna()).any().any() or np.isinf(numeric.to_numpy(dtype=float)).any():raise ValueError(w+tr('题项须为有限数值；先完成反向计分'))
            complete=numeric.replace(c.get('missing_codes',[]),np.nan).dropna();row[tr('完整作答人数')]=len(complete);row['Cronbach α']=tr('不可计算')
            if len(complete)<3 or complete.nunique().min()<2 or complete.sum(axis=1).var()<=0:row.update(状态=tr('完整人数不足或题项/总分无变异'),建议=tr('检查缺失、常量题、计分；不自动填补'))
            else:
                alpha=len(cols)/(len(cols)-1)*(1-complete.var().sum()/complete.sum(axis=1).var());row.update({'Cronbach α':round(alpha,3),tr('状态'):tr('已计算（完整个案法）'),tr('建议'):tr('检查反向题和题间方向；负α不能当作可靠量表') if alpha<0 else tr('结合题项结构解释；α不证明单维性或纵向等值性')})
        reliability.append(row)
    notes=trf('分析样本 {0} 人；排除 {1} 人；仅一波有效 {2} 人。所有下表基于纳入样本，缺失率分母为 {3}。\n理论范围用于核对计分；超出范围仅标记，不自动删除。偏度/峰度与端点比例供检查，不以单一阈值宣布模型适用。', meta['analysis_n'], meta['excluded_n'], meta['one_wave_n'], n)
    return {'wave':pd.DataFrame(rows),'patterns':patterns,'stability':pd.DataFrame(stability),'reliability':pd.DataFrame(reliability),'notes':notes}
