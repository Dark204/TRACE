"""TRACE method ranking from a single failing test. No benchmark or filesystem access."""
from dataclasses import dataclass, field
from decimal import Decimal, localcontext
from itertools import permutations, combinations
from math import log
from .ranking import (initial, trace_n, endpoints, pair3, specific, ordinal, timing,
                    trace208, trace_transfer, role_set, trace_direction, trace217,
                    localcheck, diagnostics, producer, trace224, origin)
from .ranking.shared import new_parser

@dataclass
class Failure:
    trigger: str
    query: str
    values: dict                  # executed method -> (original margin, whole token length)
    plans: dict                   # code chunks with the original query
    sources: dict                 # defect-version sources for the entire scored execution
    history: dict | None = None
    observed: dict = field(default_factory=dict)
    matched: dict = field(default_factory=dict)
    views: dict = field(default_factory=dict)
    returns: dict = field(default_factory=dict)   # direct returns indexed by caller
    fallback: list = field(default_factory=list)  # original lower tier, if available

    def validate(self):
        if set(self.sources)!=set(self.values) or set(self.values).intersection(self.fallback):
            raise ValueError("source inventory or lower tier does not match")
        if self.history and (self.history['trigger']!=self.trigger or
                             not self.history['events'].keys()<=self.values.keys()):
            raise ValueError("another trigger or inventory in execution data")
        if self.views and self.views.keys()!={'body','fixture','joint'}:
            raise ValueError("incomplete aligned views")
        if self.values and (not self.query or not self.trigger):
            raise ValueError("no failing query")

def shortlist(x):
    c,base,sizes,by,total=initial.view(dict(test=x.trigger,vals=x.values))
    shifts=initial.adjust(c,base,sizes,by,total)
    return initial.sort(base,shifts),shifts

def compare(head, vals, query, score, time=None, contrasts=False):
    """One fixed head. All pair contrasts have identical eligibility and tie rules."""
    time=time or {}
    names=head[:3]
    length=[vals[e]['length'] for e in names]
    docs=[vals[e]['doc'] for e in names]
    def abstain(reason):
        arms=('full_query','empty_query','corrected') if contrasts else ('corrected',)
        return {name:head[:] for name in arms},reason
    if len(names)<2:
        return abstain('singleton' if names else 'no_rank')
    q={}
    for i,j in permutations(range(len(names)),2):
        full=pair3.compare_prompt(query,docs[i],docs[j])
        budget=pair3.compare_prompt(pair3.masked(query),docs[i],docs[j])
        if max(score.size(full),score.size(budget))>4096:
            return abstain('budget')
        q[i,j]=full,specific.probe(docs[i],docs[j])
    fallback=any(score.size(v[1])>4096 for v in q.values())
    def get(k):
        pairs={}
        for key,text in q.items():
            y,n,*_=score('compare' if not k else 'background',text[k])
            pairs[key]=float(y)-float(n)
        return [[i,j,pairs[i,j],pairs[j,i]] for i,j in combinations(range(len(names)),2)]
    full=get(0)
    empty=None if fallback else get(1)
    def place(pairs):
        detail=endpoints.assess(names,length,pairs)
        winner=detail['selected']
        if any(time.get(e,0) for e in names):
            raw=[r+time.get(m,0) for r,m in zip(detail['e'],names)]
            adj=[r+time.get(m,0) for r,m in zip(detail['scores'],names)]
            j=min(range(len(names)),key=lambda i:(-adj[i],names[i]))
            with localcontext() as ctx:
                ctx.prec=60
                gap=Decimal(raw[j])-Decimal(raw[0])
                yes=gap>0 and gap+Decimal(length[j]).ln()-Decimal(length[0]).ln()>0 and adj[j]>adj[0]
            winner=j if yes else 0
        return endpoints.apply_swap(head,winner)
    out={'corrected':place(full if fallback else specific.adjusted_pairs(full,empty))}
    if contrasts:
        out.update(full_query=place(full),empty_query=head[:] if fallback else place(empty))
    return out,'unadjusted' if fallback else 'compared'

def named_view(x, members, shifts, score, parser, view=None, contrasts=False):
    """Preserve the candidate identities across the original and the aligned views."""
    view=view or {}
    q=view.get('query',x.query)
    plans=view.get('plans',x.plans)
    alternate=view.get('code',{})
    v={}
    for e in members:
        plan=plans[e]
        chunks=[trace_n.inject(c['joint_prompt'],x.trigger) for c in plan['chunks']]
        scores=[score('point',s) for s in chunks]
        j=max(range(len(scores)),key=lambda i:scores[i][2])
        text=chunks[j]
        prefix='\n<Query>: '+q+'\n<Document>: '
        if prefix not in text or not text.endswith(pair3.SUFFIX):
            raise ValueError("mismatched test or chunk")
        doc=text[:-len(pair3.SUFFIX)].split(prefix,1)[1]
        signature='Java method '+e+'\n'
        if not doc.startswith(signature):
            raise ValueError("method identity differs from the prompt")
        n=scores[j][0]-scores[j][1]
        v[e]=dict(code=alternate.get(e,x.sources[e]),l=plan['code_tokens'],length=plan['code_tokens'],
                  n=n,shift=shifts.get(e,0.),doc=doc,seg=doc[len(signature):],selected=j)
    def point(e):
        return v[e]['n']+log(v[e]['length'])+v[e]['shift']
    named=sorted(members,key=lambda e:(-point(e),e))
    variants,state=compare(named,v,q,score,contrasts=contrasts)
    start=variants['corrected']
    record=None if view else x.history
    dt=timing.delta(record)
    if any(e in dt for e in members):
        other=sorted(members,key=lambda e:(-(point(e)+dt.get(e,0)),e))
        timed=compare(other,v,q,score,time=dt)[0]['corrected']
        before=ordinal.robust(start,timed,record)
    else:
        before=start
    top=trace208.from_source(before[:5],v,q,parser,lambda text:score('name',text))
    order=top+before[5:]
    return dict(order=order,query=q,vals=v),dict(named=named,**variants,time=before,entry=order),state

def early(x,score,contrasts=False):
    x.validate()
    full,shifts=shortlist(x)
    members=full[:10]
    parser=new_parser()
    raw,seq,state=named_view(x,members,shifts,score,parser,contrasts=contrasts)
    extra={k:named_view(x,members,shifts,score,parser,v)[0] for k,v in x.views.items()}
    def read(text):
        return score('stack',text)
    seq['report']=role_set.decide(raw['order'],raw['query'],raw['vals'],read)[0]
    seq['window']=trace_transfer.rank_case(raw,read,extra or None)[0] if extra else seq['report']
    if not all(len(z)==len(members) and set(z)==set(members) for z in seq.values()):
        raise ValueError("a fixed-window step changed membership")
    return full,seq,state

def diagnostic(x,z,score):
    if not z or not diagnostics.polarity(x.query):
        return z
    choices=[]
    for e in z:
        code=x.matched.get(e,x.sources[e])
        prompts=diagnostics.prompts(x.query,e,code)
        pair=score('diagnostic',prompts['direct'])
        if pair is not None:
            choices.append((pair[0]-pair[1],e))
    choices.sort(reverse=True)
    if not choices or choices[0][0]<=0 or (len(choices)>1 and choices[0][0]==choices[1][0]):
        return z
    return producer.bumpn(z,[choices[0][1]],2)

def policy(z,suggestion,mode):
    """Change only proposals that would introduce a new member at this step."""
    if mode not in ('block','last','allow'):
        raise ValueError(mode)
    new=set(suggestion)-set(z)
    if len(new)>1 or len(suggestion)!=len(z) or len(set(suggestion))!=len(z):
        raise ValueError("invalid proposal")
    if not new or mode=='allow':
        return suggestion
    if mode=='block':
        return z
    return z[:-1]+[next(iter(new))]

def resolved_sources(x):
    """Use the aligned full method, only within the original scored inventory."""
    return {e:x.matched.get(e,code) for e,code in x.sources.items()}

def result_source(x,z,mode='full'):
    if not z:
        return z,dict(strong={},weak={})
    rows=x.returns.get(z[0])
    # With one-run records, callers come from those very records.
    hist=(dict(events={r['method']:[{z[0]:1}] for r in (rows or [])})
          if mode!='calls' else x.history)
    return trace224.rank_case(x.query,resolved_sources(x),z,x.observed,hist,rows,mode)

def late(x,window,score,mode='allow'):
    seq={}
    def step(k,z,p):
        out=policy(z,p,mode)
        if not set(out)<=x.values.keys():
            raise ValueError("outside the scored execution")
        seq[k]=out
        return out
    q=x.query
    first,_=trace_direction.rank_case(q,x.sources,window)
    z=step('operations',window,first)
    second,_=trace217.rank_case(q,x.sources,z,x.observed,x.history,lambda s:score('preserve',s))
    z=step('preserve',z,second)
    pending,_=localcheck.rank_case(q,x.sources,z,x.matched)
    z=step('contract',z,pending['extended'])
    z=step('diagnosis',z,diagnostic(x,z,score))
    final,why=result_source(x,z)
    step('final',z,final)
    return seq,why

def rank_case(x,score):
    """Rank one execution. The caller supplies an exact cache or a compatible local scorer."""
    order,seq,state=early(x,score)
    later,why=late(x,seq['window'],score)
    seq.update(later)
    head=seq['final']
    keep=set(head)
    ranking=head+[m for m in order if m not in keep]+x.fallback
    return dict(order=ranking,window=head,stages=seq,state=state,reasons=why)
