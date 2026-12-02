---
name: argument-analysis
description: Fair, sourced weighing of two or more competing proposals, designs, plans or teams' approaches that already exist, ending in a page that colleagues and every side can read, and in full mode a ranking of argument lines by cost (MinSum) with a sensitivity check. Use it whenever the user asks "what speaks for our approach and what for theirs", wants an argument analysis, a fair weighing of existing competing proposals before a decision, a comparison of two competing platforms, architectures, services or strategies, or needs a conflict between teams or owners turned into a neutral basis for a conversation, even if they do not say "argument analysis". Not for writing, querying or evaluating an existing argument graph in RelKnow (use relknow; this skill calls it for storage), not for a quick pros-and-cons list or a factual product comparison that needs no sources and no shared page, not for a single open question without competing options (use reframing), not for recording a decision already taken (writing-adrs), not for an RFC that collects comments on one proposal (writing-rfcs).
---

# Argument analysis

The deliverable is a comparison every side could read without objecting to how its
position is described. In full mode it adds a ranking that shows how much the result
depends on the weights. Winning the argument is not the goal. A one-sided analysis is
rejected the moment the other party reads it, and its correct points are lost with it.

This skill composes other skills. It calls `reframing` for the frame step, uses
`text-writer` for every summary, and can store the argument graph in relknow. When a
skill is not installed, do the step by hand and say so. Without a subagent tool, play
each role yourself one after another, and say on the page that one agent played all
roles.

## Light or full mode

Choose before you start, and tell the user which one you chose.

| Mode | When | Phases | Agents |
|---|---|---|---|
| light | little material, the user wants a basis for a discussion | 1-5, 9, 10, 11; one page; no scoring | up to 4 (readers, two reviewers) |
| full | sourced material on every side, a decision is due | all; two pages | up to about 14: 2-3 readers, one per conclusion for the strongest version, 4 judges, 2 reviewers |

## Workflow

Phases 2, 6, 7 and 9 spawn agents and run their agents in parallel. Run the phases in
order.

### 1. Question, options, material, missing voices

- Write the decision question in one sentence, for example "Should every product team
  run its own search index, or should one shared index serve all teams?"
- List the competing conclusions with ids `C1`, `C2`, ...: one per proposal, one split or
  combination, and "all continue without agreement". With two proposals that gives at
  least four. The last one is what happens when nobody decides; leaving it out makes the
  ranking look cleaner than reality.
- Name the sides. Side `A` is the side the user belongs to; `B`, `C`, ... are the others.
- List the material for each side: repos, design pages, tickets, announcements, slides.
  If a side has none, ask the user for links, or search the shared wiki and the ticket
  system. If nothing is found, say so on the page and tag every claim about that side
  `INFERENCE`.
- Name whose reasons are missing. Usually the owners of the proposals were not asked and
  their reasoning is not written down. State on the page which sides that applies to.

### 2. Collect evidence in parallel

Spawn one reader per body of material: one per side, plus one for the decision context
(memos, plans, roadmap pages). Give each reader a schema: claim, source (file and
section, page id, ticket), status label.

Use the same status scale for every side. The most common unfairness is comparing one
side's plan with another side's running system.

| Status | Meaning |
|---|---|
| built | runs in some environment; name which |
| prototype | code exists, not production quality |
| planned | written in a plan, ticket or design page, not built |
| proposed | someone suggested it, no plan yet |

Before you write "side B has no X", search side B's planning pages for X. If it is
planned, write "planned (source), not built".

### 3. Compare capability by capability

Build a table with one row per capability the options provide, one column per option,
and an "advantage" column. Choose rows from the material; for a gateway comparison they
might be identity, routing, rate limits, metering, pricing and audit. Always add the
deployment model, operations, maturity and cost. Then count the rows where the options
really overlap. The conflict usually sits in two or three rows, and the rest is
complementary. That count is often the most useful sentence of the whole analysis.

### 4. Check the frame

Invoke `reframing`. The default frame "A against B, one wins" is often wrong. Derive the
invariants from this case's material: statements every acceptable frame must still
explain. Reject a frame that only explains your own side.

Example from a different case, to show the shape only: two teams proposed a shared
search index and per-team indexes. The frame that held up split capabilities by who has
the knowledge to run them: the shared index owns crawling and storage, each team owns
its ranking. Invariants were "a team must change its ranking without a platform release"
and "auditors want one place to check data access". Do not reuse this answer; test it.

### 5. Atomic arguments with three labels

Write one claim per argument. Give each an id with the side prefix (`A1`, `B3`), `R1`
for a refinement (an argument that narrows another one), or `Q1` for an open question.
Each argument has three labels, and each says something different:

- **Status** (from phase 2) describes the capability the claim talks about.
- **Evidence tag** describes how the claim is known: `CHECKED` the analyst verified it
  in code, config or a running system; `DOCUMENTED` a written source states it, not
  verified; `EXPERT` a person said it; `INFERENCE` the analyst derived it; `OPEN`
  unresolved.
- **Strength** is for readers only and does not enter any cost: strong (sourced, decides
  something), medium (sourced, has a counterargument), weak (inference without a
  number).

### 6. Argument lines, strongest version, objections

An argument line `L1`, `L2`, ... is one step: an operator over 2 to 5 arguments that
produces one conclusion. Operators:

- `combine`: several independent reasons point the same way.
- `contrast`: a reason for one option shows a weakness of another.
- `apply`: a general rule plus a fact gives the conclusion.
- `generalize`: several cases give a rule.
- `resolve`: an apparent conflict between two arguments disappears under a distinction.

Example: `apply(A2 "ranking needs domain knowledge of each team", B1 "the shared index
already stores every document") -> C3 "shared storage, ranking per team"`.

Write two or three seed lines per conclusion. Then, in full mode, spawn one agent per
conclusion with one job: write the strongest honest version of that conclusion, with at
most two new lines and at most two new arguments. New arguments get the prefix `N` and a
checkable source, or the tag `INFERENCE`. This is where the weak options get their best
case. In user-facing text, call it "strongest version"; jargon such as "steelman"
confuses non-native readers.

Then write objections: for each conclusion, its two or three strongest counterarguments
as `contradicts` edges. Aim for the same number per conclusion and record the count. A
cost penalty that counts objections punishes the option you wrote the most objections
against. That is a fact about the analysis, not about the option.

### 7. Cost vectors from four model judges in different roles

Full mode only. Spawn four judges with fixed lenses: an evidence sceptic who trusts only
written sources, one judge per side who takes that side's view, and a neutral operator
who weighs running cost, team size and time to production. With three proposals, add one
side judge per extra proposal.

Each judge scores every line on four costs from 0 to 1, lower is better:

| Cost | 0 | 0.5 | 1 |
|---|---|---|---|
| uncertainty | every input is `CHECKED` or `DOCUMENTED` and the step clearly holds | half the inputs are inference or unconfirmed | the step depends on claims nobody can check |
| complexity | the conclusion needs one team and one change | two or three teams or interfaces must agree | many teams, deployments and interfaces |
| semantic drift | the conclusion restates what the inputs say | one step beyond the inputs | far beyond the inputs |
| effort | days to realise and nothing extra to run | months, or a new service to run | a large build plus permanent running cost |

Effort includes running cost. For "all continue without agreement", count a year of
running the parallel solutions and the later merge cost, or this option wins every
low-effort profile by construction.

Give every judge all lines in one prompt, so the scores are comparable. Use the median
per line and dimension, and keep each judge's sum: a wide spread means the line is
contested. The judges are one model in four roles, not four people. Never call them
independent.

### 8. Rank with MinSum and test the sensitivity

Full mode only. Read `references/scoring.md` for the formulas, the store-free default,
the relknow mapping and four checks. Rank every line with the weighted sum (MinSum) and
with Tchebycheff, under four weight profiles and three penalty levels: 24 runs. Report a
winner matrix, the best line per conclusion, the objection count per conclusion, and
every case where the winner flips, with the reason.

### 9. Write the pages, then review them

Write the page files with the section order in `references/share-check.md`. That file
is the only source for the order. Use a document when readers will edit or comment on it
as text, and an Artifact when it has interactive charts.

- Executive summary at the top. Add a recommendation only when the user asks for one or
  a decision is due. For a discussion basis, give the deciding questions and the options
  instead, and say why there is no recommendation.
- In full mode, the ranking goes on a second page. Both pages link to each other.

Then, before anyone else sees the pages, spawn two reviewers on the files, with the
prompts in `references/share-check.md`: access and privacy, tone and fairness. Apply
every must-fix finding. When you keep a flagged item, say why on the page.

### 10. Publish

Publish the reviewed pages. Tell the user to share all pages together, because they link
to each other.

### 11. Store

If a knowledge store or project memory is in use, store the conclusions, lines, costs
and the result there. Follow that store's own skill for the write protocol.

## Pitfalls seen in practice

- Comparing plan against built. Use the shared status scale from phase 2.
- Private sources on a shared page: memory keys, local paths, localhost links, the
  author's mail drafts, the author addressed as "you". Replace with links readers can
  open, or describe the source ("message by mail, <date>").
- Vendor prices from an offer under a non-disclosure agreement. Remove them, or write
  "on request".
- Wording about people instead of proposals, and questions about what someone knew. The
  findings table in `references/share-check.md` lists the usual cases and their fixes.
- Labels used before they are explained. Define every id in the first sentence that
  uses it.
- Agent output in another language than the page. Translate every text the page shows,
  including tooltips, and let a second agent check the meaning.
- A correction without its object. When a number or claim changes, say what it was and
  what it is now.

## Done means

- Every side described with the same status scale and with sources.
- Light mode: capability table, frame check, arguments with labels, both reviews applied,
  one page.
- Full mode, in addition: every conclusion has seed lines, strongest-version lines and
  objection edges; a winner matrix of 24 runs with named flip points; a second page.
- The limits box names which sides were not asked and, in full mode, says the costs are
  model estimates.
- Pages are shareable: no private sources, no abbreviations in the summaries.
