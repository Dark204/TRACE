"""A single implementation expression that supplies the observed result to the leading method."""
import re,hashlib
from .obligation import *
from .context_gate import mismatch
def diff(q,extra):
 a=mismatch(q or '',extra or {})
 if not a:return None
 if not a['actual']or not a['expected']or a['actual']==a['expected']:return None
 return a
def locs(code):
 n=method_node(code)
 hits=[]
 if n is None or n.has_error:return hits
 for v in walk(n):
  if v.type!='method_invocation':continue
  up=v.parent
  while up is not None and up.type in ['cast_expression','parenthesized_expression']:up=up.parent
  if not up:continue
  if up.type=='return_statement':kind='returned'
  elif up.type=='argument_list'and up.parent.type in ('method_invocation','object_creation_expression'):kind='argument'
  else:continue
  hits.append(dict(kind=kind,fn=tex(field(v,'name')),arity=len(kids(field(v,'arguments'))),expr=norm(tex(v))[:185],use=norm(tex(up if kind=='returned'else up.parent))[:260]))
 return hits
def sites(h,src):
 if not h:return {}
 x=locs(src[h]);d={}
 for e in src:
  if h==e or e.endswith(')V'):continue
  for u in x:
   if name(e)!=u['fn']or argc(e)!=u['arity']:continue
   if u['kind']=='argument' and not e.endswith(')Ljava/lang/String;'):continue
   d.setdefault(e,[]).append(u)
 return d
def context(q,obs,z,src):
 a=diff(q,obs)
 if not a or not z:return {}
 return sites(z[0],src)
def mismatching_parts(a,b):
 # Enumerate intact tokens or a contiguous token phrase that is absent from the other side.
 tokens=re.compile(r'[\w$]+(?:[.$:/-][\w$]+)*|[^\w\s]+')
 seen=set()
 for z in [a,re.sub(r'\[([^\[\]]*)\]',r'\1',a)]:
  for m in tokens.finditer(z):
   if m.group() not in b and re.search(r'[a-zA-Z_]',m.group()):seen.add(m.group())
  if z and z not in b:seen.add(z)
 return seen
def matched(sig,one,other):
 hit=re.search(r'utf8_sha256=([a-f0-9]+)',sig)
 if hit:
  for u in sorted(mismatching_parts(one,other)):
   if hashlib.sha256(u.encode()).hexdigest()==hit[1]:return u
 for form in [r'value=([^\);]+)',r'\b(null)\(']:
  y=re.search(form,sig)
  if y:
   for token in [y[1]]+(['true'if y[1]=='1'else 'false']if sig.startswith('boolean(') else []):
    if one.strip()==token and other.strip()!=token:return token
def bumpn(z,cands,at=1):
 if len(cands)!=1 or len(z)<at:return z
 e=next(iter(cands))
 if e in z[:at]:return z
 return (z[:at-1]+[e]+[j for j in z[at-1:] if j!=e])[:len(z)]
