from .contrast import *
import itertools
call=re.compile(r'(?:(\b[\w$.]+)\s*\.\s*)?\b(append|write|print|println|add)\s*\(\s*$')
def steps(src):
 groups={}
 for l in lexer.finditer(src):
  if l[0][0]not in "'\"":continue
  m=call.search(src[:l.start()])
  if not m:continue
  try:lit=ast.literal_eval(l[0])
  except Exception:continue
  if lit:groups.setdefault(m[1]or 'this',[]).append((lit,l.start(),l.end()))
 return groups
def matches(src,w):
 a,b,i,j=w['expected'],w['actual'],w['left'],w['right']
 if not i or not j:return []
 found=[]
 for obj,g in steps(src).items():
  for (p,_,start),(s,end,_) in itertools.combinations(g,2):
   if p==s or not a[:i].endswith(p) or not a[-j:].startswith(s):continue
   # Complete frame boundaries repeat at least once in the excess output.
   if s+p not in b[i:len(b)-j] or b.count(p)<=a.count(p) or b.count(s)<=a.count(s):continue
   if b.count(p)-a.count(p)!=b.count(s)-a.count(s):continue
   receiver=(re.escape(obj)+r'\s*\.\s*')if obj!='this'else ''
   if not re.search(receiver+r'\b(?:append|write|print|println|add)\s*\(\s*[\w$]',src[start:end]):continue
   found.append([obj,p,s])
 return found
