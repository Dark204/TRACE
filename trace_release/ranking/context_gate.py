from .shared import new_parser as syntax, Counter, defaultdict
import re
from functools import lru_cache
parser=syntax()
def name(e):return e.split('#')[-1].partition('(')[0]
def argc(e):return len(re.findall(r'\[*(?:L[^;]+;|[ZBCDFIJS])',e.partition('(')[2].partition(')')[0]))
def tex(z):return z.text.decode('utf8') if z else ''
def field(z,k):return z.child_by_field_name(k)
def norm(s):return ' '.join(s.split())
def kids(n):return [a for a in n.named_children if a.type not in ['block_comment','line_comment']]
def walk(x):
 todo=[x]
 while todo:
  n=todo.pop()
  if n.type in ['block_comment','line_comment','string_literal','class_body','lambda_expression']:continue
  yield n;todo.extend(reversed(n.named_children))
@lru_cache(None)
def describe(src):
 node=parser.parse(('class Wrapper {\n'+src+'\n}').encode()).root_node
 if node.has_error:return [],False
 cls=next((z for z in kids(node)if z.type=='class_declaration'),None)
 if not cls:return [],False
 ms=[n for n in kids(field(cls,'body')) if n.type in ('method_declaration','constructor_declaration')]
 if len(ms)!=1:return [],False
 obj=field(ms[0],'body');sites=[];substantive=False
 if not obj:return [],False
 for n in walk(obj):
  if n.type in ('if_statement','switch_expression','do_statement','while_statement','for_statement','enhanced_for_statement','ternary_expression','try_statement'):substantive=True
  if n.type=='binary_expression'and tex(field(n,'operator'))in ('&&','||'):substantive=True
  if n.type not in ('if_statement','while_statement','for_statement','do_statement','ternary_expression'):continue
  cond=field(n,'condition')
  if cond is None:continue
  for invoke in walk(cond):
   if invoke.type!='method_invocation':continue
   cur=invoke.parent
   while cur and cur!=n and cur.type not in ('argument_list','method_invocation','lambda_expression'):cur=cur.parent
   if cur!=n:continue
   fn=tex(field(invoke,'name'));arity=len(kids(field(invoke,'arguments')))
   condtext=norm(tex(cond));body=field(n,'consequence')or field(n,'body')
   act=norm(tex(body))[:240];alt=norm(tex(field(n,'alternative')))[:120]
   sites.append((fn,arity,tex(field(invoke,'object')),condtext,act,alt))
 return sites,substantive
def index_guards(texts,head,record=None):
 # Direct archived caller ID only disambiguates overloads. Sources that cannot be resolved are ignored.
 lookup=defaultdict(list);groups=defaultdict(dict);aud=Counter()
 for e in texts:
  if e.endswith(')Z'):lookup[name(e),argc(e)].append(e)
 events=(record or {}).get('events',{})
 for host in head:
  for fn,n,obj,cond,yes,no in describe(texts[host])[0]:
   cand=lookup.get((fn,n),[])
   if not cand:continue
   live=[e for e in cand if host in events.get(e,[{}])[-1]]
   if len(live)==1:pool=live;kind='observed'
   else:
    owners=[e for e in cand if obj and obj==e.split('#')[0].split('.')[-1].split('$')[-1]or not obj and e.split('#')[0]==host.split('#')[0]]
    pool=owners if len(owners)==1 else cand
    if len(pool)!=1:continue
    kind='resolved'
   e=pool[0]
   if e==host:continue
   k=groups[e].setdefault(host,[])
   line=dict(kind=kind,guard=cond,body=yes,other=no)
   if line not in k:k.append(line)
 return {e:dict(sites=v,complex=describe(texts[e])[1])for e,v in groups.items()}
def mismatch(q,log):
 v=log.get('message','')+'\n'+(q or '').partition('Observed error:\n')[2].partition('Production stack:')[0].strip()
 if log.get('pair'):return dict(form='paired',expected=log['pair'][0],actual=log['pair'][1])
 for tag,reg in [('values',r'(?i)expected\s*:\s*<(.*?)>\s*but was\s*:\s*<(.*)>'),('named',r'(?im)^Expected\s*:\s*([^\n]+)\n\s*Actual\s*:\s*([^\n]+)'),('types',r'(?im)^\s*found\s*:\s*([^\n]+)\n\s*required\s*:\s*([^\n]+)'),('terms',r'(?i)expected (\w+) but was (\w+)')]:
  hit=re.search(reg,v)
  if not hit:continue
  a,b=hit[1].strip(),hit[2].strip()
  if tag=='types':a,b=b,a
  if a!=b:return dict(form=tag,expected=a,actual=b)
 return {}
