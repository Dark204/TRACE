"""Shared method-identity rules for the unified-truth competitor comparison.

Fixed before any confirmation-set (roster51) scoring; the same functions are applied to every
method (TRACE, FlexFL, AutoFL) and to every truth source.

Canonical identity = (dotted class path, method name, erased simple parameter types)
  - TRACE descriptor  'pkg.Outer$Inner#name(Ljava/lang/String;[I)V' -> ('pkg.Outer.Inner', 'name', ('String', 'int[]'))
  - FlexFL / AutoFL   'pkg.Outer.Inner.name(java.util.Map<K, V>, int...)' -> ('pkg.Outer.Inner', 'name', ('Map', 'int[]'))
  - constructors: '<init>' (competitors write the simple class name); '<clinit>' kept as is
  - generics are erased; varargs '...' -> '[]'; package / outer-class qualifiers on parameter types are dropped
  - a competitor parameter that is a bare type variable (T, K, V, E, T1 ...) matches an erased TRACE type
    at that position only with the same array dimension (T[] ~ X[], T ~ non-array X); such matches are
    recorded as mode TYPEVAR, never silently merged with EXACT. The regex is a naming heuristic, not a proof
    that the name is a declared type variable, so every TYPEVAR match is listed for manual confirmation.
  - simple type names can merge distinct types from different packages; collisions() reports every
    canonical key that more than one distinct TRACE entity maps to, and such keys are flagged, not merged silently
  - a TRACE id without descriptor (BARE) is not matched by name; it must be resolved first
    (resolve_bare) and its status is kept.
"""
import re

PRIM = dict(I='int', J='long', Z='boolean', D='double', F='float', B='byte', C='char', S='short', V='void')
NON_METHOD = {'<clinit>'}  # identities that competitor method namespaces cannot express
TYPEVAR = re.compile(r'[A-Z][A-Z0-9]?(\[\])*')
_dims = lambda t: t.count('[]')


def _desc_params(d):
    out, i = [], 0
    while i < len(d):
        arr = 0
        while d[i] == '[':
            arr += 1; i += 1
        if d[i] == 'L':
            j = d.index(';', i); t = d[i + 1:j].split('/')[-1].split('$')[-1]; i = j + 1
        else:
            t = PRIM[d[i]]; i += 1
        out.append(t + '[]' * arr)
    return tuple(out)


def from_trace(e):
    """TRACE entity -> canonical key, or None for a BARE id (no descriptor)."""
    cls, rest = e.split('#', 1)
    m = re.match(r'([^(]+)\(([^)]*)\)', rest)
    if not m:
        return None
    return cls.replace('$', '.'), m.group(1), _desc_params(m.group(2))


def _erase(t):
    t = t.strip()
    while '<' in t:
        stripped = re.sub(r'<[^<>]*>', '', t)
        if stripped == t:
            raise ValueError("Invalid parameter type")
        t = stripped
    t = t.replace('final ', '').strip()
    dims = t.count('[]') + (1 if t.endswith('...') else 0)
    base = t.replace('...', '').replace('[]', '').strip()
    return base.split('.')[-1] + '[]' * dims


def _split_top(args):
    parts, depth, cur = [], 0, ''
    for ch in args:
        depth += (ch == '<') - (ch == '>')
        if ch == ',' and depth == 0:
            parts.append(cur); cur = ''
        else:
            cur += ch
    if cur.strip():
        parts.append(cur)
    return parts


def from_source(s):
    """FlexFL / AutoFL signature -> canonical key."""
    head, args = s.split('(', 1)
    args = args[:args.rindex(')')]
    cls, name = head.rsplit('.', 1)
    if name == cls.rsplit('.', 1)[-1]:
        name = '<init>'
    return cls, name, tuple(_erase(a) for a in _split_top(args))
