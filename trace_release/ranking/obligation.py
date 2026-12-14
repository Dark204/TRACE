"""One trigger, no labels, no project-specific vocabulary. No call-graph traversal."""
import re
from functools import lru_cache
from collections import defaultdict
from .context_gate import parser,field,tex,kids,walk,name,argc,norm
def first_call(n):
 return next((a for a in walk(n) if a.type=='method_invocation'),None)
@lru_cache(None)
def method_node(src):
 raw=('class Host {\n'+src+'\n}').encode()
 tree=parser.parse(raw)
 root=tree.root_node
 host=next((a for a in root.named_children if a.type=='class_declaration'),None)
 if host is None or not field(host,'body'):return None
 data=[v for v in kids(field(host,'body')) if v.type in ('method_declaration','constructor_declaration')]
 if len(data)!=1:return None
 return data[0]
def stack(query):
 s=(query or '').partition('Production stack:\n')[2]
 return re.findall(r'(?m)^\s*at (?:[\w.]+/)?([\w.$]+)\.([\w$<>]+)\(([^):]+)(?::(\d+))?\)',s)
def candidates(frames,src):
 keys=defaultdict(list)
 for e in src:
  if '#'in e:keys[e.partition('#')[0],name(e)].append(e)
 return [keys[c,n]for c,n,_,_ in frames]
def unguarded(src):
 # Full declaration necessary to establish the absence of dispatch logic.
 n=method_node(src)
 if not n or n.has_error or not field(n,'body'):return None
 body=kids(field(n,'body'))
 if len(body)!=1 or body[0].type not in ('expression_statement','return_statement'):return None
 y=kids(body[0])
 if len(y)!=1 or y[0].type!='method_invocation':return None
 inv=y[0];fn=tex(field(inv,'name'));args=kids(field(inv,'arguments'))
 if any(v.type not in ('identifier','this','field_access')for v in args):return None
 obj=field(inv,'object')
 if obj and obj.type not in ('identifier','this','super','field_access'):return None
 return fn,len(args),norm(tex(inv)),body[0].type=='return_statement'
def initial_check(src,next_name):
 n=method_node(src);b=field(n,'body')if n is not None else None
 # Use only the first complete conditional fragment, never infer the rest of a clipped body.
 if not b or not kids(b):return
 g=kids(b)[0]
 if g.type!='if_statement':return
 c=field(g,'condition');s=field(g,'consequence')
 if not c or not s or c.has_error:return
 then=kids(s)if s.type=='block'else[s]
 if not then or then[0].has_error:return
 k=then[0]
 if next_name:
  call=next((a for a in walk(k)if a.type=='method_invocation'and tex(field(a,'name'))==next_name),None)
  if call is None:return
 elif k.type!='throw_statement':return
 return dict(condition=norm(tex(c)),action=norm(tex(k))[:210],complete=not n.has_error)
def required_type(q):
 msg=(q or '').partition('Observed error:\n')[2].partition('Production stack:')[0]
 x=re.search(r'([\w.$]+)\s+cannot be cast to (?:class )?([\w.$]+)',msg)
 return x.groups()if x else None
def casts(src,ty):
 n=method_node(src);results=[]
 if n is None:return results
 for k in walk(n):
  if k.type!='cast_expression' or k.has_error:continue
  typ=tex(field(k,'type'))
  if typ not in (ty,ty.rsplit('.',1)[-1]):continue
  results.append(norm(tex(k)))
 return results
def inspect(query,sources):
 f=stack(query);m=candidates(f,sources);passthrough={};boundary={};typed={}
 # The adjacent frames must be visible, and the method invocation has to agree.
 for i in range(1,len(f)):
  rows=[]
  for e in m[i]:
   g=unguarded(sources[e])
   if not g or g[0]!=f[i-1][1]or g[0]==name(e):continue
   target=[j for j in m[i-1]if argc(j)==g[1]]
   if len(target)!=1:continue
   v=target[0]
   rows.append((e,v,g))
  if len(rows)!=1:continue
  e,v,g=rows[0]
  rec=dict(index=i,callee=v,call=g[2],returned=g[3])
  passthrough[e]=rec
  proof=initial_check(sources[v],f[i-2][1]if i>=2 else '')
  if proof:boundary[e]=dict(**rec,**proof)
 ty=required_type(query)
 if m and ty:
  for e in m[0]:
   found=casts(sources[e],ty[1])
   if len(found)==1:typed[e]=dict(source=ty[0],required=ty[1],expression=found[0])
 return dict(boundary=boundary,typed=typed,plain=passthrough,head=m[0]if m else [])
def bump(z,cand):
 c=set(cand)
 if len(c)!=1:return z
 e=next(iter(c))
 return ([e]+[x for x in z if x!=e])[:len(z)]
