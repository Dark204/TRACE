import hashlib
from collections import Counter, defaultdict

def H(x):
    return hashlib.sha256(x.encode("utf8") if isinstance(x, str) else x).hexdigest()

def method(e):
    return e.partition("#")[2].partition("(")[0]

def new_parser():
    import tree_sitter_java
    from tree_sitter import Parser, Language
    return Parser(Language(tree_sitter_java.language()))
