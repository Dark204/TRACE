"""Selection after TRACE-205. No fold, labels, IDs, edits to code, cross-case data or I/O.
Inputs are the ranked eligible prefix, ordinary original method records and the exact 205 query.
See README.md for the record schema. Supply a precomputed Java syntax map or a Tree-sitter Java parser.
"""
from math import log,isfinite
from ..pointwise import prompt_text

def masked_text(query,e,val):
    off=val['pos']
    if off is None:return None
    entity,part=e.split('#',1)
    name,desc=part.split('(',1)
    src=val['seg'].encode('utf-8')
    if name.startswith('<') or src[off:off+len(name.encode())]!=name.encode():raise ValueError('bad name offset')
    changed=(src[:off]+b'targetMethod'+src[off+len(name.encode()):]).decode()
    return prompt_text(query,entity+'#targetMethod('+desc,changed)

def localize(head,values,syntax,query,score):
    """score(text) returns raw (yes, no[, probability]) or None for >4096 tokens."""
    order=list(head)
    if len(set(order))!=len(order)or len(order)>5:raise ValueError('distinct 205 prefix required')
    scores={}
    def read(e):
        if e not in scores:
            q=masked_text(query,e,values[e])
            result=score(q)if q is not None else None
            scores[e]=float(result[0])-float(result[1]) if result is not None else None
            if scores[e]is not None and not isfinite(scores[e]):raise ArithmeticError('nonfinite margin')
        return scores[e]
    def better(b,a):
        if values[a]['pos']is None or values[b]['pos']is None:return False
        x,y=read(a),read(b)
        if x is None or y is None:return False
        x0=values[a];y0=values[b]
        gap=(y+y0['shift'])-(x+x0['shift'])
        return x0['n']-x>y0['n']-y and gap>0 and gap+log(y0['length']/x0['length'])>0
    for pos,a in enumerate(order):
        info=syntax[a]
        if not info['ok'] or not(info['transparent']or info['temporary']):continue
        mentions={m for m,_ in info['invoked']}
        def support(c):
            return syntax[c]['ok']and syntax[c]['local'] and c.split('#',1)[1].split('(',1)[0]in mentions
        covered=any(support(c)for c in order[:pos])
        for b in head:
            j=order.index(b)
            if j<=pos or not syntax[b]['ok']or not syntax[b]['local']:continue
            if (covered or support(b))and better(b,a):
                order[pos],order[j]=b,a
                break
    return order

def from_source(head,values,query,tree_parser,score):
    """values[e] additionally has code (complete method) and selected (0-based index)."""
    from .read_role import syntax
    from .build_inputs import renaming
    v={e:dict(values[e])for e in head}
    s={e:syntax(tree_parser,v[e]['code'],e)for e in head}
    for e,row in v.items():
        row['pos']=renaming(tree_parser,e,row['seg'])[0]if row['selected']==0 else None
    return localize(head,v,s,query,score)
