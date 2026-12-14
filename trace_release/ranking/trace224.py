"""A single move anchored to 221. No benchmark labels or other tests."""
from .bindsite import local,context,nominees,conditional,untouched,bumpn,args,fun,walk,method_node,argc,name,field,tex
def rank_case(query,sources,order,observed=None,history=None,records=None,mode='full'):
 # records=None selects static evidence only if no runtime witness is available.
 z=list(order)
 if not z:return z,dict(strong={},weak={})
 host=z[0]
 c=context(query,observed,z,sources)
 live={e:k for e,k in c.items() if host in (history or {}).get('events',{}).get(e,[{}])[-1]}
 v=None
 if records is not None and live and mode not in ['static','calls']:
  from .producer import diff
  v=dict(status='ok',request=dict(difference=diff(query,observed),host=host,sites=live),records=records)
 evidence=nominees(v);strong={};weak={};m=evidence['producer']
 alt=live if mode=='calls'else c if mode=='static'else m
 if mode=='call_fallback'and v is None:alt=live
 if len(alt)==1 and mode!='only_static_binding':
  e=next(iter(alt))
  if conditional(sources[e])and untouched(sources[host],e):
   raw=method_node(sources[host])
   cast=any(a.type=='cast_expression'for x in walk(raw)if x.type=='method_invocation'and fun(x)==name(e)and len(args(x))==argc(e)for a in args(x))
   if mode=='strict'and cast:weak[e]='cast'
   else:strong[e]='operands'
  else:weak[e]='provider'
 if mode not in ('no_piece','static','calls','only_static_binding'):
  for e,token in evidence['exact'].items():
   if token!=v['request']['difference']['actual']and any(s['kind']=='argument'for s in live[e]):strong[e]='fragment'
 if mode not in ('no_binding',):
  over,equal,_,_=local(query,sources,z)
  if len(equal)==1:strong[next(iter(equal))]='alias'
  if len(over)==1:weak[next(iter(over))]='overload'
 if strong:k,where=strong,1
 else:k,where=weak,2
 return bumpn(z,k,where),dict(strong=strong,weak=weak)
