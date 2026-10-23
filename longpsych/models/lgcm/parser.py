"""Section-aware Mplus growth parser. Unavailable fields are never zero-filled."""
from ...i18n import tr,trf
from pathlib import Path
import re
import numpy as np
from ...core.io import sha256
from ...core.mplus import output_warnings,is_serious
from ..clpm.parser import NUM,fit

def value(token,field,standardized=False):
    if not re.fullmatch(NUM,token):return None
    v=float(token.upper().replace('D','E'))
    # Mplus prints 999 for quantities it cannot compute (e.g. standardized values when a variance is negative).
    if not np.isfinite(v) or (field=='p' and not 0<=v<=1) or (field=='se' and (v<0 or v==999)) or (field=='z' and abs(v)==999) or (standardized and v==999):return None
    return v

def parse(path):
    path=Path(path);text=path.read_text(encoding='utf-8',errors='replace');h=sha256(path)
    if 'THE MODEL ESTIMATION TERMINATED NORMALLY' not in text or '*** ERROR' in text:raise ValueError(tr('Mplus未正常终止或包含错误，请查看原始输出'))
    if re.search(r'^\s*(?:Group\s+\w+|Number of groups\s+[2-9])',text,re.M|re.I):raise ValueError(tr('Sprint 1不解析多组输出，不能按单组报告'))
    rows={};active=False;std=None;ci=False;section=None;lhs=None
    headers={'MODEL RESULTS':(False,'unstandardized'),'STANDARDIZED MODEL RESULTS':(False,None),'CONFIDENCE INTERVALS OF MODEL RESULTS':(True,'unstandardized'),'CONFIDENCE INTERVALS OF STANDARDIZED MODEL RESULTS':(True,None)}
    blocks={'Means','Intercepts','Variances','Residual Variances'}
    for lineno,line in enumerate(text.splitlines(),1):
        s=line.strip()
        if s in headers:ci,std=headers[s];active=True;section=None;lhs=None;continue
        if not active:continue
        if s.endswith('Standardization'):std=s.split()[0];section=None;lhs=None;continue
        if s in blocks:section=s;lhs=None;continue
        m=re.fullmatch(r'(\w+)\s+(BY|ON|WITH)',s)
        if m:lhs,section=m.groups();continue
        if s.startswith(('TECHNICAL ','QUALITY OF NUMERICAL','R-SQUARE','SAMPLE STATISTICS','RESIDUAL OUTPUT','PLOT INFORMATION','DIAGRAM INFORMATION','SAVEDATA INFORMATION')):active=False;continue
        m=re.fullmatch(r'([A-Za-z]\w*)\s+(.+)',s)
        if m and section and std:
            tokens=m[2].split()
            if len(tokens)==(7 if ci else 4) and all(re.fullmatch(NUM,v) or set(v)=={'*'} for v in tokens):
                left=lhs or m[1];right=m[1] if lhs else '';key=(std,section,left,right)
                row=rows.setdefault(key,{'group_id':'single','section':section,'lhs':left,'rhs':right,'standardization':std,'output_hash':h})
                if ci:
                    if 'ci_source_line' in row:raise ValueError(tr('输出出现重复CI参数区段，拒绝覆盖'))
                    row.update(ci_lower=value(tokens[1],'ci',std!='unstandardized'),ci_upper=value(tokens[5],'ci',std!='unstandardized'),ci_source_line=lineno,ci_raw_tokens=tokens,ci_type='Mplus 95% interval')
                else:
                    if 'source_line' in row:raise ValueError(tr('输出出现重复参数区段，拒绝覆盖'))
                    row.update(dict(zip(('estimate','se','z','p'),[value(v,k,std!='unstandardized') for v,k in zip(tokens,('estimate','se','z','p'))])))
                    row.update(source_line=lineno,raw_tokens=tokens)
                continue
        if s and not s.startswith(('Estimate','Two-Tailed','Lower','Upper')):section=None;lhs=None
    def get(pattern):
        m=re.search(pattern,text,re.M|re.I);return value(m[1],'estimate') if m else None
    f=fit(text);f.update(AIC=get(r'^\s*Akaike \(AIC\)\s+('+NUM+')'),BIC=get(r'^\s*Bayesian \(BIC\)\s+('+NUM+')'),
        LL=get(r'^\s*H0 Value\s+('+NUM+')'),n_parameters=get(r'^\s*Number of Free Parameters\s+(\d+)'),
        H0_scaling=get(r'^\s*H0 Scaling Correction Factor\s+('+NUM+')'))
    estimator=re.search(r'^\s*Estimator\s+(MLR|ML)\s*$',text,re.M)
    warnings=output_warnings(text)
    return {'parameters':list(rows.values()),'fit':f,'estimator':estimator[1] if estimator else None,'N':get(r'^\s*Number of observations\s+(\d+)'),
            'normal_termination':True,'warnings':warnings,'raw_output_hash':h}

def check_spec(path,expected):
    text=Path(path).read_text(encoding='utf-8',errors='replace')
    match=re.search(r'INPUT INSTRUCTIONS\s*(.*?)INPUT READING TERMINATED NORMALLY',text,re.S)
    if not match:raise ValueError(tr('输出缺少可核对的输入语法；请开启输入回显后重新导出'))
    def normalize(s):return re.sub(r'\s+','',re.sub(r'!.*','',s)).upper()
    if normalize(match[1])!=normalize(expected):raise ValueError(tr('输出回显语法与冻结模型不一致；请导入本项目生成语法的输出'))

def diagnose(raw,index,factors):
    issues=[];unstd={(r['section'],r['lhs'],r['rhs']):r for r in raw['parameters'] if r['standardization']=='unstandardized'}
    for spec in index:
        key=(spec['section'],spec['lhs'],spec['rhs']);row=unstd.get(key)
        if row is None and spec['section']=='WITH':row=unstd.get(('WITH',spec['rhs'],spec['lhs']))
        if row is None:issues.append(tr('未提取参数：')+str(key));continue
        row['fixed']=spec['fixed']
        if spec['fixed']:
            if row.get('estimate') is None or not np.isclose(row['estimate'],spec['value'],atol=.0006,rtol=1e-4):issues.append(tr('固定参数与冻结语法不一致：')+str(key))
            row['se']=row['z']=row['p']=None
        else:
            for k in ('estimate','se','ci_lower','ci_upper'):
                if row.get(k) is None:issues.append(tr('缺少')+k+tr('：')+str(key))
            if row.get('se') is not None and row['se']<=0:issues.append(tr('自由参数SE为0或不可判定：')+str(key))
        if spec['section'] in ('Variances','Residual Variances') and row.get('estimate') is not None and row['estimate']<0:issues.append(tr('负方差（不适当解）：')+spec['lhs'])
    issues+=[w for w in raw['warnings'] if is_serious(w)]
    std={(r['section'],r['lhs'],r['rhs']) for r in raw['parameters'] if r['standardization']=='STDYX' and 'source_line' in r}
    for spec in index:
        if (spec['section'],spec['lhs'],spec['rhs']) not in std and not (spec['section']=='WITH' and ('WITH',spec['rhs'],spec['lhs']) in std):issues.append(tr('缺少STDYX标准化结果：')+str((spec['section'],spec['lhs'],spec['rhs'])));break
    psi=np.zeros((len(factors),len(factors)));complete=True
    for i,a in enumerate(factors):
        for j,b in enumerate(factors):
            r=unstd.get(('Variances',a,'')) if i==j else unstd.get(('WITH',a,b),unstd.get(('WITH',b,a)))
            if r is None or r.get('estimate') is None:complete=False
            else:psi[i,j]=r['estimate']
    if complete and np.linalg.eigvalsh(psi).min() < -.002:issues.append(tr('增长因子协方差矩阵非正定；核查原始输出精度'))
    return {'publishable':not issues,'required_failures':issues,'growth_covariance':psi.tolist() if complete else None,'automatic_convergence_verified':False}
