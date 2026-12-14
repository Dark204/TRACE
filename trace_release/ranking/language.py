"""Static input-equivalence evidence. Uses only literal operands of the same failing test
and source available in its scored execution. No application identifiers or gold labels.
Does not execute application code. Only the supported ASCII sublanguage of literal patterns
is interpreted. A failed/ambiguous analysis abstains."""
from .frame import *
from .shared import H
from functools import lru_cache
import warnings
lit=r'"(?:\\.|[^"\\])*"'
ident=r'[a-zA-Z_$][\w$]*'
strip=lambda s:lexer.sub(lambda m:' ' if m[0].startswith('/')else m[0],s)
def string(s):
 try:
  with warnings.catch_warnings():
   warnings.simplefilter('error')
   a=ast.literal_eval(s)
  if isinstance(a,str) and a.isascii():return a
 except Exception:pass
 return None
def operands(q):
 ctx=(q or '').partition('Test execution context:\n')[2].partition('\nObserved failure statement:\n')
 failed=ctx[2].partition('\nObserved error:')[0].strip()
 if not failed:return [],[]
 f=strip(failed).strip();prefix=strip(ctx[0]).rsplit(f,1)[0]
 def args(c):return [s for x in lexer.finditer(c)if x[0].startswith('"')and(s:=string(x[0]))]
 return args(f),args(prefix)
# Limit the recovery to a simple literal token grammar, not arbitrary Java regex features.
@lru_cache(None)
def patterns(src):
 c=strip(src)
 a=[]
 for m in re.finditer(r'\b('+ident+r')\s*=\s*Pattern\s*\.\s*compile\s*\(\s*('+lit+r')\s*\)',c):
  p=string(m[2])
  if not p or '\\'in p or '(?'in p or re.search(r'\)(?:[+*](?!\+)|\{)',p):continue
  try:r=re.compile(p,re.ASCII)
  except re.error:continue
  if not r.match(''):a.append((m[1],p))
 return a
@lru_cache(None)
def consumers(src):
 c=strip(src);out=[]
 for m in re.finditer(r'\b('+ident+r')\s*=\s*('+ident+r')\s*\.\s*matcher\s*\(',c):
  obj=m[1];v=re.escape(obj)+r'\s*\.\s*'
  # An iterative recognizer leaves normally on failure to take the next token.
  if not re.search(v+r'region\s*\(\s*'+v+r'end\s*\(',c):continue
  if not re.search(r'if\s*\(\s*!\s*'+v+r'lookingAt\s*\(\s*\)\s*\)\s*\{[^{}]*\bbreak\s*;',c):continue
  if re.search(v+r'(?:regionStart|end)\s*\(\s*\)\s*(?:[!=<>]=?|==)\s*'+v+r'regionEnd\s*\(',c):continue
  out.append(m[2])
 return out
@lru_cache(None)
def emitted_classes(src):
 c=strip(src);out=[]
 for m in re.finditer(r'\.\s*append\s*\(\s*('+lit+r')\s*\)',c):
  val=string(m[1])
  if not val:continue
  # A single class with a repeat operator supplied by the implementation itself.
  match=re.fullmatch(r'(\\[dDwWsS]|\[[^][]+\])([*+][+?]?)',val)
  if not match:continue
  try:re.compile(match[1],re.ASCII)
  except re.error:continue
  out.append((match[1],val))
 return out
def residual(p,text):
 r=re.compile(p,re.ASCII);end=0
 while end<len(text):
  m=r.match(text,end)
  if not m or m.end()==end:break
  end=m.end()
 return text[:end],text[end:]
def compare_args(form,pat,operands):
 # Two test arguments must have an aligned run of the same class but unequal multiplicities.
 # Both observed runs must be admitted by the emitted expression.
 runs=[re.findall('(?:'+form+')+',s,re.ASCII)for s in operands]
 for a,b in itertools.combinations(runs,2):
  if not a or len(a)!=len(b):continue
  for l,r in zip(a,b):
   if len(l)!=len(r)and re.fullmatch(pat,l,re.ASCII)and re.fullmatch(pat,r,re.ASCII):
    return dict(expr=pat,run1=l,run2=r)
def inspect(q,methods,texts):
 lit_now,prior=operands(q)
 if not lit_now:return {}
 grammar={};out={}
 for e,key in methods.items():
  src=texts[key]
  if 'compile' in src and 'Pattern' in src:
   for key0,p in patterns(src):grammar.setdefault((e.split('#')[0],key0),set()).add(p)
 for e,key in methods.items():
  src=texts[key]
  if 'lookingAt' in src:
   for k in consumers(src):
    ps=grammar.get((e.split('#')[0],k),set())
    if len(ps)!=1:continue
    p=next(iter(ps))
    for arg in lit_now:
     left,rest=residual(p,arg)
     if left and rest and left in prior:
      out[e]=dict(kind='prefix',pattern=p,argument=arg,left=left,rest=rest)
  if 'append' in src:
   for form,pat in emitted_classes(src):
    witness=compare_args(form,pat,lit_now)
    if witness:out[e]=dict(kind='multiplicity',**witness)
 return out
def decision(w):
 return bool(w and w['expected'] in ('null','false') and w['actual']not in ('null','false'))
