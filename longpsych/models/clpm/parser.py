"""Strict Mplus ML/MLR text parser. Unknown/missing quantities remain unavailable."""
from ...i18n import tr,trf
import re
from pathlib import Path
NUM=r'[-+]?(?:\d+\.?\d*|\.\d+)(?:[EeDd][-+]?\d+)?'
def numbers(s):return [float(v.replace('D','E')) for v in re.findall(NUM,s)]
def fit(text):
    def get(pattern,n=1):
        m=re.search(pattern,text,re.I|re.M)
        return ([float(m.group(i).replace('D','E')) for i in range(1,n+1)] if n>1 else float(m.group(1).replace('D','E'))) if m else None
    chi=get(r'Chi-Square Test of Model Fit\s+Value\s+('+NUM+r')\*?\s+Degrees of Freedom\s+('+NUM+r')',2)
    ci=get(r'90 Percent C\.I\.\s+('+NUM+r')\s+('+NUM+r')',2)
    return {'chi_square':chi[0] if chi else None,'df':chi[1] if chi else None,
       'CFI':get(r'^\s*CFI\s+('+NUM+')'),'TLI':get(r'^\s*TLI\s+('+NUM+')'),
       'RMSEA':get(r'RMSEA \(Root Mean Square Error Of Approximation\)\s+Estimate\s+('+NUM+')'),
       'RMSEA_CI90_lower':ci[0] if ci else None,'RMSEA_CI90_upper':ci[1] if ci else None,
       'SRMR':get(r'SRMR \(Standardized Root Mean Square Residual\)\s+Value\s+('+NUM+')')}

def compact_indirect_paths(text):
    """Resolve compact output only from a unique explicit IND input request.

    Mplus omits mediator names for a single requested indirect effect. Never
    infer a mediator from an endpoint pair or interpret a total as a specific
    path. Unsupported syntax disables this fallback conservatively.
    """
    block=re.search(r'^\s*MODEL INDIRECT\s*:(.*?)(?=^\s*[A-Z][A-Z0-9 ]*\s*:|\Z)',text,re.M|re.S|re.I)
    if not block:return {}
    body=re.sub(r'!.*','',block[1])
    paths={}
    for statement in body.split(';'):
        if not statement.strip():continue
        match=re.fullmatch(r'\s*(\w+)\s+IND\s+(\w+)\s+(\w+)\s*',statement,re.I)
        if not match:return {}
        target,mediator,source=(v.upper() for v in match.groups())
        paths.setdefault((source,target),[]).append(mediator)
    return {key:values[0] for key,values in paths.items() if len(values)==1}

def parse(path):
    text=Path(path).read_text(encoding='utf-8',errors='replace')
    if 'THE MODEL ESTIMATION TERMINATED NORMALLY' not in text or '*** ERROR' in text:raise ValueError(tr('输出无正常终止标记，或包含Mplus错误'))
    compact_paths=compact_indirect_paths(text);effect_pair=None
    rows={};ind={};variances={};variance_section=False; mode=None;std='unstandardized';ci=False;target=None;op=None;stack=[];specific=False
    for line in text.splitlines():
        s=line.strip()
        if s in ('MODEL RESULTS','STANDARDIZED MODEL RESULTS','CONFIDENCE INTERVALS OF MODEL RESULTS','CONFIDENCE INTERVALS OF STANDARDIZED MODEL RESULTS'):
            mode='direct';std=None if 'STANDARDIZED' in s else 'unstandardized';ci=s.startswith('CONFIDENCE');target=None;variance_section=False;continue
        if s.endswith('TOTAL, TOTAL INDIRECT, SPECIFIC INDIRECT, AND DIRECT EFFECTS'):
            mode='indirect';std=None if 'STANDARDIZED' in s else 'unstandardized';ci=s.startswith('CONFIDENCE');specific=False;stack=[];effect_pair=None;continue
        if s.endswith('Standardization'):
            std=s.split()[0];target=None;variance_section=False;specific=False;stack=[];continue
        if s in ('R-SQUARE','QUALITY OF NUMERICAL RESULTS','TECHNICAL 1 OUTPUT','SAMPLE STATISTICS','PLOT INFORMATION','DIAGRAM INFORMATION','RESIDUAL OUTPUT'):
            mode=None;target=None;continue
        if std not in ('unstandardized','STDYX'):continue
        if mode=='direct':
            if s in ('Variances','Residual Variances'):
                variance_section=True;target=None;continue
            if variance_section:
                match=re.fullmatch(r'(\w+)\s+(.+)',s)
                if match:
                    vals=match[2].split()
                    if len(vals)==(7 if ci else 4) and all(re.fullmatch(NUM,v) for v in vals):
                        vals=[float(v.replace('D','E')) for v in vals]
                        row=variances.setdefault((match[1],std),{'target':match[1],'standardization':std})
                        if ci:row.update(ci_lower=vals[1],ci_upper=vals[5])
                        else:row.update(estimate=vals[0],se=vals[1],z=vals[2],p=vals[3])
                        continue
                if not s or s.startswith(('Estimate','Two-Tailed','Lower')):continue
                variance_section=False
            m=re.fullmatch(r'(\w+)\s+(ON|WITH)',s)
            if m:target,op=m.groups();continue
            m=re.fullmatch(r'(\w+)\s+(.+)',s)
            if m and target:
                vals=m.group(2).split();expected=7 if ci else 4
                if len(vals)==expected and all(re.fullmatch(NUM,v) for v in vals):
                    vals=[float(v.replace('D','E')) for v in vals];key=(target,m.group(1),op,std)
                    row=rows.setdefault(key,{'target':target,'source':m.group(1),'operator':op,'standardization':std})
                    if ci:row.update(ci_lower=vals[1],ci_upper=vals[5])
                    else:row.update(estimate=vals[0],se=vals[1],z=vals[2],p=vals[3])
                    continue
            if s and not s.startswith(('Estimate','Two-Tailed','Lower')):target=None
        if mode=='indirect':
            effect=re.fullmatch(r'Effects from (\w+) to (\w+)',s)
            if effect:
                effect_pair=tuple(v.upper() for v in effect.groups())
                specific=False;stack=[];continue
            compact=re.fullmatch(r'Indirect\s+(.+)',s)
            if compact and effect_pair in compact_paths:
                vals=compact.group(1).split()
                if len(vals)==(7 if ci else 4) and all(re.fullmatch(NUM,v) for v in vals):
                    vals=[float(v.replace('D','E')) for v in vals]
                    source,target=effect_pair;mediator=compact_paths[effect_pair]
                    key=(target,mediator,source,std)
                    row=ind.setdefault(key,{'target':target,'mediator':mediator,'source':source,'standardization':std})
                    if ci:row.update(ci_lower=vals[1],ci_upper=vals[5])
                    else:row.update(estimate=vals[0],se=vals[1],z=vals[2],p=vals[3])
                continue
            if re.fullmatch(r'Specific indirect(?: \d+)?',s):specific=True;stack=[];continue
            if s=='Direct' or s.startswith(('Effects from','Total')):specific=False;stack=[];continue
            if not specific:continue
            if re.fullmatch(r'[A-Z][A-Z0-9_]*',s):stack.append(s);continue
            m=re.fullmatch(r'(\w+)\s+(.+)',s)
            if m and len(stack)==2:
                vals=m.group(2).split()
                if len(vals)==(7 if ci else 4) and all(re.fullmatch(NUM,v) for v in vals):
                    vals=[float(v.replace('D','E')) for v in vals];key=tuple(stack+[m.group(1),std])
                    row=ind.setdefault(key,{'target':stack[0],'mediator':stack[1],'source':m.group(1),'standardization':std})
                    if ci:row.update(ci_lower=vals[1],ci_upper=vals[5])
                    else:row.update(estimate=vals[0],se=vals[1],z=vals[2],p=vals[3])
                    stack=[]
    warnings=[line.strip() for line in text.splitlines() if any(v in line.upper() for v in ('WARNING','NOT POSITIVE DEFINITE','COULD NOT','NON-POSITIVE','NOT CONVERGE'))]
    if any(r.get('se',0)<0 or abs(r.get('estimate',0))>=999 for r in list(rows.values())+list(ind.values())):warnings.append('Extreme estimate / sentinel: inspect original output')
    est=re.search(r'^\s*Estimator\s+(MLR|ML)\s*$',text,re.M)
    boot=re.search(r'Number of bootstrap draws\s+Requested\s+(\d+)\s+Completed\s+(\d+)',text)
    if boot and int(boot[2])<int(boot[1]):warnings.append('Some bootstrap draws failed; inspect interval stability')
    return {'estimator':est[1] if est else None,'bootstrap_requested':int(boot[1]) if boot else None,'bootstrap_completed':int(boot[2]) if boot else None,'percentile_bootstrap_requested':bool(re.search(r'CINTERVAL\s*\(\s*BOOTSTRAP\s*\)',text,re.I)),'direct':list(rows.values()),'variances':list(variances.values()),'indirect':list(ind.values()),'fit':fit(text),'warnings':warnings,'normal_termination':True}
