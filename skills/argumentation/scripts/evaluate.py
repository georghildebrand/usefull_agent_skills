#!/usr/bin/env python3
"""Two hand-checkable evaluations of an argument record (JSON).

Usage: python3 evaluate.py <record.json>

1. Grounded labelling (Dung): which nodes stand when only attacks count.
   in    = every attacker is out (a node without attackers is in)
   out   = at least one attacker is in
   undec = neither; this happens when attacks form a cycle
   Attack edges: attacks, undercuts, answers (an answer attacks its objection).
2. DF-QuAD strength (gradual semantics): a score from 0 to 1 per node, from its base score,
   its supporters and its attackers. Base scores are judgements, not measurements, so the
   script also shows how the thesis score moves when every base score moves by 0.2.
   Support edges: supports, shown_by, example_of, warrants. Edges of type tests are ignored.
"""
import json
import sys

ATTACK = {"attacks", "undercuts", "answers"}
SUPPORT = {"supports", "shown_by", "example_of", "warrants"}


def grounded(ids, attackers):
    label = {}
    changed = True
    while changed:
        changed = False
        for i in ids:
            if i in label:
                continue
            if all(label.get(a) == "out" for a in attackers[i]):
                label[i] = "in"
                changed = True
            elif any(label.get(a) == "in" for a in attackers[i]):
                label[i] = "out"
                changed = True
    return {i: label.get(i, "undec") for i in ids}


def aggregate(values):
    product = 1.0
    for v in values:
        product *= 1.0 - v
    return 1.0 - product if values else 0.0


def dfquad(ids, base, attackers, supporters):
    strength, active = {}, set()

    def score(i):
        if i in strength:
            return strength[i]
        if i in active:
            raise ValueError(f"cycle through {i}: DF-QuAD needs a graph without cycles")
        active.add(i)
        va = aggregate([score(a) for a in attackers[i]])
        vs = aggregate([score(s) for s in supporters[i]])
        v0 = base[i]
        if va == vs:
            result = v0
        elif va > vs:
            result = v0 - v0 * abs(vs - va)
        else:
            result = v0 + (1.0 - v0) * abs(vs - va)
        active.discard(i)
        strength[i] = result
        return result

    for i in ids:
        score(i)
    return strength


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    with open(sys.argv[1], encoding="utf-8") as fh:
        rec = json.load(fh)
    nodes = [n for n in rec["nodes"] if n["role"] != "test"]
    ids = [n["id"] for n in nodes]
    attackers = {i: [] for i in ids}
    supporters = {i: [] for i in ids}
    for e in rec.get("edges", []):
        if e["from"] not in attackers or e["to"] not in attackers:
            continue
        if e["rel"] in ATTACK:
            attackers[e["to"]].append(e["from"])
        elif e["rel"] in SUPPORT:
            supporters[e["to"]].append(e["from"])
    labels = grounded(ids, attackers)
    base = {n["id"]: float(n.get("base", 0.5)) for n in nodes}
    try:
        strength = dfquad(ids, base, attackers, supporters)
    except ValueError as err:
        strength = None
        print(f"DF-QuAD skipped: {err}")
    print(f"{'id':<8}{'role':<11}{'grounded':<10}{'base':<6}{'strength':<9}")
    for n in nodes:
        s = f"{strength[n['id']]:.2f}" if strength else "-"
        print(f"{n['id']:<8}{n['role']:<11}{labels[n['id']]:<10}{base[n['id']]:<6.2f}{s:<9}")
    thesis = next(n["id"] for n in nodes if n["role"] == "thesis")
    print(f"\nthesis {thesis}: grounded label = {labels[thesis]}")
    if strength:
        low = dfquad(ids, {i: (max(0.0, b - 0.2) if i != thesis else b) for i, b in base.items()}, attackers, supporters)
        high = dfquad(ids, {i: (min(1.0, b + 0.2) if i != thesis else b) for i, b in base.items()}, attackers, supporters)
        print(f"thesis strength = {strength[thesis]:.2f} (all other base scores -0.2: {low[thesis]:.2f}, +0.2: {high[thesis]:.2f})")
        unanswered = [n["id"] for n in nodes if n["role"] == "objection" and labels[n["id"]] == "in"]
        if unanswered:
            print(f"objections that still stand (no accepted answer): {', '.join(unanswered)}")
    print("\nThese numbers come from base scores that a person or a model chose. Report them as a check, not as a result.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
