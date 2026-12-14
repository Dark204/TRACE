from .shared import Counter
import re, ast
from decimal import Decimal, InvalidOperation
from functools import lru_cache
def observed(q):
 err=(q or '').partition('Observed error:')[2].partition('Production stack:')[0]
 # Take a complete pair on a line, never a truncated or multiline guess.
 for row in err.splitlines():
  m=re.search(r'expected:<(.*?)> but was:<(.*)>\s*$',row,re.I)
  if not m:continue
  a,b=m.groups()
  # Remove JUnit annotations only if left AND right outside both markers agree.
  us=[re.fullmatch(r'(.*?)\[(.*)\](.*)',v)for v in (a,b)]
  if all(us) and us[0][1]==us[1][1] and us[0][3]==us[1][3] and 'ComparisonFailure' in err:
   a,b=[''.join(u.groups())for u in us]
  if a==b:continue
  i=0
  while i<min(len(a),len(b)) and a[i]==b[i]:i+=1
  j=0
  while j<min(len(a),len(b))-i and a[-j-1]==b[-j-1]:j+=1
  return a,b,i,j
 return None
NUM=r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?'
token=re.compile(r'''(?<![\w.])(?P<Q>["']?)(?P<num>'''+NUM+r''')(?P=Q)(?![\w.])''')
def numpair(a,b,i,j):
 # Require a single lexical item, with the entire surrounding context preserved.
 for x in token.finditer(a):
  if x.start()>i or x.end()<len(a)-j:continue
  v=b[x.start():len(b)-(len(a)-x.end())];y=token.fullmatch(v)
  if not y:continue
  try:
   if Decimal(x['num'])==Decimal(y['num']):return 'type' if bool(x['Q'])!=bool(y['Q']) else 'numeric'
  except InvalidOperation:pass
 return ''
lexer=re.compile(r'''//[^\n\r]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*' ''',re.X|re.S)
@lru_cache(None)
def props(src):
 lits=[];ss=[];end=0
 for match in lexer.finditer(src):
  lit=match[0];left=src[end:match.start()];ss.append(left);end=match.end()
  if lit.startswith('/'):ss.append(' ');continue
  ss.append(lit)
  if re.search(r'(?:\breturn|\.\s*(?:append|write|print|println|add)\s*\(|\b(?:append|write|print|println|add)\s*\(|\+)\s*$',left):
   try:v=ast.literal_eval(lit)
   except Exception:continue
   if isinstance(v,str)and v:lits.append(v)
 c=''.join(ss)
 # Classification vs lossy conversion distinguish two non-injective transformations.
 digit=bool(re.search(r'\bboolean\s+\w+\s*\(',c) and (re.search(r'\bisDigit\s*\(',c) or (re.search(r'\bcharAt\s*\(',c) and re.search(r"""[<>]=?\s*'[0-9]'|'[0-9]'\s*[<>]=?""",c))))
 narrow=bool(re.search(r'\b(?:double|float|Double|Float|BigDecimal)\b',c)and re.search(r'\(\s*(?:long|int|short|byte)\s*\)|\.(?:long|int|short|byte)Value\(',c) and re.search(r'\b(?:toString|valueOf|append|write|print|println|format|add)\s*\(',c))
 return sorted(set(lits)),digit,narrow
def witnesses(q,methods,store):
 t=observed(q)
 if not t:return {}
 a,b,i,j=t;num=numpair(*t);emit={};category=[]
 for e,key in methods.items():
  lits,digit,narrow=props(store[key])
  # A new copy of the fragment must intersect the changed region in the actual value.
  # Require an unchanged copy as an internal alignment control (over-production).
  extra=[s for s in lits if a.count(s)>0 and b.count(s)>a.count(s)and any(k.start()<len(b)-j and k.end()>i for k in re.finditer(re.escape(s),b))]
  if extra:emit[e]=extra
  if (num=='type' and digit)or(num=='numeric'and narrow):category.append(e)
 return dict(expected=a,actual=b,left=i,right=j,channel=num,emission=emit,conversion=category)
def nominate(w):
 if not w:return []
 return sorted(set(w['emission'])|set(w['conversion']))
def apply(head,cand):
 if len(cand)!=1:return head
 return (cand+[e for e in head if e not in cand])[:len(head)]
