from ...i18n import tr,trf,Texts
import re
import numpy as np

MODEL='lgcm.continuous'
FACTORS={'intercept_only':['I'],'linear':['I','S'],'quadratic':['I','S','Q']}
FORMS=Texts({'intercept_only':'截距模型','linear':'线性增长','quadratic':'二次增长'})

def candidate(form,process_id='score'):
    return {'id':form,'processes':[{'process_id':process_id,'form':form,'factor_variances':{f:{'mode':'free'} for f in FACTORS[form]}}],
            'observed_residuals':{'variance':'free_by_wave','same_wave_cross_process':'none','pairs':[]}}

def validate(c,resolved=False,model_checks=True):
    if c.get('model_id')!=MODEL:raise ValueError(tr('模型ID应为lgcm.continuous'))
    if c.get('file_format') not in ('csv','xlsx'):raise ValueError(tr('请选择CSV或XLSX文件'))
    if c.get('sample_type') not in ('empirical','simulated'):raise ValueError(tr('请声明实证或模拟数据'))
    if not np.isfinite(np.asarray(c.get('missing_codes',[]),dtype=float)).all():raise ValueError(tr('缺失编码须为有限数值'))
    waves=c['waves'];times=np.asarray(c['times'],dtype=float);cs=c['constructs']
    if not 3<=len(waves)<=8 or len(set(waves))!=len(waves):raise ValueError(tr('LGCM支持3–8个不重复波次'))
    if len(times)!=len(waves) or not np.isfinite(times).all() or not np.all(np.diff(times)>0):raise ValueError(tr('实际时间须有限、严格递增，并与波次数一致'))
    if not str(c.get('time_unit','')).strip() or not np.isfinite(float(c['time_origin'])):raise ValueError(tr('请明确时间单位和截距参考时间'))
    if len(cs)!=1:raise ValueError(tr('Sprint 1仅支持单构念；平行过程尚未开放'))
    x=cs[0]
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',x['id']) or not x['name'].strip():raise ValueError(tr('构念ID须为英文标识，名称不能为空'))
    if c.get('layout') not in ('wide','long'):raise ValueError(tr('请选择wide或long格式'))
    cols=x['columns'];needed=cols+[c['id']]+([c['wave_column']] if c['layout']=='long' else [])
    if len(cols)!=(len(waves) if c['layout']=='wide' else 1):raise ValueError(tr('宽表逐波映射；长表只映射一列总分'))
    if any(not v for v in needed) or len(set(needed))!=len(needed):raise ValueError(tr('列角色不能为空或重复'))
    if c.get('estimator') not in ('ML','MLR'):raise ValueError(tr('仅支持ML/MLR'))
    g=c['lgcm']
    if set(g)-{'candidates','covariates','grouping','measurement','missing'}:raise ValueError(tr('存在未支持的LGCM设置，不能静默忽略'))
    if g.get('covariates') or g.get('grouping') is not None or g.get('measurement',{}).get('enabled'):raise ValueError(tr('本阶段尚未开放条件、多组或题项测量模型；不会忽略这些设置'))
    for unsupported in ('individual_times','time_column','covariates','grouping','measurement'):
        if c.get(unsupported):raise ValueError(tr('不支持的顶层设置：')+unsupported+tr('；不要将其隐式转换为无条件模型'))
    missing=g['missing'];minimum=missing['min_observed_waves']
    if type(minimum)!=int or not 1<=minimum<=len(waves):raise ValueError(tr('最低有效波次必须是1至总波次数的整数'))
    if missing.get('score_strategy')!='likelihood':raise ValueError(tr('当前仅支持似然处理总分缺失'))
    if not model_checks:return needed
    candidates=g['candidates']
    if not candidates or (resolved and len(candidates)!=1):raise ValueError(tr('候选不能为空；每个子运行必须只有一个候选'))
    if len({v['id'] for v in candidates})!=len(candidates):raise ValueError(tr('候选ID重复'))
    for v in candidates:
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*',v['id']):raise ValueError(tr('候选ID须为安全英文文件夹名'))
        if len(v['processes'])!=1 or v['processes'][0]['process_id']!=x['id']:raise ValueError(tr('候选过程与构念不一致'))
        p=v['processes'][0];form=p['form']
        if set(p)-{'process_id','form','factor_variances'}:raise ValueError(tr('存在未支持的过程设置'))
        if form not in FACTORS:raise ValueError(tr('不支持的增长形式'))
        if form=='quadratic' and len(waves)<4:raise ValueError(tr('二次增长至少4波，且还须检查具体规格的可识别性'))
        if set(p['factor_variances'])!=set(FACTORS[form]):raise ValueError(tr('每个增长因子的方差设置必须明确，不能多设或漏设'))
        for f,setting in p['factor_variances'].items():
            if setting.get('mode') not in ('free','fixed'):raise ValueError(tr('方差选择free或fixed'))
            if setting['mode']=='fixed' and (not np.isfinite(float(setting['value'])) or float(setting['value'])<0):raise ValueError(tr('固定方差必须为有限非负值'))
        r=v['observed_residuals']
        if r.get('variance') not in ('free_by_wave','equal_across_wave') or r.get('same_wave_cross_process')!='none' or r.get('pairs'):raise ValueError(tr('单过程仅支持各波独立残差，可选残差方差跨波相等'))
        from .identification import assess
        check=assess(c,v)
        if not check['full_rank']:raise ValueError(tr('当前规格矩映射秩不足；请增加波次或基于理论明确设置残差/增长方差限制。软件不会自动加约束。')+str(check))
    return needed
