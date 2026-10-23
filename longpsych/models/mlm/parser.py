from ...i18n import tr,trf
import re
from pathlib import Path
from ..clpm.parser import NUM
def check_spec(path,expected):
    text=Path(path).read_text(errors='replace')
    match=re.search(r'INPUT INSTRUCTIONS\s*(.*?)(?=INPUT READING TERMINATED NORMALLY|\*\*\* WARNING|\*\*\* ERROR)',text,re.S)
    if not match:raise ValueError(tr('输出缺少可核对的语法回显'))
    normalize=lambda s:re.sub(r'\s+','',s).upper()
    if normalize(match[1])!=normalize(expected):raise ValueError(tr('输出语法与冻结模型不一致'))

def parse(path,expected,n):
    check_spec(path,expected);text=Path(path).read_text(errors='replace');issues=[]
    if 'THE MODEL ESTIMATION TERMINATED NORMALLY' not in text:raise ValueError(tr('多层模型未正常结束，请查看原始输出'))
    count=re.search(r'Number of observations\s+(\d+)',text)
    if not count or int(count[1])!=n:raise ValueError(tr('Mplus分析样本数与冻结数据不一致'))
    rows={};mode=None;level='';section='';target=''
    for line in text.splitlines():
        s=line.strip();u=s.upper()
        if s=='MODEL RESULTS':mode='estimate';continue
        if s=='CONFIDENCE INTERVALS OF MODEL RESULTS':mode='ci';level='';section='';continue
        if u.startswith(('TECHNICAL ','QUALITY OF ','SAVEDATA ','DIAGRAM INFORMATION','MODEL COMMAND','STANDARDIZED MODEL')):mode=None
        if not mode:continue
        if u in ('WITHIN LEVEL','BETWEEN LEVEL'):level=u.split()[0];section='';continue
        if s in ('Means','Intercepts','Variances','Residual Variances','New/Additional Parameters'):
            section=s;target='';continue
        m=re.fullmatch(r'(\w+)\s+(ON|WITH)',s)
        if m:target,section=m.groups();continue
        m=re.fullmatch(r'(\w+)\s+('+NUM+r'(?:\s+'+NUM+r'){3,6})',s)
        if not m or not section:continue
        values=[float(x.replace('D','E')) for x in m[2].split()]
        lev='DERIVED' if section=='New/Additional Parameters' else level
        if not lev:continue
        key=(lev,section,target,m[1]);row=rows.setdefault(key,{'level':lev,'section':section,'target':target,'term':m[1]})
        if mode=='estimate' and len(values)==4:row.update(estimate=values[0],se=values[1],z=values[2],p=values[3])
        if mode=='ci' and len(values)==7:row.update(ci_lower=values[1],ci_upper=values[5])
    parameters=[r for r in rows.values() if 'estimate' in r]
    for r in parameters:
        r['fixed']=r['section']=='WITH' and r['target']=='MM' and r['term']=='YY' and 'mm WITH yy@0;' in expected and r['estimate']==0
        if r['fixed']:r['se']=r['z']=r['p']=None;r['ci_lower']=r['ci_upper']=None
        if r['section'] in ('Variances','Residual Variances') and r['estimate']<0:issues.append(tr('负方差：')+r['level']+' '+r['term'])
        if r['section']=='ON' or (r['section']=='New/Additional Parameters') or (r['section']=='Means' and r['term']=='SL'):
            if r.get('se',0)<=0 or 'ci_lower' not in r:issues.append(tr('参数标准误或区间不可用：')+str((r['level'],r['target'],r['term'])))
    if not parameters:issues.append(tr('未提取任何模型参数'))
    for phrase in ('NOT POSITIVE DEFINITE','NON-POSITIVE DEFINITE','COULD NOT BE COMPUTED','NO CONVERGENCE','STANDARD ERRORS MAY NOT BE TRUSTWORTHY'):
        if phrase in text.upper():issues.append(phrase)
    def number(pattern):
        m=re.search(pattern+r'\s+('+NUM+')',text);return float(m[1]) if m else None
    diagnostics={'normal_termination':True,'automatic_convergence_verified':False,'publishable':not issues,'required_failures':issues,'loglikelihood':number(r'H0 Value'),'n_parameters':number('Number of Free Parameters'),'AIC':number(r'Akaike \(AIC\)'),'BIC':number(r'Bayesian \(BIC\)'), 'warnings':[s.strip() for s in text.splitlines() if 'WARNING' in s]}
    return parameters,diagnostics
