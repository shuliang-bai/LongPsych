"""Exact linear moment-map rank for fixed-loading Gaussian growth models."""
from ...i18n import tr,trf
from itertools import combinations
import numpy as np
from .config import FACTORS

def assess(c,v):
    p=v['processes'][0];factors=FACTORS[p['form']];t=np.asarray(c['times'])-float(c['time_origin'])
    L=np.column_stack([t**i for i in range(len(factors))]);w=len(t);tri=np.tril_indices(w);terms=[];zero=[]
    for k,f in enumerate(factors):
        s=p['factor_variances'][f]
        if s['mode']=='free':terms.append(np.outer(L[:,k],L[:,k])[tri])
        elif float(s['value'])==0:zero.append(k)
    for a,b in combinations(range(len(factors)),2):
        if a not in zero and b not in zero:terms.append((np.outer(L[:,a],L[:,b])+np.outer(L[:,b],L[:,a]))[tri])
    if v['observed_residuals']['variance']=='free_by_wave':
        for k in range(w):
            mat=np.zeros((w,w));mat[k,k]=1;terms.append(mat[tri])
    else:terms.append(np.eye(w)[tri])
    A=np.column_stack(terms);scaled=A/np.linalg.norm(A,axis=0);rank=int(np.linalg.matrix_rank(scaled));mr=int(np.linalg.matrix_rank(L/np.linalg.norm(L,axis=0)))
    return {'mean_rank':mr,'covariance_rank':rank,'free_moment_parameters':len(factors)+len(terms),'implied_df':int(w+w*(w+1)//2-len(factors)-len(terms)),
            'full_rank':mr==len(factors) and rank==len(terms),'zero_variance_factors':[factors[k] for k in zero],
            'note':tr('固定载荷矩映射的局部秩检查；不替代Mplus信息矩阵、样本信息量与适当解检查')}
