from pathlib import Path
import json
import numpy as np
import pandas as pd
root=Path(__file__).resolve().parents[2]
out=root/'examples/riclpm';out.mkdir(exist_ok=True)
rng=np.random.default_rng(20261006);n=1000;waves=4
cov=rng.normal(size=n)
ri=rng.multivariate_normal([0,0,0],[[.8,.25,.15],[.25,.7,.2],[.15,.2,.6]],n)+cov[:,None]*[.25,.15,.2]
w=rng.multivariate_normal([0,0,0],[[.7,.12,.08],[.12,.7,.1],[.08,.1,.7]],n)
A=np.array([[.4,.05,.02],[.2,.35,.04],[.04,.18,.4]])
data={'ID':np.arange(1,n+1),'Z':cov}
for t in range(waves):
 if t:w=w@A.T+rng.multivariate_normal([0,0,0],[[.5,.06,.03],[.06,.5,.06],[.03,.06,.5]],n)
 for k,name in enumerate(('X','M','Y')):data[f'{name}_T{t+1}']=3+ri[:,k]+w[:,k]
pd.DataFrame(data).to_csv(out/'demo_SIMULATED.csv',index=False)
c=json.loads((root/'examples/clpm/config.json').read_text())
c.update(project='RI-CLPM四波模拟示例',model_id='riclpm.panel.continuous',data_file='demo_SIMULATED.csv',output_dir='run',waves=['T1','T2','T3','T4'],times=[0,1,2,3],constructs=[{'name':name,'columns':[f'{name}_T{t+1}' for t in range(waves)],'items':[]} for name in ('X','M','Y')],covariates=['Z'],demographics=[],covariate_scope='random_intercepts',measurement={'enabled':False,'correlated_uniqueness':True,'cfi_tolerance':.01,'rmsea_tolerance':.015},indirect=[[0,0,1,2]],estimator='ML',equal_ar=True,equal_cross=True,bootstrap=2000,mplus_executable='/Applications/Mplus/mplus')
(out/'config.json').write_text(json.dumps(c,ensure_ascii=False,indent=2))
