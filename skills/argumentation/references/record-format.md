# The argument record

One JSON file holds the whole argument. The diagram and both evaluations are
computed from it, so a reader can change one box and render again. A complete
example is in `templates/argument-record.json`.

```json
{
  "title": "Should every team run its own search index?",
  "theme": "paper",
  "nodes": [
    {"id": "T",  "role": "thesis",    "text": "One shared index stores the documents; each team owns its ranking."},
    {"id": "R1", "role": "reason",    "text": "Storage is the same work for every team.", "base": 0.6},
    {"id": "E1", "role": "evidence",  "text": "Three teams store the same documents today.", "evidence": "documented", "base": 0.8},
    {"id": "O1", "role": "objection", "text": "One shared index is one point of failure."},
    {"id": "A1", "role": "answer",    "text": "The index runs with replicas in two regions.", "evidence": "planned"}
  ],
  "edges": [
    {"from": "R1", "to": "T",  "rel": "supports"},
    {"from": "E1", "to": "R1", "rel": "shown_by"},
    {"from": "O1", "to": "T",  "rel": "attacks"},
    {"from": "A1", "to": "O1", "rel": "answers"}
  ]
}
```

## Fields

**Top level**

| Field | Required | Meaning |
|---|---|---|
| `title` | yes | shown above the diagram; the question or the topic |
| `theme` | no | a Markdy theme; default `paper`; `auto` follows light or dark mode |
| `layout` | no | `BT` (default: thesis at the top, wide) or `LR` (thesis at the right, tall and narrow; fits a document column) |
| `nodes` | yes | the boxes |
| `edges` | yes | the arrows; an edge points from the supporting or attacking box to its target |
| `steps` | no | a custom order of the reveal (see below) |
| `autoplay` | no | `true` starts the animation without a click; default `false`, so the viewer starts and paces it |

**Node**

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | letters and digits, starts with a letter, unique (`T`, `R1`, `O2`) |
| `role` | yes | `thesis`, `reason`, `warrant`, `evidence`, `example`, `objection`, `answer`, `test` |
| `text` | yes | one claim as a full sentence, at most about 70 characters, no double quote |
| `evidence` | no | how it is known: `checked`, `documented`, `expert`, `inferred`, `planned`; shown in brackets after the text |
| `base` | no | base score from 0 to 1 for the strength check; default 0.5 |
| `open` | no | `true` on an objection that is left unanswered on purpose |

Exactly one node has the role `thesis`. Every other node has one outgoing edge.

**Edge**

| `rel` | From | To | Line | Label | Counts as |
|---|---|---|---|---|---|
| `supports` | reason | thesis or reason | solid | because | support |
| `warrants` | warrant | reason | solid | since | support |
| `shown_by` | evidence | reason, warrant or answer | solid | shown by | support |
| `example_of` | example | reason or evidence | solid | for example | support |
| `attacks` | objection | thesis, reason, evidence or answer | dotted | but | attack |
| `undercuts` | objection | reason | dotted | unless | attack |
| `answers` | answer | objection | solid | answer | attack on the objection |
| `tests` | test | any node | dotted | test | ignored by the evaluation |

An edge can carry its own `label` to replace the default word.

## Custom steps

Without `steps`, the reveal runs in the default order: thesis, reasons, what the
reasons rest on, objections, answers, tests. To show one reason with its
evidence at a time:

```json
"steps": [
  {"id": "thesis",  "caption": "The thesis",                         "show": ["T"]},
  {"id": "first",   "caption": "First reason: storage is shared",     "show": ["R1", "E1"]},
  {"id": "second",  "caption": "Second reason: ranking is local",     "show": ["R2", "E2", "X1"]},
  {"id": "doubts",  "caption": "The strongest objection, and the answer", "show": ["O1", "A1"]}
]
```

A step id is letters and digits. An arrow appears in the first step in which
both of its ends are visible. The generator adds a closing step that returns to
the thesis, and it warns when a node is never shown.

## Checks that the generator runs

Errors stop the run: more or fewer than one thesis, an unknown role or relation,
an edge to a node that does not exist, a node that points at nothing, a double
quote in a text.

Warnings are printed and the scene is still written (use `--strict` to stop on
them): a text longer than 70 characters, an objection without an answer that is
not marked `open`, more than five new boxes in one step, more than twenty boxes.

## Mapping to other formats

- Abstract argumentation: nodes are arguments, attack edges are the attack
  relation; support edges and scores are dropped.
- Argdown: `supports`, `shown_by`, `example_of` become `+`; `attacks` and
  `answers` become `-`; `undercuts` becomes `_`.
- Toulmin: see `models.md`.
