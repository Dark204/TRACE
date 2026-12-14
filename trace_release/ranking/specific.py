"""Test-dependent change in an antisymmetric relevance margin. No labels."""
from . import pair3
NULL='\n'.join(['Test method: [not observed]','Test execution context:','[not observed]','Observed failure statement:','[not observed]','Observed error:','[not observed]','Production stack:','[not observed]'])
def probe(doc,ref):
    return pair3.compare_prompt(NULL,doc,ref)
def adjusted_pairs(pairs,neutral):
    assert len(pairs)==len(neutral)
    result=[]
    for (i,j,x,y),(a,b,u,v) in zip(pairs,neutral):
        assert (i,j)==(a,b)
        result.append([i,j,x-u,y-v])
    return result
