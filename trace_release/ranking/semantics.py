from .shared import new_parser as parser
"""Direction checks for the lexical hypotheses. Does NOT load fixes, labels or IDs.
This is a small partial evaluator of AST nodes, never exec, JDK, or project calls."""
import operator,struct,sys,os
from functools import lru_cache
from .language import *
from .shared import *
def children(node):
 return [x for x in node.named_children if x.type not in ['block_comment','line_comment']]
def txt(n):return n.text.decode()
def field(n,k):
 x=n.child_by_field_name(k)
 if x is None:raise ValueError(k)
 return x
OPS={'==':operator.eq,'!=':operator.ne,'<':operator.lt,'<=':operator.le,'>':operator.gt,'>=':operator.ge,'+':operator.add,'-':operator.sub}
class Return(Exception):pass
@lru_cache(None)
def ast_method(src):
 root=parser().parse(('class C {\n'+src+'\n}').encode()).root_node
 if root.has_error:raise ValueError()
 items=children(field(children(root)[0],'body'))
 if len(items)!=1 or items[0].type!='method_declaration':raise ValueError()
 return items[0]
def decide(src,word):
 try:
  m=ast_method(src);params=children(field(m,'parameters'))
  if txt(field(m,'type'))!='boolean' or len(params)!=1 or txt(field(params[0],'type'))!='String' or not word.isascii():return None
  env={txt(field(params[0],'name')):word}
  budget=128*(1+len(word))
  def visit(x):
   nonlocal budget
   budget-=1
   if budget<0:raise ValueError()
   ty=x.type
   def val(k):return visit(field(x,k))
   if ty=='block':
    for node in children(x):visit(node)
    return
   if ty=='return_statement':raise Return(visit(children(x)[0]))
   if ty in ('true','false'):return ty=='true'
   if ty=='identifier':return env[txt(x)]
   if ty=='decimal_integer_literal':return int(txt(x))
   if ty=='character_literal':return ord(ast.literal_eval(txt(x)))
   if ty=='parenthesized_expression':return visit(children(x)[0])
   if ty=='method_invocation':
    target=val('object');op=txt(field(x,'name'));args=[visit(z) for z in children(field(x,'arguments'))]
    if isinstance(target,str):
     if op=='length'and not args:return len(target)
     if op=='charAt'and len(args)==1 and 0<=args[0]<len(target):return ord(target[args[0]])
    raise ValueError()
   if ty=='binary_expression':
    a=val('left');op=txt(field(x,'operator'))
    if op=='&&':return a and val('right')
    if op=='||':return a or val('right')
    return OPS[op](a,val('right'))
   if ty=='unary_expression'and txt(x).startswith('!'):return not visit(children(x)[0])
   if ty=='local_variable_declaration':
    d=field(x,'declarator');env[txt(field(d,'name'))]=visit(field(d,'value'));return
   if ty=='update_expression':
    name=txt(children(x)[0])
    if '++'in txt(x):env[name]+=1
    elif '--'in txt(x):env[name]-=1
    else:raise ValueError()
    return
   if ty=='if_statement':
    if val('condition'):val('consequence')
    elif x.child_by_field_name('alternative')is not None:val('alternative')
    return
   if ty=='for_statement':
    val('init')
    while val('condition'):
     val('body');val('update')
    return
   raise ValueError()
  visit(field(m,'body'))
 except Return as q:return q.args[0] if type(q.args[0])is bool else None
 except (SyntaxError,TypeError,ValueError,KeyError,IndexError,AttributeError,OverflowError,RecursionError):return None
def numeric_args(w):
 a,b=w['expected'],w['actual'];i=w['left'];j=w['right']
 for x in token.finditer(a):
  if x.start()>i or x.end()<len(a)-j:continue
  y=token.fullmatch(b[x.start():len(b)-len(a)+x.end()])
  if y and Decimal(x['num'])==Decimal(y['num']):return x,y
def typed(src,w,q):
 if not w['channel']:return None
 pair=numeric_args(w)
 if pair is None:return None
 x,y=pair
 if w['channel']=='type':
  spelling=(x if x['Q']else y)['num']
  if spelling not in q.partition('Observed error:')[0]:return None
  d=decide(src,spelling)
  # Binary recognition must distinguish digits from non-digits, direction defined by unquoted output.
  if d is None or not any(decide(src,str(i))is True for i in range(10))or decide(src,'a')is not False:return None
  if d==(not y['Q']):return dict(kind='classify',input=spelling,accept=d)
 else:
  # Look only at literal values in the actual test, never use the expected value as an invented input.
  args,_=operands(q);c=strip(src)
  if not re.search(r'\b(?:double|float)\s+(\w+)',c):return None
  for v in args:
   for match in token.finditer(v):
    if match['Q']:continue
    val=match['num']
    if val!=x['num']or Decimal(val)!=int(Decimal(val))or len(val)>32:continue
    if str(int(Decimal(val)))==y['num']and x['num']!=y['num']:
     return dict(kind='narrow',input=val,render=y['num'])
def encoding(src,w,q):
 pairs=matches(src,w)
 if not pairs:return None
 raw=q.partition('Observed error:')[0];values=[]
 for atom in re.finditer(r'(?:new\s+)?byte\s*\[\s*\]\s*(?:\w+\s*=\s*)?\{([^{}]+)\}',raw):
  try:
   parts=[re.sub(r'\(\s*byte\s*\)','',v).strip()for v in atom[1].split(',')if v.strip()]
   values.append(bytes(int(v,0)%256 for v in parts).decode('utf8'))
  except (ValueError,UnicodeError):pass
 args,_=operands(q);values.extend(args)
 for v in values:
  u=v.encode('utf-16-be')
  units=list(struct.unpack('>'+str(len(u)//2)+'H',u));points=list(map(ord,v))
  if units==points:continue
  c=strip(src)
  if 'charAt('in c and 'codePointAt('not in c:seen,other=units,points
  elif 'codePointAt('in c and 'charAt('not in c:seen,other=points,units
  else:continue
  for name,p,s in pairs:
   make=lambda a:''.join(p+str(x)+s for x in a)
   if make(seen)==w['actual']and make(other)==w['expected']:
    return dict(kind='units',observed=seen,expected=other,receiver=name)
def explain(q,mp,store,reverse=False):
 if reverse:
  od=observed(q)
  if not od:return {}
  a,b,i,j=od
  q=q.partition('Observed error:')[0]+'Observed error:\nexpected:<'+b+'> but was:<'+a+'>\nProduction stack:\n'
 w=witnesses(q,mp,store)
 if not w:return {}
 ans={}
 for e in w['conversion']:
  x=typed(store[mp[e]],w,q)
  if x:ans[e]=x
 for e in w['emission']:
  x=encoding(store[mp[e]],w,q)
  if x:ans[e]=x
 if decision(w):ans.update(inspect(q,mp,store))
 return ans
