"""One expression in the test and one direct consumer in the host return statement."""
from .operands import *
from .unified_identity import from_trace
def args(u):
 a=field(u,'arguments')
 return kids(a) if a else []
def fun(u):return tex(field(u,'name'))
def code_expr(q):
 if not q:return []
 s=q.partition('Observed failure statement:')[2].partition('Observed error:')[0].strip()
 if s and s!='[not observed]':
  tree=parser.parse(('class T { void test(){\n'+s+'\n;}}').encode())
  root=tree.root_node
  # A captured failing statement may only include its first physical line.
  calls=[];vals=[root]
  while vals:
   a=vals.pop()
   if a.type in ('lambda_expression','string_literal','line_comment','block_comment'):continue
   if a.type=='method_invocation' and not a.has_error:calls.append(a)
   vals.extend(a.named_children)
  return calls
 if 'Assertion'not in q.partition('Observed error:')[2]:return []
 test=q.partition('Test execution context:')[2].partition('Observed failure statement:')[0]
 n=method_node(test)
 if not n or n.has_error:return []
 checks=[x for x in walk(n)if x.type=='method_invocation'and fun(x).startswith('assert')]
 if len(checks)!=1:return []
 return [x for x in walk(checks[0])if x.type=='method_invocation']
def literal(a):
 if a.type in ('decimal_integer_literal','hex_integer_literal','binary_integer_literal','octal_integer_literal'):return 'long'if tex(a).endswith(('l','L'))else 'int'
 if a.type in ('decimal_floating_point_literal','hex_floating_point_literal'):return 'float'if tex(a).endswith(('f','F'))else 'double'
 if a.type=='string_literal':return 'String'
 if a.type=='character_literal':return 'char'
 if a.type in ('true','false'):return 'boolean'
 return None
def match_overload(c,h,candidates):
 a=args(c);types=tuple(literal(x)for x in a)
 if not types or not all(types):return []
 pool=[e for e in candidates if e.partition('(')[0]==h.partition('(')[0]and argc(e)==len(a)]
 if len(pool)<2 or h not in pool:return []
 eligible=[e for e in pool if from_trace(e)[2]==types]
 if len(eligible)==1:return eligible
 return []
def signs(n):
 if not n:return []
 if n.type=='binary_expression':return [field(n,'left'),field(n,'right')]
 if n.type=='method_invocation'and field(n,'object')and len(args(n))==1:return [field(n,'object'),args(n)[0]]
 return []
def inputs_eq(a,bind,owner):
 if not a:return False
 vals=[]
 for x in a:
  if not x or x.type not in ('this','field_access','identifier','decimal_integer_literal','string_literal','character_literal','decimal_floating_point_literal'):return False
  v=tex(x);r=bind.get(v,v)
  if r.startswith(owner+'.'):r=r[len(owner)+1:]
  vals.append(r)
 return len(vals)==2 and vals[0]==vals[1]and bool(vals[0])
def local(q,src,z):
 if not q or not z:return {},{},{},{}
 h=z[0];cls=h.partition('#')[0];owner=cls.split('.')[-1].split('$')[-1]
 if name(h).startswith('<'):return {},{},{},{}
 if not re.search(r'\b'+re.escape(name(h))+r'\s*\(',q.partition('Observed error:')[0]):return {},{},{},{}
 ag=[c for c in code_expr(q) if fun(c)==name(h)]
 if len(ag)!=1:return {},{},{},{}
 c=ag[0]
 over={e:tex(c)for e in match_overload(c,h,src)}
 if argc(h)!=len(args(c)):return over,{},{},{}
 m=method_node(src[h])
 if not m or m.has_error or not field(m,'body'):return over,{},{},{}
 params=[tex(field(p,'name'))for p in kids(field(m,'parameters')) if p.type=='formal_parameter']
 if len(params)!=argc(h):return over,{},{},{}
 bind={}
 bound=lambda x:x is not None and x.type in ('identifier','field_access','this')or x is not None and bool(literal(x))
 if bound(field(c,'object')):bind['this']=tex(field(c,'object'))
 for x,v in zip(params,args(c)):
  if bound(v):bind[x]=tex(v)
 for p in walk(field(m,'body')):
  if p.type in ('assignment_expression','update_expression'):
   for a in walk(p):
    if a.type=='identifier':bind.pop(tex(a),None)
 yes={};control={};nobind={}
 for sta in walk(field(m,'body')):
  if sta.type!='return_statement':continue
  for inv in walk(sta):
   if inv.type!='method_invocation':continue
   sources=[(x,signs(x))for x in [field(inv,'object'),*args(inv)]if signs(x)]
   if not sources:continue
   impl=[e for e in src if e!=h and e.partition('#')[0]==cls and name(e)==fun(inv) and argc(e)==len(args(inv))]
   if len(impl)!=1:continue
   e=impl[0]
   if not conditional(src[e]):continue
   for x,pair in sources:
    v=dict(test=norm(tex(c)),binding=bind,operands=norm(tex(x)),consumer=norm(tex(inv)))
    control[e]=v
    if inputs_eq(pair,{},owner):nobind[e]=v
    if inputs_eq(pair,bind,owner):yes[e]=v
 return over,yes,control,nobind
