"""A witnessed failure of preservation. No project or test identifiers, labels or fixes."""
from .context_gate import *
from .rule import nominate
import ast,warnings
lex=re.compile(r'''(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[\w$]+|[^\s])''')
def atoms(s):
 a=[]
 for token in lex.findall(s):
  if token in ('(',')',';'):continue
  if token[0]in "'\""and token[-1]==token[0]:a.append('quoted:'+token[1:-1])
  else:a.append(token)
 return Counter(a)
def readlit(n):
 if n.type=='string_literal':
  try:
   with warnings.catch_warnings():
    warnings.simplefilter('error')
    s=ast.literal_eval(tex(n))
   return s if type(s)is str else None
  except (Warning,ValueError,SyntaxError):return None
 if n.type=='parenthesized_expression' and len(kids(n))==1:return readlit(kids(n)[0])
 if n.type=='binary_expression'and tex(field(n,'operator'))=='+':
  l=readlit(field(n,'left'));r=readlit(field(n,'right'))
  if l is not None and r is not None:return l+r
 return None
def arg(q):
 if not q:return
 body,_,err=q.partition('\nObserved failure statement:\n')
 body=body.partition('Test execution context:\n')[2]
 stmt=err.partition('\nObserved error:\n')[0].strip()
 if not body or not stmt or stmt=='[not observed]':return
 root=parser.parse(('class C {\n'+body+'\n}').encode()).root_node
 if root.has_error:return
 a=kids(root)
 if len(a)!=1 or field(a[0],'body')is None:return
 ms=kids(field(a[0],'body'))
 if len(ms)!=1 or not field(ms[0],'body'):return
 methods=[n for n in walk(field(ms[0],'body'))if n.type=='method_invocation']
 # Require the failure statement itself and the invocation to share their lexical beginning.
 methods=[n for n in methods if norm(tex(n)).startswith(norm(stmt)) or norm(stmt).startswith(norm(tex(n)))]
 if not methods:return
 inv=max(methods,key=lambda n:n.start_byte)
 if re.match('(?i)(assert|verify|expect|fail)',tex(field(inv,'name'))):return
 args=kids(field(inv,'arguments'))
 return readlit(args[0])if args else None
def witness(q,err):
 if not err:return {}
 x=arg(q)
 if not x:return {}
 a,b,c=atoms(x),atoms(err['expected']),atoms(err['actual'])
 missing=a-c;retained=a&c;violated=a-b
 return dict(input=x,before=sum(a.values()),absent_expected=dict(violated),absent_observed=dict(missing),
  retained=sum(retained.values()),preserve=bool(not violated and missing and retained))
def live(e,guards):
 return bool(e and any(site['kind']=='observed'for sites in guards[e]['sites'].values()for site in sites))
