"""Frozen TRACE-N head reranker. No truth, training, file operations or network."""
import math


def inject(prompt, trigger):
    """Preserve the full original prompt, apart from one line in its query."""
    bits = trigger.split("::")
    if len(bits) != 2 or not all(x.strip() for x in bits) or len(trigger.splitlines()) != 1 or "\r" in trigger or "\n" in trigger:
        raise ValueError("expected a single failing test Class::method")
    tag = "\n<Query>: "
    prefix, found, query = prompt.partition(tag)
    if not found or not query.startswith("Test execution context:\n"):
        raise ValueError("expected TRACE original joint prompt")
    return prefix + tag + "Test method: " + bits[1] + "\n" + query


def rerank(original_order, executed, trigger, plans, score_one):
    """plans maps scored entities to original pointwise.make_plan outputs.
    score_one(full_N_prompt) -> (yes_logit, no_logit, yes_probability).
    Only plans needed in the originally scored and executed top five are required.
    Return a new full ranking and diagnostics. The input is not mutated.
    """
    ranking = list(original_order)
    if len(set(ranking)) != len(ranking):
        raise ValueError("duplicate candidate")
    hits = set(executed)
    slots = [i for i, e in enumerate(ranking[:5]) if e in hits and e in plans]
    scores, segments = {}, {}
    calls = 0
    for i in slots:
        method = ranking[i]
        plan = plans[method]
        length = plan["code_tokens"]
        if type(length) is not int or length <= 0 or not plan["chunks"]:
            raise ValueError("missing original code length or chunks")
        best_p = -1.0
        for j, chunk in enumerate(plan["chunks"]):
            if chunk.get("chunk_index", j) != j:
                raise ValueError("original chunk order required")
            prompt = inject(chunk["joint_prompt"], trigger)
            y, n, p = map(float, score_one(prompt))
            calls += 1
            if not all(map(math.isfinite, (y, n, p, y-n))) or not 0 <= p <= 1:
                raise ValueError("invalid logits or probability")
            if p > best_p:
                best_p = p
                scores[method] = y - n + math.log(length)
                segments[method] = j
    for i, method in zip(slots, sorted(scores, key=lambda e: (-scores[e], e)), strict=True):
        ranking[i] = method
    return dict(ranking=ranking, scores=scores, segments=segments, calls=calls)
