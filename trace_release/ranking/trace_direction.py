"""Prediction interface. No labels, fixes, inter-test statistics or model calls."""
from .semantics import explain
from .contrast import apply
from .shared import H
def rank_case(query,scored_methods,order210):
 """query is the original single failing test query, scored_methods maps executed, scored
 JVM entities to Java source. order210 is its ordered active window, without fallback tail."""
 head=list(order210)
 if not 0<=len(head)<=10 or len(set(head))!=len(head)or not set(head)<=set(scored_methods):
  raise ValueError('Bad active window')
 if not head:return [],{}
 store={};mp={}
 for e,s in scored_methods.items():
  k=H(s);store[k]=s;mp[e]=k
 evidence=explain(query,mp,store)
 return apply(head,sorted(evidence)),evidence
