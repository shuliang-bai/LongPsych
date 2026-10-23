"""Explicit latent decomposition, compatible with pre-hats Mplus syntax.
Reference: https://jeroendmulder.github.io/RI-CLPM/mplus.html
"""
from itertools import combinations
from ..clpm.data import alias
from ..clpm.syntax import header

MODEL = 'riclpm.panel.continuous'
def within(k,t):return f'w{k+1}t{t+1}'
def intercept(k):return f'ri{k+1}'

def panel(c,meta):
    n=len(c['constructs']);waves=len(c['waves'])
    scores=meta['score_aliases'];cov=meta['covariate_aliases']
    out=header(scores+cov,c,title='RI-CLPM',bootstrap=bool(c.get('indirect')))
    out.insert(out.index('MODEL:'),'MODEL = NOCOV;')
    # Explicitly free observed intercepts; all latent means remain zero.
    for k in range(n):
        ri=intercept(k)
        out += [f'{ri} BY '+' '.join(alias(k,t)+'@1' for t in range(waves))+';',f'[{ri}@0];',f'{ri};']
        if cov:out += [f'{ri} ON '+' '.join(cov)+';']
        for t in range(waves):
            score=alias(k,t);w=within(k,t)
            out += [f'{w} BY {score}@1;',f'{score}@0;',f'[{score}];',f'[{w}@0];',f'{w};']
    for a,b in combinations(range(n),2):out += [f'{intercept(a)} WITH {intercept(b)};']
    # NOCOV fixes RI/within covariances and cross-wave innovation covariances to 0.
    for t in range(waves):
        for a,b in combinations(range(n),2):out += [f'{within(a,t)} WITH {within(b,t)};']
        if t:
            for src in range(n):
                for dest in range(n):
                    equal=c.get('equal_ar' if src==dest else 'equal_cross',False)
                    label=f'p{src+1}{dest+1}' if equal else f'p{t}{src+1}{dest+1}'
                    out += [f'{within(dest,t)} ON {within(src,t-1)} ({label});']
    if c.get('indirect'):
        out += ['MODEL INDIRECT:']
        for t,a,m,b in c['indirect']:out += [f'{within(b,t+2)} IND {within(m,t+1)} {within(a,t)};']
    out += ['OUTPUT: SAMPSTAT STDYX CINTERVAL'+('(BOOTSTRAP)' if c.get('indirect') else '')+' TECH1 TECH4;']
    return '\n'.join(out)+'\n'
