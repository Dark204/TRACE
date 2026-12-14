"""TRACE-208 extension. The inference path imports no archives, annotators, scores or labels.
Use this file, not the exploratory pairwise switch in trace210.py. Pass one test at a time.
"""
from .role_set import decide
from .consensus import integrate

def rank_case(raw,score,extra=None):
    """Return the eligible order and decision records. Keep all original lower tiers outside this routine.
    raw has order, query and vals from 208. An optional extra dict contains aligned 'body',
    'fixture' and 'joint' views over the same candidates, trigger and error. See README.md.
    score(prompt) -> (yes_logit,no_logit[,probability]) or None for a prompt over the 208 limit.
    """
    def one(x):
        order=x['order']
        if len(order)>10:raise ValueError('only the original eligible prefix is movable')
        return decide(order,x['query'],x['vals'],score)
    core,why=one(raw)
    info={'source':why,'consistency':[]}
    if extra is None:return core,info
    if set(extra)!={'body','fixture','joint'}:raise ValueError('complete observations required')
    ranks=[core]
    for k in ['body','fixture','joint']:
        z=extra[k]
        if (set(z['order'])!=set(core)or z['query'].partition('\nObserved error:\n')[2]!=raw['query'].partition('\nObserved error:\n')[2]
            or z['query'].split('\n',1)[0]!=raw['query'].split('\n',1)[0]):
            raise ValueError('different input episode or candidate set')
        order,info[k]=one(z)
        ranks.append(order)
    result,info['consistency']=integrate(*ranks)
    return result,info
