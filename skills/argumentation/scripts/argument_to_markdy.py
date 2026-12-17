#!/usr/bin/env python3
"""Turn an argument record (JSON) into a MarkdyScript scene that reveals the argument step by step.

Usage: python3 argument_to_markdy.py <record.json> <out.markdy> [--strict]

The record format is described in references/record-format.md. The script checks the record
first and prints every finding. With --strict a warning stops the run like an error.
"""
import json
import re
import sys

ROLES = {
    # role: (Markdy node kind, label prefix, glow colour or None)
    "thesis": ("end", "Thesis", "#2563eb"),
    "reason": ("step", "Reason", "#16a34a"),
    "warrant": ("panel", "Rule", None),
    "evidence": ("state", "Evidence", None),
    "example": ("optional", "Example", None),
    "objection": ("external", "Objection", "#f59e0b"),
    "answer": ("policy", "Answer", "#16a34a"),
    "test": ("test", "Open test", "#f59e0b"),
}
RELS = {
    # rel: (operator, edge label)
    "supports": ("->", "because"),
    "shown_by": ("->", "shown by"),
    "example_of": ("->", "for example"),
    "warrants": ("->", "since"),
    "attacks": ("~>", "but"),
    "undercuts": ("~>", "unless"),
    "answers": ("->", "answer"),
    "tests": ("~>", "test"),
}
DEFAULT_STEPS = [
    ("thesis", "The thesis", ["thesis"]),
    ("reasons", "The reasons that carry it", ["reason"]),
    ("backing", "What each reason rests on", ["warrant", "evidence", "example"]),
    ("objections", "The strongest objections", ["objection"]),
    ("answers", "The answer to each objection", ["answer"]),
    ("tests", "What could still change the result", ["test"]),
]
MAX_TEXT = 70
MAX_NEW_PER_STEP = 5
MAX_NODES = 20


def check(rec):
    errors, warnings = [], []
    nodes = rec.get("nodes", [])
    edges = rec.get("edges", [])
    ids = [n.get("id", "") for n in nodes]
    by_id = {n.get("id"): n for n in nodes}
    for n in nodes:
        nid = n.get("id", "")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", nid):
            errors.append(f"node id '{nid}' must start with a letter and use letters and digits only")
        if n.get("role") not in ROLES:
            errors.append(f"node {nid}: unknown role '{n.get('role')}' (allowed: {', '.join(ROLES)})")
        text = n.get("text", "")
        if not text:
            errors.append(f"node {nid}: empty text")
        if '"' in text:
            errors.append(f"node {nid}: text must not contain a double quote")
        if len(text) > MAX_TEXT:
            warnings.append(f"node {nid}: text has {len(text)} characters, more than {MAX_TEXT}; shorten it or split the claim")
    if len(set(ids)) != len(ids):
        errors.append("node ids must be unique")
    if rec.get("layout", "BT") not in ("BT", "LR", "TB", "RL"):
        errors.append("layout must be BT, LR, TB or RL")
    theses = [n for n in nodes if n.get("role") == "thesis"]
    if len(theses) != 1:
        errors.append(f"exactly one thesis is needed, found {len(theses)}")
    for e in edges:
        if e.get("rel") not in RELS:
            errors.append(f"edge {e.get('from')} -> {e.get('to')}: unknown rel '{e.get('rel')}' (allowed: {', '.join(RELS)})")
        for end in ("from", "to"):
            if e.get(end) not in by_id:
                errors.append(f"edge names unknown node '{e.get(end)}'")
    sources = {e.get("from") for e in edges}
    for n in nodes:
        if n.get("role") != "thesis" and n.get("id") not in sources:
            errors.append(f"node {n.get('id')} points at nothing; every node except the thesis needs one outgoing edge")
    answered = {e.get("to") for e in edges if e.get("rel") == "answers"}
    for n in nodes:
        if n.get("role") == "objection" and n.get("id") not in answered and not n.get("open"):
            warnings.append(
                f"objection {n.get('id')} has no answer; add one, or set \"open\": true to show it as unanswered on purpose"
            )
    if len(nodes) > MAX_NODES:
        warnings.append(f"{len(nodes)} nodes; more than {MAX_NODES} is hard to take in. Split into two diagrams")
    return errors, warnings


def build_steps(rec):
    nodes = rec["nodes"]
    if rec.get("steps"):
        return [(s["id"], s.get("caption", ""), list(s["show"])) for s in rec["steps"]]
    steps = []
    for sid, caption, roles in DEFAULT_STEPS:
        show = [n["id"] for n in nodes if n["role"] in roles]
        if show:
            steps.append((sid, caption, show))
    return steps


def render(rec):
    nodes, edges = rec["nodes"], rec.get("edges", [])
    by_id = {n["id"]: n for n in nodes}
    steps = build_steps(rec)
    out = [f'scene "{rec.get("title", "Argument")}" theme={rec.get("theme", "paper")} type=flowchart', f'layout {rec.get("layout", "BT")}', ""]
    for n in nodes:
        kind, prefix, _ = ROLES[n["role"]]
        tag = f' [{n["evidence"]}]' if n.get("evidence") else ""
        out.append(f'{kind} {n["id"]} "{prefix}: {n["text"]}{tag}"')
    out.append("")
    support = [n["id"] for n in nodes if n["role"] in ("reason", "warrant", "evidence", "example")]
    doubt = [n["id"] for n in nodes if n["role"] in ("objection", "answer")]
    tests = [n["id"] for n in nodes if n["role"] == "test"]
    if support:
        out.append(f'group support "Why it holds": {" ".join(support)}')
    if doubt:
        out.append(f'group doubt "Objections and answers": {" ".join(doubt)}')
    if tests:
        out.append(f'group checks "Open tests": {" ".join(tests)}')
    out.append("")
    shown, drawn = set(), set()
    for sid, caption, show in steps:
        new = [i for i in show if i not in shown]
        out.append(f'beat {sid} "{caption}":')
        out.append(f'  show {" ".join(new)} stagger=250ms')
        shown.update(new)
        for k, e in enumerate(edges):
            if k not in drawn and e["from"] in shown and e["to"] in shown:
                op, label = RELS[e["rel"]]
                out.append(f'  {e["from"]} {op} {e["to"]} "{e.get("label", label)}"')
                drawn.add(k)
        colours = {}
        for i in new:
            colour = ROLES[by_id[i]["role"]][2]
            if colour:
                colours.setdefault(colour, []).append(i)
        for colour, members in colours.items():
            out.append(f'  glow {" ".join(members)} color={colour}')
        out.append("")
    thesis = next(n["id"] for n in nodes if n["role"] == "thesis")
    out += ['beat close "The thesis, with reasons and answered objections":', f"  focus {thesis}", f"  glow {thesis} color=#2563eb", ""]
    out += [
        "player:",
        "  playback:",
        f"    autoplay {'true' if rec.get('autoplay') else 'false'}",
        "    loop false",
        "  controls:",
        "    seek true",
        "    speed true",
        '    speeds "0.5 1 2"',
        "    fullscreen true",
        "  interaction:",
        "    click_to_play true",
        "  chrome:",
        "    badge false",
        "    progress boundary",
        "",
    ]
    step_warnings = []
    seen = set()
    for sid, _, show in steps:
        new = [i for i in show if i not in seen]
        seen.update(new)
        if len(new) > MAX_NEW_PER_STEP:
            step_warnings.append(f"step '{sid}' reveals {len(new)} nodes at once; more than {MAX_NEW_PER_STEP}. Split the step")
    missing = [n["id"] for n in nodes if n["id"] not in seen]
    if missing:
        step_warnings.append(f"nodes never shown by any step: {', '.join(missing)}")
    return "\n".join(out), step_warnings


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    strict = "--strict" in sys.argv
    if len(args) != 2:
        print(__doc__)
        return 2
    with open(args[0], encoding="utf-8") as fh:
        rec = json.load(fh)
    errors, warnings = check(rec)
    scene, step_warnings = ("", [])
    if not errors:
        scene, step_warnings = render(rec)
    warnings += step_warnings
    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}")
    if errors or (strict and warnings):
        return 1
    with open(args[1], "w", encoding="utf-8") as fh:
        fh.write(scene)
    print(f"wrote {args[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
