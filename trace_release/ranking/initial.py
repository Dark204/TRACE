"""Single execution, no training or labels. All keys are JVM entities, values are (point logit, whole length)."""
import math,re
def owner(e):
 return e.split('#',1)[0].split('.')[-1].split('$')[0].lower()
def tested(t):
 return re.sub('(?i)(^Test|Tests?$|TestCase$)','',t.split('::')[0].split('.')[-1].split('$')[0]).strip('_').lower()
def view(x):
 c=tested(x['test']);bb={};sizes={};by={};N=0;v=x['vals']
 for e,(z,l) in v.items():
  m=owner(e);by.setdefault(m,[]).append(e)
  bb[e]=z+math.log(l);N+=l;sizes[m]=sizes.get(m,0)+l
 return c,bb,sizes,by,N
def adjust(c,bb,sizes,by,N,mode='direct'):
 if c not in sizes or not c or mode=='base' or sizes[c]==N:return {}
 w=math.log1p(N/sizes[c]) if mode=='direct' else math.log(2)
 return dict.fromkeys(by[c],w)
def sort(bb,boost):
 return sorted(bb,key=lambda e:(-(bb[e]+boost.get(e,0)),e))
def short(x):
 args=view(x)
 t,bb,sizes,by,N=args
 out={}
 for mode in ['base','direct','flat']:
  boost=adjust(*args,mode)
  out[mode]=dict(head=sort(bb,boost)[:5],prior={k:h for k,h in boost.items() if k in sort(bb,boost)[:5]})
 return dict(test=x['test'],match=t in by,q=sizes.get(t,0)/N if N else 0,arms=out)
