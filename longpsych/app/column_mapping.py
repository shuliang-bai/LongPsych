"""Conservative suggestions for explicit construct/item and wave suffixes."""
from ..i18n import tr,trf
import re

def natural(value):
    return tuple((1,int(x)) if x.isdigit() else (0,x.casefold()) for x in re.split(r'(\d+)',value))

def prefix(name):
    return re.split(r'[=＝]',name)[-1].strip()

def suggest(columns,names=None):
    parsed=[]
    for col in columns:
        m=re.fullmatch(r'(.+?)[_\- ]+(T\d+)',col,re.I)
        if m:parsed.append((col,m[1],m[2].upper()))
    waves=sorted({r[2] for r in parsed},key=natural)
    if names is None:
        names=list(dict.fromkeys(base for _,base,_ in parsed if not re.search(r'\d$',base)))
    constructs=[];warnings=[]
    for name in names:
        base=prefix(name);scores=[];items=[]
        for wave in waves:
            matches=[c for c,b,w in parsed if w==wave and b.casefold()==base.casefold()]
            scores.append(matches[0] if len(matches)==1 else '')
            if len(matches)>1:warnings.append(trf('{0} / {1} 总分存在多个匹配，请手动选择', name, wave))
            candidates=[(int(m.group(1)),c) for c,b,w in parsed if w==wave for m in [re.fullmatch(re.escape(base)+r'[_\- ]*(\d+)',b,re.I)] if m]
            numbers=[i for i,c in candidates]
            if len(set(numbers))!=len(numbers):warnings.append(trf('{0} / {1} 题号重复，请手动选择', name, wave));items.append([])
            else:items.append([c for i,c in sorted(candidates)])
        constructs.append({'name':name,'columns':scores,'items':items})
    return waves,constructs,warnings
