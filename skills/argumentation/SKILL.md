---
name: argumentation
description: >
  Use when someone wants to build, check or present one line of argument for a
  thesis: "what is our argument for X", "prepare the argumentation for the
  meeting", "argument map", "argument diagram", "Argumentationsskizze",
  "Toulmin", "which objections will come and how do we answer them", or wants an
  argument shown step by step as an animated diagram. Produces an argument
  record (thesis, reasons, evidence, examples, objections, answers, open tests),
  runs two hand-checkable evaluations, and renders an animated diagram with
  Markdy as a self-contained page and a GIF. Not for weighing two or more
  competing proposals against each other with a ranking (use argument-analysis),
  not for checking whether the question itself is the right one (use reframing),
  and not for a plain pros-and-cons list that needs no diagram.
---

# Argumentation

The deliverable is one argument that a critical reader can follow and test: one
thesis, the reasons that carry it, what each reason rests on, the strongest
objections with an answer to each, and the tests that could still change the
result. It is delivered as a record (data), a short evaluation, and an animated
diagram that reveals the argument one step at a time.

An argument that hides its objections is not fair to the reader, and it does not
survive the first question in the meeting. In persuasion research, messages that
name the other side and answer it did better than one-sided messages, and
messages that name the other side without answering it did worse; the effects
are small (`references/presentation.md`). So every objection in the diagram has
an answer, or is marked as open on purpose.

## What this skill does not claim

- The evaluation numbers are computed from base scores that a person or a model
  chose. They are a consistency check, not a measurement of truth. A thesis
  labelled `in` is "not defeated by the attacks that were written down", not
  "true".
- The record holds what the analyst entered. An argument that nobody wrote down
  is missing, and its absence is not a weakness of the other side. Say which
  material was read.
- The evidence that argument maps improve reasoning comes from students who
  learned to build maps. No study found tested decision makers who read a
  finished map. Say "this makes the structure visible", not "this is proven to
  convince".
- A model that extracts an argument from a text makes errors on support and
  attack relations. Show the record to a person who knows the material before
  it leaves the room.

## Workflow

Do the steps in order. Steps 1 to 4 need no tools.

### 1. Fix the thesis and the audience

Write the thesis as one full sentence that someone could deny. "Shared index"
is a topic; "One shared index stores the documents, and each team owns its
ranking" is a thesis. Note who will read the diagram and what they decide.

If the user has two or more competing proposals and wants them ranked, stop and
use `argument-analysis`. This skill argues for one thesis.

### 2. Collect the parts

Read the material and write one claim per item, each as a full sentence. Give
every item a role:

| Role | What it is | Linking word |
|---|---|---|
| `thesis` | the claim the argument is for | |
| `reason` | why the thesis holds | because |
| `warrant` | the general rule that lets a reason count | since |
| `evidence` | what shows that a reason is true | shown by |
| `example` | one concrete case | for example |
| `objection` | a reason that the thesis or a reason is false | but |
| `answer` | what replies to an objection | answer |
| `test` | a check that could still change the result | test |

Tag evidence with how it is known: `checked` (verified in a system or a
source you opened), `documented` (a written source says it), `expert` (a person
said it), `inferred` (you derived it), `planned` (not built yet). Never invent
a number or a source. A reason without evidence stays in the record, tagged
`inferred`.

`references/models.md` explains the models behind these roles (Toulmin, the
standard structures, argumentation schemes with critical questions, the German
school scheme) and when to use which.

### 3. Reconstruct fairly and find the objections

- State the other side's position so well that its holder would accept the
  wording. Then list the points of agreement. Only then write objections.
- For each reason, ask the critical questions of its scheme
  (`references/models.md`). Each question that has no answer is an objection or
  an open test.
- Name the attack type of each objection: it denies the thesis (`attacks` the
  thesis), denies a reason or evidence (`attacks` that node), or accepts the
  reason and denies that it supports the thesis (`undercuts` the reason).
- Add a hidden premise only when the argument does not work without it, and
  mark it as added by you.

### 4. Check the structure by hand

- One claim per box, full sentence, no "because" inside a box.
- Every word that carries weight in the thesis appears in a reason (nothing
  appears in the conclusion that no premise mentions).
- Reasons that only work together are one linked group: write them as one
  reason with a warrant. Reasons that each give support alone stay separate.
  Test: delete one; if the other still supports the thesis, they are separate.
- At most about four new boxes per step and about twenty boxes per diagram.
  These limits are a working rule derived from working-memory research, not a
  tested result for argument diagrams.

### 5. Write the record and evaluate it

Write the record as JSON (`references/record-format.md`, example in
`templates/argument-record.json`). Then:

```bash
python3 scripts/evaluate.py record.json
```

It prints two things (`references/evaluation.md`):

- the grounded labelling: which boxes stand when only attacks count. The thesis
  must be `in`. An objection that is `in` has no accepted answer.
- a strength score per box (DF-QuAD) and how the thesis score moves when all
  base scores move by 0.2. If the verdict changes inside that range, say so.

### 6. Render the animated diagram

One-time setup in the skill's `scripts/` folder (versions are pinned in
`package.json`; `--ignore-scripts` keeps install scripts from running):

```bash
cd scripts && npm install --ignore-scripts
```

Then, from that folder:

```bash
markdy() { node node_modules/@markdy/cli/dist/index.js "$@"; }   # see the pitfall on `npx markdy` below
python3 argument_to_markdy.py record.json argument.markdy   # record -> scene, with checks
markdy lint argument.markdy                                 # syntax check
node build_html.mjs argument.markdy argument.html           # one page, no network needed
node record_gif.mjs argument.html argument.gif              # GIF for documents and chat
markdy render argument.markdy --out argument.svg --no-open  # still picture of the end state
```

Look at the result before you hand it over: open the page, or read one frame of
the GIF as an image. The default layout puts the thesis at the top and grows
wide; for a document column set `"layout": "LR"` in the record, and split a
record with more than about twelve boxes into two diagrams. `references/markdy.md` has the syntax subset, the mapping
from roles to Markdy node kinds, the pitfalls (one of them: `npx markdy` can
print nothing and do nothing, so call the file with `node`), and why `build_html.mjs` exists
(Markdy's own `--offline` output is a still picture, and its animated output
loads the renderer from the internet).

### 7. Hand over

Give the reader, in this order: the thesis in one sentence, the animated
diagram, the evaluation in two lines with its limits, and the open tests. Name
who was not asked. Offer the record file, so that the reader can change a box
and render again.

## Order of the reveal

Default order, one step each: thesis, reasons, what the reasons rest on,
objections, answers, open tests, then the thesis again. Use the `steps` field of
the record to change it, for example to show one reason with its evidence at a
time. Keep earlier boxes visible. The viewer paces the steps: the page waits for
a click, and it has a seek bar and a speed choice. Set `"autoplay": true` in the
record only for an unattended screen.

## Common mistakes

| Mistake | Fix |
|---|---|
| The thesis is a topic or a question | One full sentence that can be denied |
| Two claims in one box ("A, and therefore B") | Split; the arrow carries the "therefore" |
| Objections left out to look stronger | Add them, each with an answer or marked open |
| An objection with no answer shown without comment | Answer it, or set `"open": true` and say why |
| Colour as the only sign of a role | The script puts the role word in front of every label |
| A number or a source that no material contains | Remove it, or tag the claim `inferred` |
| The score reported as "the argument is 78% true" | Report it as a check that depends on base scores |
| A wide diagram shrunk into a document column until nobody can read it | Set `"layout": "LR"`, and split the record: reasons in one diagram, objections and tests in a second |
| A zoom or camera move on every step | Leave the camera still; the reveal and a glow are enough |
| Flow lines written outside a `beat` in the scene | Markdy draws flows only inside beats |

## Files

- `references/models.md`: the models and when to use them
- `references/evaluation.md`: attack types, grounded labelling, DF-QuAD, limits
- `references/presentation.md`: diagram rules and the evidence behind them
- `references/record-format.md`: the JSON record
- `references/markdy.md`: Markdy subset, mapping, pitfalls, outputs
- `templates/argument-record.json`: a complete example
- `scripts/`: `argument_to_markdy.py`, `evaluate.py`, `build_html.mjs`, `record_gif.mjs`
