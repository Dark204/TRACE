"""One failing test at a time. No labels, project names, alternative versions or file I/O.
The supplied scorer is a callable that returns local [yes logit,no logit,probability] for
a formatted text or None for an unscorable input. No remote client is used."""
from .context_gate import mismatch,index_guards
from .preserve import live,witness
from .challenge import proposals
from .judgment import contract,display,buildprompt
from .rule import nominate
def rank_case(query,scored_sources,order216,observed,event,score):
 """order216 is the active head before immutable fallback. observed contains the expected/result
 pair from the same trigger if available and message. event contains direct callers from that run."""
 z=list(order216)
 if len(z)>10 or len(z)!=len(set(z)) or not set(z)<=set(scored_sources):raise ValueError('invalid head')
 if not query or not z:return z,{}
 delta=mismatch(query,observed)
 if any('> but was:<'in v or 'expected:<' in v for v in delta.values()):return z,{}
 info=witness(query,delta)
 if not info.get('preserve')or not event:return z,dict(input=info)
 gs=index_guards(scored_sources,z,event)
 bank={}
 for e,g in gs.items():
  if not g['complex']:continue
  doc=display(e,scored_sources[e],g)
  got={k:score(buildprompt(contract(query),delta,doc,k))for k in ('seen','swap','blind')}
  if all(v is not None for v in got.values()):bank[e]=got
 candidate=proposals(bank)['stable']
 eligible=live(candidate,gs)
 return nominate(z,candidate if eligible else None),dict(input=info,nominated=candidate,confirmed=eligible)
