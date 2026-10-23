from itertools import combinations
from .data import alias

def header(names,c,title='CLPM',bootstrap=False):
    out=[f'TITLE: LongPsych {title};','DATA: FILE = model.dat;','VARIABLE:','NAMES =']
    out += ['  '+' '.join(names[i:i+8]) for i in range(0,len(names),8)]
    out += [';','MISSING = ALL (-999999);','ANALYSIS:',f"ESTIMATOR = {c.get('estimator','MLR')};"]
    if bootstrap:out += [f"BOOTSTRAP = {int(c.get('bootstrap',2000))};"]
    return out+['MODEL:']

def panel(c,meta):
    n=len(c['constructs']);w=len(c['waves']);names=meta['score_aliases']+meta['covariate_aliases']
    out=header(names,c,bootstrap=bool(c.get('indirect')))
    for t in range(w):
        here=[alias(k,t) for k in range(n)]
        out += ['['+' '.join(here)+'];',' '.join(here)+';']
        for a,b in combinations(here,2):out += [f'{a} WITH {b};']
        if t:
            for dest in range(n):
                for src in range(n):
                    same=dest==src;equal=c.get('equal_ar' if same else 'equal_cross',False)
                    label=f'p{src+1}{dest+1}' if equal else f'p{t}{src+1}{dest+1}'
                    out += [f'{alias(dest,t)} ON {alias(src,t-1)} ({label});']
        if meta['covariate_aliases'] and (not t or c.get('covariate_scope','all')=='all'):
            for target in here:out += [target+' ON '+' '.join(meta['covariate_aliases'])+';']
    if c.get('indirect'):
        out += ['MODEL INDIRECT:']
        for t,a,m,b in c['indirect']:out += [f'{alias(b,t+2)} IND {alias(m,t+1)} {alias(a,t)};']
    out+=['OUTPUT: SAMPSTAT STDYX CINTERVAL'+('(BOOTSTRAP)' if c.get('indirect') else '')+' TECH1;']
    return '\n'.join(out)+'\n'

def measurement(c,meta,level):
    names=[v for values in meta['items'].values() for v in values]
    mc=dict(c,estimator=c.get('measurement',{}).get('estimator','MLR'))
    out=header(names,mc,title='measurement '+level);factors=[]
    for k in range(len(c['constructs'])):
        for t in range(len(c['waves'])):
            items=meta['items'][alias(k,t)];f=f'f{k+1}t{t+1}';factors.append(f)
            out += [f'{f} BY {items[0]}@1']
            for j,item in enumerate(items[1:],2):out += ['  '+item+(f' (l{k+1}n{j})' if level!='configural' else '')]
            out += [';']
            out += [f'[{f}'+('*];' if level=='scalar' and t else '@0];'),f'{f};']
            for j,item in enumerate(items,1):out += [f'[{item}]'+(f' (b{k+1}n{j})' if level=='scalar' else '')+';']
        if c.get('measurement',{}).get('correlated_uniqueness',True):
            for j in range(len(meta['items'][alias(k,0)])):
                for a,b in combinations(range(len(c['waves'])),2):out += [f"{meta['items'][alias(k,a)][j]} WITH {meta['items'][alias(k,b)][j]};"]
    for a,b in combinations(factors,2):out += [f'{a} WITH {b};']
    return '\n'.join(out+['OUTPUT: SAMPSTAT STDYX CINTERVAL TECH1;'])+'\n'
