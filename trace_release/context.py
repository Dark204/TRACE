"""Build the three optional context views from the same buggy revision and failure."""
from collections import Counter, defaultdict
from dataclasses import replace
import gzip
import json
import re

from .pointwise import make_plan, query
from .ranking.shared import new_parser
from .ranking.unified_identity import from_source, from_trace
from .trace_rank import shortlist


def _read(folder, name):
    path = folder / name
    if path.is_file():
        return path.read_bytes().decode("utf-8")
    with gzip.open(folder / (name + ".gz"), "rt", encoding="utf-8", newline="") as f:
        return f.read()


def _compact(text):
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


def _tokens(text):
    pattern = r'''(?s)"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|//[^\r\n]*|/\*.*?\*/|[\w$]+|[^\s]'''
    return [t for t in re.findall(pattern, text) if not t.startswith(("//", "/*"))]


def _subsequence(short, long):
    remaining = iter(long)
    return bool(short) and all(t in remaining for t in short)


def _statement(body, offset):
    src = ("class Fixture {\n" + body + "\n}").encode()
    root = new_parser().parse(src).root_node
    row = offset + 1
    kinds = {"expression_statement", "local_variable_declaration", "return_statement",
             "throw_statement", "assert_statement"}
    matches = []

    def visit(node):
        if node.start_point.row <= row <= node.end_point.row:
            if node.type in kinds and not node.has_error:
                matches.append(node)
            for child in node.named_children:
                visit(child)

    visit(root)
    if not matches:
        return None
    stmt = min(matches, key=lambda n: (n.start_point.row != row, n.end_byte - n.start_byte))
    owner = stmt
    while owner is not None and owner.type != "method_declaration":
        owner = owner.parent
    block = owner.child_by_field_name("body") if owner is not None else None
    if block is None:
        return None
    prefix = _compact(src[block.start_byte:stmt.end_byte].decode())
    return "void failingTest() " + prefix, _compact(stmt.text.decode())


def _aligned_test(folder, trigger, fields):
    name = trigger.replace("::", ".")
    tests = {(r["snippet"], int(r["begin_line"])) for r in json.loads(_read(folder, "test_snippet.json"))
             if r["signature"].partition("(")[0] == name}
    logs = [b.partition("\n")[2] for b in re.split(r"(?m)^--- ", _read(folder, "failing_tests"))
            if b.partition("\n")[0].strip() == trigger]
    if len(tests) != 1 or len(logs) != 1:
        return None
    body, line = tests.pop()
    error = fields["observed_error"] or ""
    if not any(s.strip() in logs[0] for s in error.splitlines() if s.strip() and "[not observed]" not in s):
        return None
    frame = re.search(re.escape(name) + r"\([^):]+:(\d+)\)", logs[0])
    if not frame or "{" not in body:
        return None
    offset = int(frame[1]) - line
    if not 0 <= offset < len(body.splitlines()):
        return None
    if not _subsequence(_tokens(fields["test_context"])[:-1], _tokens("void failingTest() " + body[body.index("{"):])):
        return None
    anchor = _statement(body, offset)
    if anchor:
        return dict(fields, test_context=anchor[0], failure_statement=anchor[1])
    return None


def _bodies(folder, sources, members):
    lookup = defaultdict(set)
    for r in json.loads(_read(folder, "snippet.json")):
        sig = r["signature"]
        if "." in sig.partition("(")[0]:
            lookup[from_source(sig.replace("$", "."))].add((sig, r["snippet"]))
    counts = Counter(map(from_trace, members))
    expanded = {}
    for method in members:
        key = from_trace(method)
        choices = lookup.get(key, ())
        if key is None or counts[key] != 1 or len(choices) != 1:
            continue
        _, code = next(iter(choices))
        old, full = _tokens(sources[method]), _tokens(code)
        if old != full and _subsequence(old, full):
            expanded[method] = _compact(code)
    return expanded


def with_context(failure, fields, folder, tokenizer):
    """Retain the original candidates. Only a matching test can supply additional context."""
    aligned = _aligned_test(folder, failure.trigger, fields)
    if aligned is None:
        return failure
    members = shortlist(failure)[0][:10]
    bodies = _bodies(folder, failure.sources, members)
    prefix = "Test method: " + failure.trigger.split("::")[1] + "\n"
    if prefix + query(fields) != failure.query:
        raise ValueError("Test fields do not match the original failure")
    views = {}
    for key, text, code in (("body", fields, bodies), ("fixture", aligned, {}), ("joint", aligned, bodies)):
        plans = {}
        for m in members:
            if m not in code and text == fields:
                plans[m] = failure.plans[m]
                continue
            spec = dict(bug=failure.trigger, entity=m, code_text=code.get(m, failure.sources[m]), query_fields=text)
            plan = make_plan(tokenizer, spec)
            plans[m] = dict(code_tokens=plan["code_tokens"],
                            chunks=[dict(joint_prompt=c["joint_prompt"]) for c in plan["chunks"]])
        views[key] = dict(query=prefix + query(text), code=code, plans=plans)
    return replace(failure, matched=bodies, views=views)
