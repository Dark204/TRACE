"""Single failing test, frozen N top-three. This function uses no labels or rankings from other bugs."""
from itertools import combinations
from math import log,isfinite

RULE = ("Given a failed Java test, decide whether the Document method explains the discrepancy "
        "between the expected behavior and the observed failure better than the reference method "
        "in the Query. Compare the actual operations and conditions, including earlier state changes. "
        "Do not rely on shared names alone. A method merely observing or reporting an error need not "
        "have caused it. Answer yes if the Document is the better explanation, otherwise no.")
PREFIX = '<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct provided. Note that the answer can only be "yes" or "no".<|im_end|>\n<|im_start|>user\n'
SUFFIX = '<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
ERR, STACK = '\nObserved error:\n', '\nProduction stack:\n'

def masked(query):
    ctx,sep,rest = query.rpartition(ERR)
    if not sep or STACK not in rest or '\nObserved failure statement:\n' not in ctx:
        raise ValueError('malformed failure fields')
    return ctx+ERR+'[not observed]'+STACK+'[not observed]'

def compare_prompt(query, doc, ref):
    return (PREFIX+'<Instruct>: '+RULE+'\n<Query>: '+query+'\nReference method:\n'+ref+
            '\n<Document>: '+doc+SUFFIX)
