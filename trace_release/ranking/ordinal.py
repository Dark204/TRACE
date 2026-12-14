"""Implementation-vs-observation ambiguity. Constrain moves of a fixed permutation. No labels."""
from .timing import delta
def ranking(z):
 return z['top']+z['order'][5:]
def robust(a,b,rec,reverse=False):
 assert set(a)==set(b)and len(set(a))==len(b)==len(a)<=10
 x=rec['events']if rec else {}
 t=delta(rec);seq={e:i for i,e in enumerate(b)}
 h={e:(-v[3]if reverse else v[3])for e,v in x.items()}
 def can(j,i):
  return j in t and i in t and t[j]>t[i] and h[j]>h[i] and seq[j]<seq[i]
 # Positional constraints only, not the execution graph.
 pred={j:{i for i in a[:k]if not can(j,i)} for k,j in enumerate(a)}
 result=[];left=set(a)
 while left:
  j=next(i for i in b if i in left and not (pred[i]&left))
  result.append(j);left.remove(j)
 assert all(can(j,i)for k,j in enumerate(a)for i in a[:k]if result.index(j)<result.index(i))
 return result
