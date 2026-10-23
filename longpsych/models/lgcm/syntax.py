from itertools import combinations
from .config import FACTORS,validate

def generate(c):
    validate(c,resolved=True);v=c['lgcm']['candidates'][0];p=v['processes'][0];fs=FACTORS[p['form']];ys=[f'Y{k+1}' for k in range(len(c['waves']))];times=[float(t)-float(c['time_origin']) for t in c['times']]
    lines=['TITLE: LongPsych LGCM '+v['id']+';','DATA: FILE = model.dat;','VARIABLE:','  NAMES = '+' '.join(ys)+';','  USEVARIABLES = '+' '.join(ys)+';','  MISSING = ALL (-999999);','ANALYSIS:','  ESTIMATOR = '+c['estimator']+';','  MODEL = NOCOV;','MODEL:'];index=[]
    for k,f in enumerate(fs):
        lines.append('  '+f+' BY')
        for j,y in enumerate(ys):
            val=times[j]**k;lines.append('    '+y+'@'+format(val,'.12g')+(';' if j==len(ys)-1 else ''))
            index.append({'section':'BY','lhs':f,'rhs':y,'fixed':True,'value':val})
        lines.append('  ['+f+'];');index.append({'section':'Means','lhs':f,'rhs':'','fixed':False})
        s=p['factor_variances'][f];fixed=s['mode']=='fixed';lines.append('  '+f+('@'+format(float(s['value']),'.12g') if fixed else '')+';')
        index.append({'section':'Variances','lhs':f,'rhs':'','fixed':fixed,**({'value':float(s['value'])} if fixed else {})})
    for a,b in combinations(fs,2):
        zero=any(p['factor_variances'][f].get('mode')=='fixed' and float(p['factor_variances'][f]['value'])==0 for f in (a,b))
        lines.append('  '+a+' WITH '+b+('@0' if zero else '')+';');index.append({'section':'WITH','lhs':a,'rhs':b,'fixed':zero,**({'value':0.0} if zero else {})})
    for y in ys:
        lines.extend(['  ['+y+'@0];','  '+y+(' (resvar)' if v['observed_residuals']['variance']=='equal_across_wave' else '')+';'])
        index.extend([{'section':'Intercepts','lhs':y,'rhs':'','fixed':True,'value':0.0},{'section':'Residual Variances','lhs':y,'rhs':'','fixed':False}])
    lines.extend(['OUTPUT: SAMPSTAT STANDARDIZED CINTERVAL TECH1 TECH3 TECH4;'])
    return '\n'.join(lines)+'\n',index
