from .rule import evidence,nominate
RULE2=('Which of two executed Java methods better explains the specific failed requirement? '
'The test and the differing outcomes are provided. Reason about the decision to apply an operation, '
'the input on which it was applied and the effect of the implementation. Decide where a mistake could '
'produce the observed result. Do not prefer a check or a caller just because of its role. '
'Answer yes if the Document explains the failure better than the reference method, and no otherwise.')
def proposals(records):
 val={e:evidence(ss)for e,ss in records.items()}
 def best(v):
  if not v:return None
  mx=max(v.values())
  ids=[e for e,d in v.items()if d==mx]
  return ids[0]if len(ids)==1 else None
 return dict(stable=best({e:min(r['seen'],r['swap'])for e,r in val.items() if min(r['seen'],r['swap'])>max(0.,r['blind'])}),
  direct=best({e:r['seen']for e,r in val.items()if r['seen']>0}))
