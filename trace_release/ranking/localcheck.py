"""Local contract probes. Neither ranks from other bugs nor failure labels are used."""
from .obligation import *
def params(n):
 p=field(n,'parameters')
 return {tex(field(x,'name')):tex(field(x,'type'))for x in kids(p) if x.type=='formal_parameter'}if p else {}
def npe(q):
 return bool(re.search(r'\bNullPointerException\b',(q or '').partition('Observed error:')[2].partition('Production stack:')[0]))
def stmt(q):
 return (q or '').partition('Observed failure statement:')[2].partition('Observed error:')[0].strip()
def guarded(host,identifier):
 # Dominating tests in an enclosing conditional. No flow analysis is assumed.
 v=host.parent
 while v:
  if v.type in ('if_statement','ternary_expression','while_statement','for_statement','do_statement'):
   cond=tex(field(v,'condition'))
   if re.search(r'(?<!\w)'+re.escape(identifier)+r'(?!\w)\s*(?:!=|==)\s*null|null\s*(?:!=|==)\s*'+re.escape(identifier)+r'\b',cond):return True
  v=v.parent
 return False
def receiver(src,explicit):
 n=method_node(src)
 if n is None or n.has_error or not field(n,'body'):return []
 forms=params(n);local={};results=[]
 for v in walk(field(n,'body')):
  if v.type=='variable_declarator':
   identifier=tex(field(v,'name'));expr=field(v,'value')
   if expr and expr.type=='method_invocation':
    local[identifier]=[expr,v.parent.parent]
   else:local.pop(identifier,None)
  if v.type=='assignment_expression':
   local.pop(tex(field(v,'left')),None)
  if v.type not in ('method_invocation','field_access','array_access'):continue
  obj=field(v,'object')or field(v,'array')
  if not obj or obj.type!='identifier':continue
  k=tex(obj)
  if not k or guarded(v,k):continue
  if k in local:
   a,scope=local[k]
   if not(a.end_byte<=v.start_byte and v.end_byte<=scope.end_byte):continue
   between=src.encode()
   between=(b'class Host {\n'+between)[a.end_byte:v.start_byte].decode()
   if re.search(r'\b'+re.escape(k)+r'\b\s*(?:==|!=)\s*null|null\s*(?:==|!=)\s*'+re.escape(k)+r'\b',between):
    # A null check with an early exit can prove non-null at this use.
    if re.search(r'\b(?:return|throw|continue|break)\b',between):continue
   results.append(['local',norm(tex(a)),norm(tex(v))[:150]])
  elif explicit and k in forms:results.append(['argument',k,norm(tex(v))[:150]])
 return results
def erased(src):
 g=unguarded(src)
 if not g:return
 v=method_node(src)
 f=params(v);k=next(z for z in walk(field(v,'body'))if z.type=='method_invocation')
 used={tex(z)for z in walk(k)if z.type=='identifier'}
 omitted=sorted(b for b,ty in f.items()if b not in used and ty not in ['byte','short','int','long','float','double','char','boolean'])
 if omitted and used.intersection(f):return [g[0],g[1],g[2],omitted]
def single(q,src):
 f=stack(q);mm=candidates(f,src);r={};d={}
 if not mm:return r,d
 if npe(q):
  for e in mm[0]:
   v=receiver(src[e],bool(re.search(r'\bnull\b',stmt(q))))
   if v:r[e]=v
 for i in range(1,len(mm)):
  if f[i][:2]!=f[i-1][:2]:continue
  for e in mm[i]:
   v=erased(src[e])
   if not v or v[0]!=name(e):continue
   target=[h for h in mm[i-1]if h!=e and argc(h)==v[1]]
   if len(target)==1:d[e]=v
 return r,d
def invariant(q,src):
 s=(q or '').partition('Test execution context:\n')[2].partition('Observed failure statement:')[0]
 n=method_node(s)
 if not n or not field(n,'body'):return {}
 body=kids(field(n,'body'));obs={};acts=[];decs={};eq=[]
 for i,x in enumerate(body):
  if x.has_error:continue
  if x.type=='local_variable_declaration':
   for p in kids(x):
    if p.type!='variable_declarator':continue
    val=field(p,'value');key=tex(field(p,'name'))
    decs[key]=tex(field(x,'type')).split('<')[0].split('.')[-1]
    if val and val.type=='method_invocation':obs[key]=(i,val)
  if x.type!='expression_statement' or not kids(x)or kids(x)[0].type!='method_invocation':continue
  z=kids(x)[0];obj=tex(field(z,'object'));fn=tex(field(z,'name'));args=kids(field(z,'arguments'))
  if obj in decs:acts.append((i,obj,fn,len(args)))
  if fn=='assertEquals'and len(args)==2:eq.append((i,tex(args[0]),tex(args[1]),x))
  if fn=='assertTrue'and args and args[-1].type=='binary_expression'and tex(field(args[-1],'operator'))=='==':eq.append((i,tex(field(args[-1],'left')),tex(field(args[-1],'right')),x))
 hits={}
 for i,a,b,x in eq:
  if a==b or a not in obs or b not in obs:continue
  if norm(stmt(q)) not in ('','[not observed]',norm(tex(x))):continue
  if norm(stmt(q))in ('','[not observed]')and (len(eq)!=1 or i!=len(body)-1 or 'Assertion'not in (q or '')):continue
  (j,x1),(l,x2)=sorted([obs[a],obs[b]],key=lambda p:p[0])
  if j>=l or l>=i or tex(x1)!=tex(x2):continue
  obj=tex(field(x1,'object'))
  c=[v for v in acts if j<v[0]<l and v[1]==obj]
  if len(c)!=1:continue
  _,_,fn,k=c[0]
  if fn==tex(field(x1,'name')):continue
  for e in src:
   if name(e)==fn and argc(e)==k and e.partition('#')[0].split('.')[-1].split('$')[-1]==decs[obj]:
    hits[e]=[norm(tex(x1)),fn,norm(tex(x))]
 return hits
def probe(q,src):
 contract=inspect(q,src)
 r,d=single(q,src)
 return dict(checks=contract,receivers=r,erased=d,null=npe(q),invariant=invariant(q,src))
def vote(u):
 c=u['checks'];first=set(c['boundary'])|set(c['typed']);r=set(u['receivers']);d=set(u['erased']);h=d if u['null']else set()
 a=set(u['invariant']);full=first|r|h
 return dict(aligned=first,receiver=r,erasure=d,erasure_npe=h,invariant=a,npe_first=set(c['head']) if u['null']else set(),
  no_receiver=first|h,no_erasure=first|r,no_boundary=set(c['typed'])|r|h,no_cast=set(c['boundary'])|r|h,local=full,extended=full|a)
def rank_case(q,src,original,matched=None):
 assert not matched or set(matched)<=set(src)
 u=probe(q,{**src,**(matched or {})})
 return {k:bump(original,x)for k,x in vote(u).items()},u
