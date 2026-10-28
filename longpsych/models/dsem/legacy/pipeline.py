"""DSEM template v0.1. Python prepares/reports; licensed Mplus estimates."""
from ....i18n import tr,trf
from pathlib import Path
import argparse, hashlib, json, re, subprocess, sys, platform
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from ....runtime import popen_options
from ....core.mplus import output_warnings
ROOT = Path(__file__).resolve().parent


def covariance_mode(c):
    """'free' estimates all between-level covariances of random intercepts and slopes; 'zero' fixes them at 0 (runs made before 0.5.0 used 'zero')."""
    return c['estimation'].get('random_effect_covariance','zero')

def covariance_text(c):
    if covariance_mode(c)=='free':return tr('个体间层面的随机截距与四条随机斜率之间的协方差全部自由估计（McNeish与Hamaker, 2020的默认设定）；残差方差不设为随机。')
    return tr('本版将随机斜率相互之间及其与随机截距的协方差固定为零；残差方差不设为随机。这些是简化约束，必须评估其适用性。')

def covariance_note(c):
    if covariance_mode(c)=='free':return tr('随机效应协方差设定：随机截距与随机斜率之间的协方差全部自由估计。')
    return tr('随机效应协方差设定：随机截距与随机斜率之间的协方差全部固定为零（简化模型）。这一约束可能改变交叉滞后结论，报告前应与协方差自由估计的模型比较。')

def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def read_config(path):
    path = Path(path).resolve()
    c = json.loads(path.read_text(encoding='utf-8'))
    return c, path.parent

def load_data(c, base):
    dtypes={c['id']:str, **{z['column']:str for z in c['demographics'] if z['type']=='categorical'}}
    d = pd.read_csv(base / c['data_file'], na_values=c['missing_codes'], dtype=dtypes)
    cols = [c['id'], c['time'], c['x']['column'], c['y']['column']]
    for col in cols + [z['column'] for z in c['demographics']]:
        if col not in d: raise ValueError(f'Missing column: {col}')
    if len(set(cols)) != 4: raise ValueError('ID, time, X and Y must be different columns')
    if d[cols[:2]].isna().any().any(): raise ValueError('ID/time cannot be missing')
    if d.duplicated(cols[:2]).any(): raise ValueError('Duplicate ID-time rows; resolve before analysis')
    for col in cols[1:]:
        d[col] = pd.to_numeric(d[col], errors='raise')
        if np.isinf(d[col]).any(): raise ValueError(f'Infinite value: {col}')
    t = d[c['time']]
    if not np.allclose(t, np.round(t)): raise ValueError('Time must be integer scheduled slots')
    if not t.between(1, c['planned_slots']).all(): raise ValueError('Time outside planned window')
    for z in [c['x'],c['y']]:
        if 'range' in z and z['range'] is not None:
            v=d[z['column']].dropna()
            if not v.between(*z['range']).all(): raise ValueError(f'Out of range: {z["column"]}')
        if (d[z['column']].dropna()==-999999).any(): raise ValueError('Reserved missing sentinel occurs in data')
    for z in c['demographics']:
        if (d.groupby(c['id'])[z['column']].nunique(dropna=True)>1).any():
            raise ValueError(f'Demographic must be constant within person: {z["column"]}')
    return d.sort_values(cols[:2]).reset_index(drop=True)

def prepare(c, base, out):
    d=load_data(c,base); idc=c['id']; tc=c['time']; xc=c['x']['column']; yc=c['y']['column']
    ids=sorted(d[idc].unique()); mapping={v:i+1 for i,v in enumerate(ids)}
    rows=[]
    for sid,g in d.groupby(idc):
        pairs=g.set_index(tc)[[xc,yc]].reindex(range(1,c['planned_slots']+1))
        valid=pairs.notna().all(axis=1)
        n_pair=int((valid & valid.shift(1,fill_value=False)).sum())
        nx=int(g[xc].count()); ny=int(g[yc].count())
        if min(nx,ny)<2: raise ValueError(f'ID {sid}: <2 observations in a variable; review eligibility explicitly')
        rows.append({'id':sid,'scheduled':c['planned_slots'],'rows_present':len(g),'x_observed':nx,
          'y_observed':ny,'complete_slots':int(valid.sum()),'complete_adjacent_pairs':n_pair,
          'x_within_sd':g[xc].std(),'y_within_sd':g[yc].std()})
    q=pd.DataFrame(rows); q.to_csv(out/'person_quality.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame({'original_id':ids,'sid':[mapping[i] for i in ids]}).to_csv(out/'id_mapping_PRIVATE.csv',index=False)
    model=d[[tc,xc,yc]].copy(); model.columns=['slot','x','y']
    model.insert(0,'sid',d[idc].map(mapping))
    model.fillna(-999999).to_csv(out/'model.dat',index=False,header=False,sep=' ',float_format='%.8g')
    demo=[]; prose=[]
    for z in c['demographics']:
        v=d.groupby(idc)[z['column']].first().reindex(ids); n=int(v.notna().sum()); miss=len(ids)-n
        if z['type']=='continuous':
            v=pd.to_numeric(v,errors='raise'); mean=v.mean(); sd=v.std()
            demo.append({'variable':z['label'],'level':'','n_valid':n,'n_missing':miss,'value':f'{mean:.2f} ({sd:.2f})','denominator':n})
            prose.append(trf('{0}有效人数为{1}，均值为{2:.2f}，标准差为{3:.2f}，缺失{4}人', z["label"], n, mean, sd, miss))
        elif z['type']=='categorical':
            for val,count in v.dropna().astype(str).value_counts().sort_index().items():
                label=z.get('labels',{}).get(val,val)
                demo.append({'variable':z['label'],'level':label,'n_valid':n,'n_missing':miss,'value':f'{count} ({count/n*100:.1f}%)','denominator':n})
                prose.append(trf('{0}中“{1}”：{2}人，占该变量非缺失人数的{3:.1f}%', z["label"], label, count, count/n*100))
        else: raise ValueError('Unknown demographic type')
    pd.DataFrame(demo,columns=['variable','level','n_valid','n_missing','value','denominator']).to_csv(out/'table1_demographics.csv',index=False,encoding='utf-8-sig')
    scheduled=len(ids)*c['planned_slots']; ncomplete=int(q.complete_slots.sum())
    summary={'sample_type':c['sample_type'],'participants':len(ids),'rows_present':len(d),'scheduled_slots':scheduled,
       'complete_slots':ncomplete,'complete_rate':ncomplete/scheduled,
       'x_observed':int(q.x_observed.sum()),'y_observed':int(q.y_observed.sum()),
       'complete_adjacent_pairs':int(q.complete_adjacent_pairs.sum()),
       'min_complete_per_person':int(q.complete_slots.min()),'median_complete_per_person':float(q.complete_slots.median()),
       'max_complete_per_person':int(q.complete_slots.max()),
       'zero_variance_ids':q.loc[(q.x_within_sd==0)|(q.y_within_sd==0),'id'].tolist(),
       'short_series_ids':q.loc[q.complete_slots<20,'id'].tolist(),
       'note':'No automatic participant exclusions. N counts IDs in the input, not all recruited participants.'}
    dump(out/'quality_summary.json',summary)
    (out/'participants_zh.md').write_text(trf('{0}：输入数据包含{1}名参与者，计划共{2}个人次，双变量完整记录为{3}个人次（{4:.1f}%）。每人完整记录中位数为{5:.1f}次，范围{6}—{7}次。\n\n', c["sample_type"], len(ids), scheduled, ncomplete, 100*ncomplete/scheduled, q.complete_slots.median(), q.complete_slots.min(), q.complete_slots.max())+ tr('；').join(prose)+tr('。\n\n招募方式、年龄范围标准、排除流程和伦理信息须根据真实研究补充；本段不能替代招募记录。'),encoding='utf-8')
    desc=[]
    for col,name in [(xc,c['x']['label']),(yc,c['y']['label'])]:
        means=d.groupby(idc)[col].mean(); v=d[col]
        desc.append({'variable':name,'observation_n':v.count(),'pooled_mean':v.mean(),'pooled_sd':v.std(),
          'person_mean_mean':means.mean(),'person_mean_sd':means.std(),
          'mean_person_within_sd':d.groupby(idc)[col].std().mean()})
    pd.DataFrame(desc).to_csv(out/'table2_descriptives.csv',index=False,encoding='utf-8-sig')
    fig,ax=plt.subplots(figsize=(6,4)); ax.hist(q.complete_slots,bins=12,color='#2f718e',edgecolor='white')
    ax.set(xlabel='Complete scheduled slots per person',ylabel='Participants',title=c['sample_type'])
    fig.tight_layout(); fig.savefig(out/'figure1_completion.png',dpi=220); plt.close(fig)
    fig,axs=plt.subplots(2,1,figsize=(8,6),sharex=True)
    for ax,col,label in zip(axs,[xc,yc],['X','Y']):
        for sid in ids[:min(6,len(ids))]:
            g=d[d[idc]==sid].set_index(tc)[col].reindex(range(1,c['planned_slots']+1))
            ax.plot(g.index,g.values,alpha=.65,lw=1,label=f'ID {mapping[sid]}')
        ax.set_ylabel(label)
    axs[0].legend(ncol=3,fontsize=8,loc='upper right')
    axs[0].set_title(c['sample_type']+' | first 6 IDs (illustration only)'); axs[-1].set_xlabel('Scheduled slot')
    fig.tight_layout(); fig.savefig(out/'figure2_series.png',dpi=220); plt.close(fig)
    free=covariance_mode(c)=='free'
    between=' x y ax ay xy yx WITH x y ax ay xy yx;\n' if free else ''' x WITH y;
 x WITH ax@0 ay@0 xy@0 yx@0;
 y WITH ax@0 ay@0 xy@0 yx@0;
 ax WITH ay@0 xy@0 yx@0;
 ay WITH xy@0 yx@0;
 xy WITH yx@0;
'''
    inp=f'''TITLE: Bivariate continuous DSEM VAR(1) template v0.1;
DATA: FILE = model.dat;
VARIABLE:
 NAMES = sid slot x y;
 USEVARIABLES = x y;
 MISSING = ALL (-999999);
 CLUSTER = sid;
 LAGGED = x(1) y(1);
 TINTERVAL = slot(1);
ANALYSIS:
 TYPE = TWOLEVEL RANDOM;
 ESTIMATOR = BAYES;
 CHAINS = {c['estimation']['chains']};
 PROCESSORS = 2;
 BITERATIONS = ({c['estimation']['min_iterations']});
 BCONVERGENCE = 0.01;
 BSEED = {c['estimation']['seed']};
MODEL:
 %WITHIN%
 ax | x ON x&1;
 ay | y ON y&1;
 xy | y ON x&1;
 yx | x ON y&1;
 x WITH y;
 %BETWEEN%
 [x y ax ay xy yx];
 x y ax ay xy yx;
{between}OUTPUT: TECH1 TECH8 CINTERVAL;
PLOT: TYPE = PLOT2;
'''
    (out/'model.inp').write_text(inp,encoding='ascii')
    method=trf('# 方法草稿（准备阶段；估计完成后需结合实际日志修订）\n采用双变量两层动态结构方程模型，研究{0}（X）和{1}（Y）在个体内的时序联系。模型将个体间稳定差异与个体内波动分离，包含两条一阶自回归及两条交叉滞后路径。时间单位为{2}，一阶滞后对应一个计划测量间隔。模型同时估计两变量的个体间均值协方差和个体内同期残差协方差。\n\n四条滞后斜率允许在个体间变化。{7}未加入人口学协变量、班级层级、时间趋势、中介或调节。连续型得分以原始单位输入，报告非标准化参数，不用手工个体均值中心化代替模型内分解。\n\n拟使用 Mplus 贝叶斯估计，{3}条链，BITERATIONS 最小迭代参数为{4}，随机种子{5}，BCONVERGENCE=0.01。该设置不等于实际迭代次数或收敛证明。使用软件默认先验；正式报告必须依据实际版本说明各参数先验，并开展必要的先验敏感性与迭代加倍检查。缺失保留为缺失，未用均值插补；推断仍依赖适用的缺失机制假设。需报告实际软件版本、迭代次数、链诊断和模型检验。\n\n每人采用共同的1至{6}计划时间网格，缺失时点不压缩。人口学指标按唯一被试汇总，分类百分比分母为该变量非缺失人数。重复记录的汇总标准差、个体均值的标准差和个体内标准差分别报告。\n', c['x']['label'], c['y']['label'], c['time_unit'], c['estimation']['chains'], c['estimation']['min_iterations'], c['estimation']['seed'], c['planned_slots'], covariance_text(c))
    (out/'methods_zh.md').write_text(method,encoding='utf-8')
    notes=trf('# 表注与图注\n表1 人口学特征。连续变量表示为均值（标准差），分类变量表示为人数（百分比）；按唯一参与者计数。百分比分母为该人口学变量非缺失人数，并列出缺失人数。本表仅描述输入样本，不自动代表全部招募样本。\n\n表2 描述统计。pooled 指全部非缺失观测的汇总；person_mean 指先计算每人均值，再跨人汇总；mean_person_within_sd 指各人内部标准差的算术均值。这些描述量不等同于模型估计的层内/层间方差或ICC。\n\n图1 完整测量次数分布。完整指同一计划时点X与Y均非缺失；计划次数为每人{0}次。\n\n图2 个体时间序列示例。X为{1}，Y为{2}。仅展示按ID排序的前6人，非代表性抽样；缺失位置断线，横轴为计划测量时点。用于检查趋势和波动，不作为总体效应证据。\n\n估计完成后的表3和图3：群体平均自回归及交叉滞后效应。点为Mplus报告的后验点估计，线为95%等尾可信区间，参数为非标准化尺度；区间包含零不能表述为证明无效应。图表不直接表示个体效应或因果关系。\n', c['planned_slots'], c['x']['label'], c['y']['label'])
    (out/'captions_zh.md').write_text(notes,encoding='utf-8')
    dump(out/'run_manifest.json',{'template_version':'0.1.0','data_sha256':hashlib.sha256((base/c['data_file']).read_bytes()).hexdigest(),
      'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'config':c,'python':sys.version,'platform':platform.platform(),'numpy':np.__version__,'pandas':pd.__version__,'matplotlib':matplotlib.__version__})
    return summary

def parse_mplus(path):
    text=path.read_text(encoding='utf-8',errors='replace')
    if 'THE MODEL ESTIMATION TERMINATED NORMALLY' not in text:
        raise ValueError('No normal termination marker; refusing automated result interpretation')
    match=re.search(r'^\s*MODEL RESULTS\s*$',text,re.M)
    if not match: raise ValueError('MODEL RESULTS missing')
    segment=text[match.end():]
    segment=re.split(r'^\s*(?:STANDARDIZED MODEL RESULTS|QUALITY OF NUMERICAL RESULTS|CONFIDENCE INTERVALS|TECHNICAL \d+ OUTPUT|R-SQUARE)\s*$',segment,flags=re.M)[0]
    if 'Lower 2.5%' not in segment or 'Upper 2.5%' not in segment:
        raise ValueError('Unsupported interval format: expected Mplus Bayesian 95% MODEL RESULTS')
    result=[]; between=False; means=False
    num=r'[-+]?(?:\d+\.?\d*|\.\d+)(?:[EeDd][-+]?\d+)?'
    for line in segment.splitlines():
        s=line.strip()
        if s=='Between Level': between=True; means=False; continue
        if s=='Within Level': between=False; means=False; continue
        if s in ('Means','Intercepts'): means=True; continue
        m=re.fullmatch(r'(AX|AY|XY|YX)\s+('+num+r')\s+('+num+r')\s+('+num+r')\s+('+num+r')\s+('+num+r')\s*\*?',s)
        if between and means and m:
            vals=[float(v.replace('D','E').replace('d','e')) for v in m.groups()[1:]]
            est,sd,p,lo,hi=vals
            if not all(np.isfinite(vals)) or sd<0 or not 0<=p<=1 or not lo<=est<=hi:
                raise ValueError('Invalid parameter row')
            result.append(dict(parameter=m.group(1),estimate=est,posterior_sd=sd,one_tailed_p=p,lower95=lo,upper95=hi))
        elif s and re.fullmatch(r'[A-Za-z][A-Za-z0-9 _&.]*',s) and s not in ('Means','Intercepts'):
            means=False
    p=pd.DataFrame(result)
    if len(p)!=4 or set(p.parameter)!=set(['AX','AY','XY','YX']):
        raise ValueError('Expected four unique random-slope means. Do not guess: inspect original .out')
    return p,text

def report(c,out):
    p,text=parse_mplus(out/'model.out')
    labels={'AX':trf('{0}的自回归', c["x"]["label"]),'AY':trf('{0}的自回归', c["y"]["label"]),
      'XY':f'{c["x"]["label"]}→{c["y"]["label"]}','YX':f'{c["y"]["label"]}→{c["x"]["label"]}'}
    p['path']=p.parameter.map(labels); p.to_csv(out/'table3_lag_effects.csv',index=False,encoding='utf-8-sig')
    required=['trace_plots','psr','longer_run','priors','time_structure','stationarity','missingness','model_fit']
    reviewpath=out/'review.json'
    if not reviewpath.exists(): dump(reviewpath,{k:False for k in required})
    review=json.loads(reviewpath.read_text()); approved=all(review.get(k) is True for k in required)
    status=tr('诊断经使用者核查后的结果草稿') if approved else tr('未经完整诊断核查的初步结果，不能作为论文定稿')
    lines=[f'# {status}',trf('数据类型：{0}。正常终止不等于模型可靠；review.json仅记录人工核查，程序不代替诊断。', c["sample_type"])]
    for _,r in p.iterrows():
        finding=tr('95%可信区间包含零，当前估计仍存在方向不确定性') if r.lower95<=0<=r.upper95 else trf('95%可信区间位于零的{0}侧', tr("正") if r.lower95>0 else tr("负"))
        lines.append(trf('{0}的群体平均非标准化系数为{1:.3f}，95%等尾可信区间为[{2:.3f}, {3:.3f}]；{4}。', r.path, r.estimate, r.lower95, r.upper95, finding))
    lines.append(tr('交叉滞后系数表示控制前一时点两变量后、相对个体通常水平的预测联系；不能直接解释为因果或所有人的共同效应。随机效应方差及其他参数仍需从原始输出核查，本表仅展示四条平均滞后路径。'))
    lines.append(covariance_note(c))
    warnings=output_warnings(text)
    if warnings:lines.append(tr('Mplus输出警告（须逐条核查后再报告结果）：')+'\n'+'\n'.join('- '+w for w in warnings))
    (out/'results_zh.md').write_text('\n\n'.join(lines),encoding='utf-8')
    fig,ax=plt.subplots(figsize=(7,4)); ypos=np.arange(4)
    ax.errorbar(p.estimate,ypos,xerr=np.vstack([p.estimate-p.lower95,p.upper95-p.estimate]),fmt='o',color='#2f718e',capsize=4)
    ax.axvline(0,color='grey',ls='--',lw=1); ax.set_yticks(ypos,p.parameter)
    ax.set_xlabel('Unstandardized estimate and 95% equal-tail credible interval'); ax.set_title(c['sample_type']+' | '+('Reviewed draft' if approved else 'PRELIMINARY'))
    fig.tight_layout(); fig.savefig(out/'figure3_lag_effects.png',dpi=220); plt.close(fig)
    dump(out/'estimation_status.json',{'normal_termination':True,'review_complete':approved,'warning_lines':warnings,'review':review})
    sections=['participants_zh.md','methods_zh.md','results_zh.md','captions_zh.md']
    (out/'report_zh.md').write_text('\n\n---\n\n'.join((out/x).read_text(encoding='utf-8') for x in sections),encoding='utf-8')

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('stage',choices=['prepare','fit','report','all']); ap.add_argument('--config',default=str(ROOT/'config.json')); a=ap.parse_args()
    c,base=read_config(a.config); out=base/c['output_dir']; out.mkdir(parents=True,exist_ok=True)
    if a.stage in ['prepare','all','fit']:
        if (out/'model.out').exists(): raise ValueError('Existing model.out: use a new output_dir for a new run to avoid stale results')
        prepare(c,base,out)
    if a.stage in ['fit','all']:
        executable=c.get('mplus_executable')
        if not executable: raise ValueError('Preparation complete. Set mplus_executable to a licensed Mplus executable, or run model.inp manually.')
        subprocess.run([executable,'model.inp'],cwd=out,check=True,**popen_options())
    if a.stage in ['report','all']:
        manifest=json.loads((out/'run_manifest.json').read_text(encoding='utf-8'))
        if manifest['config']!=c or manifest['data_sha256']!=hashlib.sha256((base/c['data_file']).read_bytes()).hexdigest():
            raise ValueError('Config/data changed since prepare; create a new run')
        report(c,out)
    print(f'Completed {a.stage}: {out}')

if __name__=='__main__': main()
