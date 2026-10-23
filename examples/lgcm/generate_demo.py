"""Reproducible SIMULATED data. Not an empirical study."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

def generate(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);rng=np.random.default_rng(20261006);times=np.array([0,.5,1,1.5,2.0]);N=2000
    means=np.array([50,2,-.6]);cov=np.diag([16,4,.64]);eta=rng.multivariate_normal(means,cov,N);L=np.column_stack([np.ones(5),times,times**2]);y=eta@L.T+rng.normal(scale=.5,size=(N,5))
    y[rng.random(y.shape)<.06]=np.nan
    d=pd.DataFrame(y,columns=['score_t'+str(k+1) for k in range(5)]);d.insert(0,'participant_id',np.arange(1,N+1));item_columns=[]
    for wave in range(5):
        error=rng.normal(scale=3,size=(N,5));error-=error.mean(axis=1,keepdims=True);names=[]
        for item in range(5):
            name=f'item_t{wave+1}_{item+1}';d[name]=y[:,wave]+error[:,item];names.append(name)
        item_columns.append(names)
    d.to_csv(out/'demo_SIMULATED.csv',index=False)
    from longpsych.models.lgcm.config import candidate
    c={'schema_version':'lgcm-v1','model_id':'lgcm.continuous','project':'SIMULATED_GROWTH','sample_type':'simulated','data_file':'demo_SIMULATED.csv','output_dir':'runs/LGCM_SIMULATED','file_format':'csv','sheet':0,'id':'participant_id','layout':'wide','wave_column':None,'waves':['T1','T2','T3','T4','T5'],'times':times.tolist(),'time_unit':'year','time_origin':0,'constructs':[{'id':'score','name':'SIMULATED score','columns':['score_t'+str(k+1) for k in range(5)]}],'estimator':'MLR','mplus_executable':'/Applications/Mplus/mplus','missing_codes':[-999],'lgcm':{'candidates':[candidate(f) for f in ('intercept_only','linear','quadratic')],'covariates':[],'grouping':None,'measurement':{'enabled':False},'missing':{'score_strategy':'likelihood','min_observed_waves':1}}}
    c['quality_settings']={'scale_min':None,'scale_max':None,'item_columns':item_columns}
    (out/'config.json').write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf-8');(out/'simulation_truth.json').write_text(json.dumps({'SIMULATED':True,'item_note':'Five synthetic continuous items per wave, mean equals score; teaching illustration only, no real questionnaire or invariance validation.','seed':20261006,'N':N,'mean':means.tolist(),'covariance':cov.tolist(),'residual_variance':.25,'missing':'MCAR probability .06'},indent=2))
if __name__=='__main__':generate(Path(__file__).parent)
