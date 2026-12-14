"""Prediction code takes one ranking, one set of local guards, and observed scores."""
from math import isfinite
def nominate(head,e):
 if e is None:return head
 return ([e]+[m for m in head if m!=e])[:len(head)]
def evidence(scores):
 z={mode:y-n for mode,(y,n,p)in scores.items()}
 a,b,c=z['seen'],z['swap'],z['blind']
 # Necessary conditions for an actionable decision. Excess over the strongest placebo.
 m=a-max(0,b,c)
 return dict(**z,margin=m,flipped=b-max(0,a,c),net=a-max(0,c))
def decide(head,sites,results):
 d={e:evidence(scores)for e,scores in results.items()}
 h=sites['guards'];support=lambda e:len(h[e]['sites'])
 def choose(metric,multi=False):
  # Max of the worst-case contrast. No discretionary tie-break.
  qualified=[e for e in d if (not multi or support(e)>1)and d[e][metric]>0]
  hi=max((d[e][metric]for e in qualified),default=0)
  winners=[e for e in qualified if d[e][metric]==hi]
  return winners[0]if len(winners)==1 else None
 win=choose('margin')
 shared=choose('margin',True)
 def only(k):return nominate(head,k)
 new=only(win)
 return dict(v216=head,positive=only(choose('seen')),no_output=only(choose('blind')),excess=only(choose('net')),swap=only(choose('flipped')),contrast=new,
  inside=only(win if win in head else None),from_tail=only(win if win not in head else None),
  original_fields=new if sites['plain']==sites['error']else head,
  shared=only(shared),consensus=new if win==shared else head,
  closed=only(win if win in head and win in head[:5]else None))
