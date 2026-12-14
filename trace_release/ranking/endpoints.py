"""A single, fixed first-place decision on N's movable top three. Python 3.11+, no I/O."""
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import combinations
from math import isfinite, log


def validate(names, lengths):
    if len(names) != len(set(names)) or any(type(s) is not str or not s for s in names):
        raise ValueError("unique nonempty entity names required")
    if len(lengths) != len(names) or any(type(n) is not int or n<1 for n in lengths):
        raise ValueError("one positive whole-method token count per entity required")


def assess(names, lengths, pairs, state='compared'):
    """Return zero-based indices, evidence and margins. names is the N-ordered movable prefix.
    Each unordered pair is (i,j,z_ij,z_ji) where i<j and i is the document in z_ij.
    """
    validate(names,lengths)
    k=len(names)
    if k>3 or state not in ('no_rank','singleton','budget','compared'):
        raise ValueError('invalid head or state')
    result=dict(action=state, challenger=None, selected=0 if k else None, e=[], scores=[],
                d0=None, d1=None, higher_other_at_zero=None)
    if state!='compared':
        if pairs or not ((state=='no_rank' and k==0) or (state=='singleton' and k==1)
                         or (state=='budget' and k>=2)):
            raise ValueError('inconsistent fallback')
        return result
    if k<2:raise ValueError('two or three candidates required')
    raw={}
    for i,j,u,v in pairs:
        if type(i) is not int or type(j) is not int or not 0<=i<j<k or (i,j) in raw:
            raise ValueError('invalid or duplicate pair')
        if any(type(z) not in (int,float) or not isfinite(z) for z in (u,v)):
            raise ValueError('finite logits required')
        raw[i,j]=u,v
    if set(raw)!=set(combinations(range(k),2)):raise ValueError('incomplete comparisons')
    # The proposal uses the original floating-point operations and tie rule.
    # Exact rationals prevent a rounded tie in the evidence-only comparison being accepted.
    e=[0.0]*k
    q=[Fraction(0)]*k
    for i,j in combinations(range(k),2):
        u,v=raw[i,j]
        shift=(u-v)/2/k
        weight=(Fraction(u)-Fraction(v))/(2*k)
        e[i]+=shift
        e[j]-=shift
        q[i]+=weight
        q[j]-=weight
    s=[a+log(n) for a,n in zip(e,lengths)]
    if not all(map(isfinite,s)): raise ValueError('score overflow')
    b=min(range(k),key=lambda i:(-s[i],names[i]))
    result.update(e=e,scores=s,challenger=b)
    if b==0:
        result['action']='same'
        return result
    dq=q[b]-q[0]
    with localcontext() as ctx:
        ctx.prec=60
        gap=Decimal(dq.numerator)/Decimal(dq.denominator)
        at_one=gap+Decimal(lengths[b]).ln()-Decimal(lengths[0]).ln()
        take=(dq>0 and at_one>0 and s[b]>s[0])
    result.update(action='accept' if take else 'keep', selected=b if take else 0,
                  d0=float(dq),d1=float(at_one),
                  higher_other_at_zero=any(q[c]>q[b] for c in range(1,k) if c!=b))
    return result


def decide(record):
    """A record has names in N order, full lengths, pairs and state. Never sees labels."""
    if set(record)!={'id','names','lengths','pairs','state'}:
        raise ValueError('unexpected fields; remove labels, outcomes and metadata')
    if type(record['id']) is not str or not record['id'].strip():
        raise ValueError('missing case ID')
    return assess(record['names'],record['lengths'],record['pairs'],record['state'])


def apply_swap(ranking, selected):
    out=list(ranking)
    if selected is None:
        if out:raise ValueError('no rank expected')
        return out
    if type(selected) is not int or not 0<=selected<min(3,len(out)):raise ValueError('invalid rank')
    out[0],out[selected]=out[selected],out[0]
    return out
