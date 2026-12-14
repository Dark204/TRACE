"""Independent 208 post-ranking module. One failure, one ordered prefix. No file, labels or cross-bug data."""
import re,math
from ..pointwise import prompt_text
from .pair3 import masked
ARMS=('report','raw','order','no_stack','any_frame','any_method')
def parse(q):
 if '\nObserved error:\n' not in q or '\nProduction stack:\n'not in q:return [],set()
 err,stack=q.rsplit('\nObserved error:\n',1)[1].split('\nProduction stack:\n',1)
 names=re.findall(r'(?m)^\s*at\s+([\w.$<>]+)\s*\(',stack)
 return names,set(re.findall(r'[\w$]+',err))
def signature(e):return e.partition('(')[0].replace('#','.')
def emits(code,err):
 code=re.sub(r"""(?s)"(?:\\.|[^"\\])*(?:"|$)|'(?:\\.|[^'\\])*(?:'|$)|//[^\n]*(?:\n|$)|/\*.*?(?:\*/|$)""",' ',code)
 names=set(re.findall(r'\bthrow\s+new\s+(?:[\w$]+\.)*([\w$]+)\s*(?:<[^;()]+>)?\s*\(',code))
 return sorted(names&err)
def views(q):
 return {'test':masked(q),'nostack':q.rsplit('\nProduction stack:\n',1)[0]+'\nProduction stack:\n[not observed]'}
def pairs(order,q,values,arm):
 st,err=parse(q)
 if not st:return []
 head=order[:5];out=[]
 for i,a in enumerate(head):
  if signature(a)!=st[0]:continue
  if arm!='any_frame'and not emits(values[a]['code'],err):continue
  for j,b in enumerate(head[i+1:],i+1):
   if signature(a)==signature(b):continue
   if arm!='any_method'and signature(b) not in st[1:]:continue
   out.append((i,j))
 return out
