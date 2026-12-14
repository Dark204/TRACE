"""Choose the first method after comparison and discrepancy tracing."""
import math
from . import trace_rank as original
from .pointwise import prompt_text
from .ranking.pair3 import SUFFIX,masked
from .ranking.trace_n import inject

class _Capture:
    """Retain only the point and masked scores already requested by TRACE."""
    def __init__(self,score):
        self.score=score
        self.seen={}
    def size(self,text):
        return self.score.size(text)
    def __call__(self,kind,text):
        result=self.score(kind,text)
        if kind in ('point','stack'):
            self.seen[kind,text]=result
        return result
    def point(self,x,method):
        prompts=[inject(c['joint_prompt'],x.trigger) for c in x.plans[method]['chunks']]
        best=max(prompts,key=lambda p:self.seen['point',p][2])
        prefix='\n<Query>: '+x.query+'\n<Document>: Java method '+method+'\n'
        _,sep,tail=best.partition(prefix)
        if not sep or not tail.endswith(SUFFIX):raise ValueError('missing implementation')
        y,n,*_=self.seen['point',best]
        return tail[:-len(SUFFIX)],y-n
    def without_error(self,x,method,body):
        text=prompt_text(masked(x.query),method,body)
        row=self.seen['stack',text]
        if row is None:raise ValueError('cannot justify a replacement without both scores')
        return row[0]-row[1]

def proposal(s):
    if not s['final']:return None
    old=s['named'][0];new=s['final'][0]
    if old==new or old not in s['final']:return None
    if any(s[k][0]!=new for k in ('window','operations','preserve','contract','diagnosis')):return None
    if s['report'][0]!=new:return None
    if s['entry'][0]==old:return 'report'
    if all(s[k][0]==new for k in ('entry','time','corrected')):return 'pair'
    return None

def adjudicate(kind,body_a,body_b,visible=None,hidden=None):
    if kind not in ('pair','report'):raise ValueError('unsupported contrast')
    if body_a.strip()==body_b.strip():return 'keep_same_implementation'
    if kind=='pair':return 'accept_comparison'
    if not all(math.isfinite(v)for v in (visible,hidden)):raise ValueError('nonfinite margin')
    return 'accept_caller' if visible+hidden>0 else 'keep_reporter'

def rank_case(failure,score):
    capture=_Capture(score)
    before=original.rank_case(failure,capture)
    s=before['stages']
    kind=proposal(s)
    selected=list(before['window'])
    info=dict(kind=kind,action='unchanged')
    if kind:
        a=s['named'][0];b=s['final'][0]
        body_a,qa=capture.point(failure,a)
        body_b,qb=capture.point(failure,b)
        f=m=None
        if kind=='report':
            _,shift=original.shortlist(failure)
            u,v=shift.get(a,0.),shift.get(b,0.)
            f=(qb+v)-(qa+u)
            m=(capture.without_error(failure,b,body_b)+v)-(capture.without_error(failure,a,body_a)+u)
        action=adjudicate(kind,body_a,body_b,f,m)
        info.update(action=action,visible=f,hidden=m,distinct=body_a.strip()!=body_b.strip())
        if action.startswith('keep_'):
            j=selected.index(a)
            selected[0],selected[j]=selected[j],selected[0]
    ranking=selected+before['order'][len(selected):]
    return dict(order=ranking,window=selected,stages={**s,'head':selected},
                original=before,decision=info)
