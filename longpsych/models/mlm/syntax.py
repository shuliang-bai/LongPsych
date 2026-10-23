def generate(c,meta,block='full'):
    med=c['mode']=='mediation' and block=='full';random=c['mode']=='random_slope' and block=='full'
    controls=[f'z{i}' for i in range(1,len(c.get('covariates',[]))+1)] if block!='null' else []
    time=['tt'] if c.get('time_trend',True) and block!='null' else []
    full=block=='full';within=(['xx'] if med else ['xw']) if full and not med else []
    # In mediation X/M/Y all have latent within/between components.
    used=['yy']+(['xx','mm'] if med else (['xw','xb'] if full else []))+time+controls
    within=([] if med else (['xw'] if full else []))+time
    between=(['xb'] if full and not med else [])+controls
    lines=['TITLE: LongPsych MLM '+c['mode']+' '+block+';', 'DATA: FILE = model.dat;', 'VARIABLE:', ' NAMES = '+' '.join(meta['names'])+';', ' USEVARIABLES = '+' '.join(used)+';', ' CLUSTER = sid;']
    if within:lines+=[' WITHIN = '+' '.join(within)+';']
    if between:lines+=[' BETWEEN = '+' '.join(between)+';']
    lines+=['ANALYSIS: TYPE = TWOLEVEL'+(' RANDOM' if random else '')+';', ' ESTIMATOR = '+c.get('estimator','MLR')+';', 'MODEL:', '%WITHIN%']
    if med:lines+=[' mm ON xx (aw);',' yy ON mm (bw);',' yy ON xx (cw);',' xx;',' mm WITH yy@0;']
    elif random:lines+=[' sl | yy ON xw;']
    elif full:lines+=[' yy ON xw (bw);']
    if time:
        lines+=[' yy ON tt;']
        if med:lines+=[' mm ON tt;']
    lines+=[' yy;','%BETWEEN%']
    if med:lines+=[' mm ON xx (ab);',' yy ON mm (bb);',' yy ON xx (cb);',' xx;',' mm WITH yy@0;']
    elif full:lines+=[' yy ON xb (bb);']
    if controls:
        lines+=[' yy ON '+' '.join(controls)+';']
        if med:lines+=[' mm ON '+' '.join(controls)+';']
    if random:lines+=[' [sl] (bw);',' sl;',' yy WITH sl;']
    lines+=[' yy;']
    if med:lines+=['MODEL CONSTRAINT:',' NEW(iw ib tw tb);',' iw=aw*bw;',' ib=ab*bb;',' tw=cw+iw;',' tb=cb+ib;']
    lines+=['OUTPUT: CINTERVAL TECH1 TECH8;']
    return '\n'.join(lines)+'\n'
