---
name: architecture-study
description: >
  Use when another team sends a requirements document, design proposal or
  architecture strategy and your team must review it before a negotiation,
  a decision meeting or a build-or-reuse choice: "review this proposal",
  "write the architecture study", "who builds what", "what do we need to
  decide and by when", "is this strategy sound". Also use when a review
  already exists but says nothing about who can promise what, which decisions
  are open, or what could prove the recommendation wrong. Not for weighing two
  finished competing proposals against each other (argument-analysis), not
  for recording one decision (writing-adrs), not for drafting your own
  proposal for comments (writing-rfcs), and not for a code review.
---

# Architecture study

An architecture study turns someone else's proposal into four things a
decision meeting can use: who can promise what, which decisions are open and
by when, what we recommend, and which test could prove the recommendation
wrong.

Agents already find contradictions, wrong numbers and bypass paths in a
proposal without help. They usually miss the four things above. They mix up
what the reviewing team can deliver alone with what only another team or a
function such as Sales or Legal can decide. They state dates and assumptions as
facts. They never say what would change their mind. This skill adds that
structure. Spend few words on what the proposal already says well.

Use it with `reframing`. Reframing checks whether the question itself is the
right one; this skill turns the chosen frame into promises, decisions and a
plan. When the study finds that the proposal solves a different problem than
the evidence shows (for example, it adds a cache, but the slow pages come from
one query without an index), run `reframing` before writing the
recommendations.

## Modes

| Mode | When | Steps |
|---|---|---|
| Light | One proposal, one meeting, under a day of work | 1, 2, 3, 4, 7, 8, 9, 11 |
| Full | Several teams, a fixed date, or a decision that is hard to undo | all steps |

If the user asks for something quick, use light mode even when a full-mode
condition holds, and name the full-mode sections you left out. Say which mode
you use and why in the first line of the study. Aim for about 2,000 words in
light mode and 4,000 in full mode. Table text counts; the inventory appendix
and the source list do not. Put
detail into tables, not prose, and do not repeat a finding in several sections:
name it once and refer to it by its row.

## Evidence tags

Every claim, number and date in the study carries one tag. In a table, one
tag per cell that makes a claim is enough; when a whole row comes from one
source, an "Evidence" column for the row is enough.

| Tag | Meaning |
|---|---|
| `[Source: <doc, section or line>]` | Stated in a document you read |
| `[Calc]` | Your own arithmetic from tagged inputs; show the inputs |
| `[Assumed]` | Your reading or guess; a reader may disagree. A date computed from assumed durations is `[Assumed]`; show the chain |
| `[Open]` | Unknown; it appears as a question in step 9 |

A recommendation built on an `[Assumed]` claim says so in the same sentence.
These tags match the ones in `writing-adrs`, so decisions can move into ADRs
without rewriting.

## Steps

### 1. Frame and sources

Write one paragraph: purpose of the study, reader, meeting or decision date,
and your team's role. If an input is missing, such as the meeting date, write
`[Open]` and add it to the questions. In light mode, also name here the option
you expect to recommend, because step 3 classifies against it and step 6 is
not run. If the proposal solves a different problem than the evidence shows,
put the short reframing (see "If a named skill is not available") here too.
When you compute dates, state the calendar you assume ("Q2 = April to June"). Then list every source with version and date, and a
separate list of sources you know exist but did not read. A reader must see what
the study did not look at.

### 2. Inventory, contradictions, numbers

One table row per requirement: ID, the proposing team's wording unchanged,
goal it serves, defect. This table is the appendix of the study. The table of
step 3 refers to requirements by ID and does not repeat their wording. Defects worth naming: not testable, two
requirements in one, conflicts with another requirement, conflicts with an
internal standard, no goal. Convert every volume to one unit
(1 day ≈ 86,400 s ≈ 10⁵ s) and tag the result `[Calc]`. Keep this step short:
it is the part agents already do well.

### 3. Who can promise what

This is the core step. First say which option you classify against: "ours"
depends on what gets built. Use the option you are likely to recommend, name
it, and tag that choice `[Assumed]` until step 6 confirms it. Then classify
each requirement, not each theme:

| Class | Meaning | Example |
|---|---|---|
| **Ours** | Our team can deliver it alone | Store keys hashed |
| **Needs <team>** | Another delivery team must build or change something | The data team adds a schema version to each record |
| **Needs decision by <function>** | A person or function must decide first: Sales, Finance, Legal, Security, IT, license owner | Which calls are billed |

When the requirement is ours but we refuse it as written, for example because
it conflicts with an internal standard, write "ours, not as written" and give
the version we would promise. When one requirement mixes both, split it into
two rows: "R-11a limit
mechanism: ours" and "R-11b limit value: needs a decision by Sales".

The reason: a team can only promise its own behaviour. What we need from others
stays a demand until they promise it (Promise Theory, see
[references/methods.md](references/methods.md)).

For every requirement that is not **Ours**, write the interim promise: what our
team can promise alone until the other side delivers. A contribution that ships
inside another product's release reaches customers only when they upgrade.
Check the upgrade cycle and say how long the interim must hold.

Group requirements into themes. Show each theme as counts, and name the
requirements that are not ours: "Audit: 5 ours, 1 needs the data team (R-09),
2 need a decision by Legal (R-12, R-14)". Do not give a theme one label for its
"strictest" class: the classes are not a ranking, one hard requirement would
label the whole theme, and the label hides that most of it may be deliverable
now. If one requirement blocks a theme, consider making it a theme of its own.

### 4. Decision register

One row per decision the study depends on. Required columns:

| # | Decision | Options | Decider (one) | Consulted | Reversible? | Needed by | Status | Evidence |
|---|---|---|---|---|---|---|---|---|

- **Decider:** one person or function, never "the meeting" or "everyone". For
  a choice across teams, name the lowest role that both teams report to. If
  nobody knows who decides, propose a candidate tagged `[Assumed]`, and put
  "who decides" first in step 9.
- **Reversible?:** "two-way" if it can be undone cheaply later, "one-way" if
  not (data formats, contracts with customers, license models, anything
  customers install).
- **Needed by:** the latest date that still keeps fixed dates. In full mode,
  derive it in step 5. In light mode, write the fixed date it depends on, or
  `[Open]` if there is none; this cell does not need its own question.
- **Status:** decided, assumed (we work with it, not yet confirmed), or open.

Order the register: decided rows first (if any), then open one-way decisions
by "needed by", then the rest. One-way decisions with an early "needed by" are what the meeting
must spend its time on.

### 5. Dependencies and critical path (full mode)

Draw themes as a graph: an arrow from B to A means B must be settled before A.
Mark each edge as stated in a source or as your reading. With more than about
ten themes, also fill a theme-by-theme matrix; it shows loops that a drawing
hides. Then walk back from every fixed date (launch, billing start, contract
date) along the longest chain and write the resulting "needed by" into the
register. If a chain is longer than the time left, say so plainly: that date
cannot hold without cutting scope.

For a graph or timeline picture, use `archify`, a hand-drawn SVG, or a
Mermaid block in the Markdown source. For
current-state boxes and arrows, use `c4-architecture-diagrams`, and draw open
decisions with its open-risk tag, never as settled.

### 6. Options and criteria

List at least three options: the proposal as written, your alternative, and
"do nothing now" or an interim. Build one criteria table. Add a column "Separates
the options?": a criterion that every option meets is a must-have, not a reason
to choose. When the options are full proposals from two teams, hand over to
`argument-analysis` instead of building the table here.

### 7. Test that could prove the recommendation wrong

Name the main recommendation, then the cheapest observation that would refute
it. Prefer a replay of a real incident or real traffic over a new experiment.
Write two to four yes/no questions and what each outcome changes:

> Recommendation: keep the nightly batch import and add a data check, instead
> of the proposed rewrite to streaming. Test with the last three data
> incidents: (1) Did each bad record arrive in a batch that the check would
> have seen? (2) Would the check rules have flagged it before publication?
> (3) Did the one-day delay of the batch harm a customer in any of these
> incidents? Three yes: keep the batch with the check. Any no: the streaming
> rewrite moves to "demand now".

If two framings of the problem stay plausible, use the discriminating-test step
of `reframing`. In full mode, add a pre-mortem in the same section: "It is a
year later and this failed. Why?" Each answer that the study does not address
becomes a row in the register or a question.

### 8. Recommendations in four groups

| Group | Contains | Each item names |
|---|---|---|
| Decide now | Decisions in our own hands | The register row; an ADR with `writing-adrs` once the decision no longer rests on an `[Assumed]` claim or a pending test |
| Demand now | Things another team or function must decide or deliver | Who, by when, and the interim promise |
| Later | Choices that need data we do not have yet | Which data, and which step produces it |
| Open | Needs the user or their manager | The question and the options |

Never put another team's work under "decide now". "Approve the data team's
schema change" is a demand to the data team, not our decision.

### 9. Questions by stakeholder

Group open questions by who must answer: the proposing team, each function in
the register, your own team. Every `[Open]` tag appears here once, except an
`[Open]` in a date cell: a missing date needs no question of its own.

### 10. Roadmap (full mode)

A timeline in which each bar and date carries a tag: fixed dates `[Source]`,
everything else `[Assumed]`. Show the critical path from step 5. A roadmap is a
plan to discuss, not a commitment; say so on it.

### 11. Summary, review, publish

Write a summary of at most six points at the top: finding, guiding question,
decided, decide now, demand now, next steps. Revise all prose with
`text-writer`. Before anyone outside your team sees the study, check access and
tone with the share check in `argument-analysis`. Keep Markdown as the source.
If reviewers will comment, publish it as a page with comment threads, and
record each decision that falls in a thread in the register.

## If a named skill is not available

Do the step inline, briefly, and say so in the study:

- `reframing`: name the frame the proposal uses and one other frame that fits
  the evidence; state the observation that would tell them apart.
- `text-writer`: short sentences, one idea each, no figurative words, every
  term and abbreviation explained on first use.
- Share check of `argument-analysis`: (a) nothing the readers may not see, such
  as prices, people's names or internal IDs; (b) the proposing team's position
  is described so that team would accept the description.
- `writing-adrs`: context, decision, consequences, status "proposed".

## Output contract

The study contains these sections, in this order. The order follows how a
reader checks the result: what we promise, which choices exist, what depends
on what, then the decisions. Light mode leaves out the sections marked (full).

1. Mode and frame (step 1)
2. Summary (step 11)
3. What the proposal gets right: two to four points, so the proposing team
   finds its position described fairly
4. Who can promise what: table per requirement plus theme counts (step 3)
5. Options and criteria (full) (step 6)
6. Dependencies and critical path (full) (step 5)
7. Decision register (step 4)
8. Recommendations in four groups (step 8)
9. Test that could prove the recommendation wrong, and the pre-mortem in full
   mode (step 7)
10. Questions by stakeholder (step 9)
11. Roadmap (full) (step 10)
12. Inventory, contradictions and numbers (step 2), as an appendix
13. Sources read and not read (step 1)

## Common mistakes

| Mistake | Fix |
|---|---|
| Recommending that the meeting approve another team's work | Move it to "demand now" with that team as decider |
| A theme labelled with one "strictest" class hides that most of it is deliverable | Print counts per class and name the requirements that are not ours |
| "Ours" without saying which option it assumes | Name the option you classify against and tag it `[Assumed]` |
| Dates and sizing stated as facts | Tag every date and number; fixed dates need a source |
| Register rows without a single decider or without "needed by" | One decider; derive "needed by" from the critical path |
| No statement of what would change the recommendation | Step 7 is required in both modes |
| Questions only for the proposing team | Group questions by every decider in the register |
| Long inventory, short decisions | The inventory is an appendix; decisions and promises come first |
| Rewriting the proposing team's requirement text | Quote it unchanged; put your reading in a separate column |

## Related skills

- `reframing`: is the question right; discriminating tests between framings.
- `argument-analysis`: two finished competing proposals; share check before publishing.
- `writing-adrs`: one decision from "decide now" as a record.
- `writing-rfcs`: your own counter-proposal for comments.
- `c4-architecture-diagrams`: current-state diagrams with open-risk tags.
- `text-writer`: plain prose for the summary and the page.

Method background and sources: [references/methods.md](references/methods.md).
