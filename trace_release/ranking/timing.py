"""Only the order of occurrences in the same single failing execution. No labels."""
import math
from array import array
H=array('d',[0.])
def lr(N,n,j):
 assert 1<=n<=j<=N
 if n==N:return 1.
 while len(H)<=N:H.append(H[-1]+1/len(H))
 v=H[N]-H[N-j]
 if n==1:return v
 avg=1-(N-j+1)/(j-1)*(H[N]-H[N-j+1])
 return (v+(n-1)*max(0.,avg))/n
def delta(row,reverse=False):
 if not row:return {}
 N=row['sum']
 assert sum(x[2] for x in row['events'].values())==N
 out={}
 for e,(a,b,n,*_) in row['events'].items():
  assert 1<=a<=b<=N and 1<=n<=b-a+1
  j=N+1-a if reverse else b
  out[e]=math.log((1+lr(N,n,j))/2)
 return out
