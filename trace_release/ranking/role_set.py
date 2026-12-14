"""Single test, fixed rival set, no thresholds, ID lookups, other failures, labels or training."""
from math import log,isfinite
from itertools import groupby
from .reporter import pairs,views
from ..pointwise import prompt_text
def decide(order,query,values,score,relation='report',first_only=False):
    ranked=list(order);memo={};proof=[]
    if len(set(ranked))!=len(ranked):raise ValueError('duplicate method')
    for i,c in groupby(pairs(order,query,values,relation),key=lambda s:s[0]):
        slots=[j for _,j in c]
        if first_only:slots=slots[:1]
        a=order[i];x=values[a]
        def margin(j,blind):
            e=order[j];y=values[e]
            u,v=(memo[a],memo[e])if blind else(x['n'],y['n'])
            return (v+y['shift'])-(u+x['shift'])+min(0.,log(y['l']/x['l']))
        original=[margin(j,False)for j in slots]
        if not all(map(isfinite,original)):raise ValueError('nonfinite input')
        trace=dict(slot=i+1,reporter=a,rivals=[order[j]for j in slots],before=original,after=[],selected=None)
        proof.append(trace)
        if max(original)>0:continue
        view=views(query)['nostack'if relation=='no_stack'else 'test']
        for j in [i]+slots:
            e=order[j]
            if e not in memo:
                z=score(prompt_text(view,e,values[e]['seg']))
                memo[e]=None if z is None else float(z[0])-float(z[1])
        if any(memo[order[j]]is None for j in [i]+slots):continue
        alt=[margin(j,True)for j in slots]
        if not all(map(isfinite,alt)):raise ValueError('nonfinite result')
        trace['after']=alt
        if max(alt)>0:
            j=next(j for j,d in zip(slots,alt)if d>0)
            trace['selected']=j+1
            ranked[i],ranked[j]=ranked[j],ranked[i]
            break
    return ranked,proof
def localize(order,query,values,score):
    return decide(order,query,values,score)[0]
