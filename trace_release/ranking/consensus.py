"""Rank robustness to the two recorded information sources. No fitting, no access to project or labels."""
from statistics import median
def integrate(reference,body,failure,both,mode='robust'):
    views=(body,failure,both)
    if any(len(r)!=len(set(r))or set(r)!=set(reference)for r in (reference,)+views):
        raise ValueError('expected permutations of the same distinct candidates')
    pos=[];log=[]
    for j,e in enumerate(reference,1):
        r=[seq.index(e)+1 for seq in views]
        robust=max(r)<j
        proposed=median(r)if robust else j
        if mode=='worst':proposed=min(j,max(r))
        elif mode=='unrestricted':proposed=median(r)
        elif mode=='bothways'and min(r)>j:proposed=median(r)
        elif mode not in ('robust','bothways'):raise ValueError('strategy')
        pos.append((proposed,0 if proposed<j else 1,j,e))
        if proposed!=j:log.append(dict(entity=e,start=j,body=r[0],point=r[1],joint=r[2],target=proposed))
    ans=[e for _,_,_,e in sorted(pos)]
    for a in log:a['end']=ans.index(a['entity'])+1
    if mode=='robust':
        left=set(reference)-{v['entity']for v in log}
        assert [e for e in ans if e in left]==[e for e in reference if e in left]
    return ans,log
