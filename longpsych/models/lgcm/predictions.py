import numpy as np
from .config import FACTORS

def predict(c,rows,times):
    fs=FACTORS[c['lgcm']['candidates'][0]['processes'][0]['form']];means={r['lhs']:r.get('estimate') for r in rows if r['section']=='Means' and r['standardization']=='unstandardized'}
    if any(means.get(f) is None for f in fs):return None
    t=np.asarray(times,dtype=float)-float(c['time_origin'])
    return sum(means[f]*t**k for k,f in enumerate(fs))
