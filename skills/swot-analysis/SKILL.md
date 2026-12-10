---
name: swot-analysis
description: >
  Use when someone asks for a SWOT analysis (strengths, weaknesses,
  opportunities, threats), a TOWS matrix, or a "where do we stand and what
  should we do" assessment of a team, product, project, technology choice,
  market entry or proposal. Also use when a SWOT list already exists but has
  many generic items, mixes internal and external factors, cites no evidence,
  or ends without any action. Not for a fair comparison of two finished
  competing proposals (argument-analysis), not for questioning whether the
  question itself is right (reframing), not for recording a chosen option
  (writing-adrs), and not for a numeric forecast or financial model.
---

# SWOT analysis

A SWOT analysis sorts what is known about a subject into four boxes:
strengths and weaknesses (inside the subject), opportunities and threats
(outside it). The boxes are easy to fill. The value comes from what happens
around them: a stated decision, evidence for every item, a short ranked list,
and strategy options that join the boxes.

Studies of how SWOT is used report the same failures again and again. Lists
grow long (a 1997 study of 20 firms reported more than 40 items on average).
Nobody ranks the items or checks them. The result is not used in later
steps. Items depend on the opinion of the people in the room, so group bias
goes in unchecked. This skill adds the missing parts. Read
[references/sources.md](references/sources.md) for the studies behind these
statements and for what could not be verified.

## Modes

| Mode  | When                                                                             | Steps                                                     |
| ----- | -------------------------------------------------------------------------------- | --------------------------------------------------------- |
| Light | One subject, one reader, a short answer wanted                                   | 1, 2, 3, 4, 6, 7                                          |
| Full  | A costly or hard-to-undo decision, several stakeholders, or options that compete | 1 to 7, plus step 5, plus step 8 when its condition holds |

Say the mode and the reason in the first line. If the user asks for something
quick, use light mode and name the steps you left out. In full mode, name any
step you skip and why (step 8 has its own condition).

The report always follows [templates/swot-report.md](templates/swot-report.md).

## Steps

### 1. Fix the question

Write four lines before any factor:

* **Subject**: the thing under analysis. When the decision is a choice
  between options (move or stay, build or buy), the subject is **one option**
  (for example "the move to the managed service"). Run the analysis once per
  option that needs it; do not mix two options in one set of boxes. The status
  quo is the reference point and the "do nothing" line in step 6. It gets its
  own analysis only if it is also in doubt. A staged version of the same option
  (a pilot first, then the full change) is one option, not two.
* **Decision**: what the result will help to decide, and by when. If there is
  no decision, write `[Open]` and ask. A SWOT without a decision is a
  description, and you say so. Write the date as given ("this quarter"); an
  exact date that is missing goes to the Gaps table.
* **Horizon**: the time span the factors must matter in (for example, the next
  two quarters). If the user gave none, ask. If you cannot ask, choose one that
  fits the decision date and tag it `[Assumed]`.
* **Reference point**: what "strong" and "weak" are measured against: a named
  competitor, the alternative option, last year's baseline, or a stated
  requirement. For an option, the reference point is usually the status quo.
  A strength has no meaning without one.

### 2. Gather evidence before you sort

Collect facts first, from files, data, documents, tickets, logs and the
people who own them. Then sort. If you sort from memory, the boxes fill with
what sounds typical. If the user hands you the facts, take them as given, keep
their sources, and write "facts supplied by the user, not checked by me" in
the Not examined part.

Give every fact one tag, the same tags as in `architecture-study` and
`writing-adrs`:

| Tag                         | Meaning                                                                                                                                                                                                                                                               |
| --------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `[Source: <where>, <date>]` | You read it in a document, log, dataset, tracker or page. The date is the date of the source; if the source has none, use the day you read it and write "read <date>". Write dates as calendar dates (turn "last week" into a date, or write "last week" and say so) |
| `[Calc]`                    | Your own arithmetic from tagged inputs; show the inputs                                                                                                                                                                                                               |
| `[Assumed]`                 | A reading or guess; a reader may disagree. A statement from a person with no saved record is `[Assumed]` with the speaker's role named; a chat message that you can read is a `[Source]`. A statement with no named source is `[Assumed]` with "no source named"      |
| `[Open]`                    | Unknown; goes to the Gaps table in step 7                                                                                                                                                                                                                             |

Then give every fact a **confidence**:

| Confidence | When                                                                                                                                                                                                                                                                                      |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Firm       | A primary document, count or measurement that you read (or the user's source states) with a date, and that describes something that has already happened or is fixed                                                                                                                      |
| Medium     | A `[Source]` that is second-hand, undated and not read by you, an unsigned quote, a claim by the author of the thing (a README, a vendor page), a small sample or a prototype result, or a state that can change inside the horizon (a price, a preview status, a draft rule, a forecast) |
| Weak       | Every `[Assumed]`                                                                                                                                                                                                                                                                         |

A past count (issues so far, incidents last year) stays Firm. Only a state
that can still change inside the horizon gets a re-check line in the Gaps
table.

### 3. Sort with one test

Ask in this order:

1. **Is the fact about the subject, or about the world around it?**
   * About the subject (its people, assets, cost, design, price, known limits):
     internal. It is a **strength** if it helps against the reference point,
     a **weakness** if it hurts.
   * About the world (rules, markets, other parties, dates set by others,
     technology trends): external. It is an **opportunity** if it can help the
     subject, a **threat** if it can hurt the subject.
2. **If it is unclear, use the control test**: can the subject's own people
   change it, with what they already control, within the horizon? Yes means
   internal (hiring a person and rewriting your own code are internal). No
   means external (a vendor price you can only negotiate, a rule from a
   regulator, a rival's move). For a negotiable external fact, add
   "negotiable" to the fact.

For an **option**, the properties of that option count as internal: the
price quoted for the move, jobs the option cannot support, the effort to
migrate. Facts about the world are external: a regulator's deadline, the date
an old product loses support.

Two edge cases. The time and skills of the subject's own people are internal,
even when they change. A third-party component the subject could adopt is
external as a fact (what it covers, who maintains it); the choice to adopt it
is a strategy option for step 6.

A fact that fits two boxes is two facts. "Only two people know the old system"
is an internal weakness. "The old system loses vendor support in 14 months" is
an external threat. Write both, and link them. If you cannot split a fact this
way, drop it and list it in the Gaps table.

A strength that matters only if an opportunity arrives stays in the strength
box, and the link goes into step 6.

### 4. Cut and rank

Keep at most five items per box. For each candidate give two ratings:

* **Impact** on the decision:
  * **H**: if this fact were false or different, the decision would change.
  * **M**: it changes the plan, the cost or the order of work, not the decision.
  * **L**: a detail the reader may want to know.
* **Confidence** from step 2.

Give H to at most two items per box. Keep the highest impact, and break ties
with confidence. Move everything else to a parking list at the end; do not
delete it. A high-impact item with Weak or Medium confidence stays, and step 7
turns it into a check.

Every kept item passes three questions. Rewrite or drop the item if one fails.

1. **Specific**: could it be true for a different subject? "Good culture" fails.
   "Two of six engineers can restore the scheduler alone" passes.
2. **Compared**: a strength or weakness names the reference point from step 1.
   An opportunity or threat names the subject's exposure to it (who or what
   is affected, and by how much, if known).
3. **So what**: which part of the decision does it move, a≥≥nd in which direction?

### 5. Find the strongest case against your own list (full mode)

Group bias is the best-documented weakness of SWOT. Counter it before you
write strategies:

* For each of the top two items per box, write the evidence that would show it
  is wrong, and look for that evidence. The result goes into the
  "Evidence against the top items" table of the report.
* If several agents or reviewers are available, give each one a stakeholder
  view (for example customer, operator, finance) and let each fill its own
  four boxes from the same facts. Items that appear in one view only go to the
  parking list with the view named. Items that two views rate differently are
  listed as a disagreement, not averaged.
* If you work alone, write each view in turn and label the result "one
  author's reading of three views". Do not present it as three opinions.

### 6. Cross the boxes into strategy options

A SWOT without this step is a list. Build the TOWS matrix (Weihrich, 1982):
one cell for each pair of an internal and an external box.

|                | Opportunities                                         | Threats                                                                     |
| -------------- | ----------------------------------------------------- | --------------------------------------------------------------------------- |
| **Strengths**  | **SO**: use a strength to take an opportunity         | **ST**: use a strength to reduce a threat                                   |
| **Weaknesses** | **WO**: fix a weakness so an opportunity can be taken | **WT**: reduce a weakness that a threat would expose; or avoid the exposure |

Write at most three options per cell. Each option names the item IDs it
joins (for example `S2 + O1`), says in one sentence what the subject would do,
and carries the lowest confidence among its inputs. An option is a change the
subject makes. A step that only collects information ("ask the vendor in
writing") is not an option; it goes to the Gaps table. A cell that stays empty
stays empty and gets one line saying why.

Then add the option **do nothing**: the subject continues on its current path
unchanged. List which threats grow and which weaknesses get worse, each with
the item ID. Every other option must beat this baseline.

### 7. Write the report

Use the template. In light mode, leave out the parts marked "full mode"; do
not keep an empty heading. The parts, in this order:

1. **Question** (step 1).
2. **Recommendation** in 150 words or less: one to three plans built from the
   options of step 6, with the reason. A plan may join several options (name
   their TOWS cells). A recommendation may be conditional: name the check, who
   does it, and the date by which the choice is made. If the evidence does not
   support any recommendation, say that and name what is missing. Then one line,
   **What would change this**: the observation that would make you drop it.
3. **Factors** (the ranked table).
4. **Evidence against the top items** (full mode).
5. **Strategy options** (the TOWS table and "do nothing").
6. **Gaps**: every `[Open]` item, every fact that can change inside the horizon,
   and every high-impact item with Weak or Medium confidence, each with who can
   settle it and how. Information-gathering steps from step 6 go here too.
7. **Not examined**: sources, options, areas or stakeholders you did not look at
   (for example, an alternative you did not analyse), and facts you took from
   the user unchecked.
8. **Parking list**: the items you cut in step 4, and context facts that you
   could not turn into an item (for example, the size of the subject).

### 8. Weight by pairwise comparison (full mode, only if options compete)

Run this step only when two or more options score close together, the weights
decide the outcome, and you can name who gives the ratings. Rate the top items
against each other in pairs (the AHP method in the A'WOT hybrid of Kurttila et
al., 2000) and show how the ranking changes when each weight moves by one step.
The numbers come from judgement, so show them as a sensitivity check, never
as proof. If any condition fails, skip the step and write the reason in the
mode line.

## Quick reference

| Symptom in a draft                          | Fix                                                                               |
| ------------------------------------------- | --------------------------------------------------------------------------------- |
| More than five items in a box               | Step 4: rank and move the rest to the parking list                                |
| "Strong brand", "motivated team"            | Step 4, question 1: add the fact and the reference point, or drop it              |
| A weakness and a threat that read the same  | Step 3: split into an internal and an external fact, link them                    |
| The price of an option appears as a threat  | Step 3: properties of the option are internal                                     |
| No dates, no sources                        | Step 2: tag every fact; mark the rest `[Assumed]`                                 |
| A quote or a "preview" status rated as firm | Step 2: Medium, and add a re-check line to Gaps                                   |
| The list ends and nothing follows           | Steps 6 and 7                                                                     |
| Every item is rated high                    | Step 4: only the items that move the decision keep H                              |
| Only one person or one view filled it in    | Step 5                                                                            |
| The analysis is a year old                  | The result is a snapshot; rerun steps 2 to 4 when the horizon or a source changes |

## Anti-patterns

* **Brainstorm first, check never.** The boxes hold opinions that sound
  plausible. Evidence comes first, and every item carries a tag and a
  confidence.
* **Treating the boxes as a score.** Four items against three items says
  nothing. Only impact and confidence carry weight.
* **Two options in one set of boxes.** The same fact is a strength of one
  option and a weakness of the other. Run each option alone.
* **One analysis for every audience.** A subject has different strengths for a
  customer than for an operator. State the reference point, or split the
  analysis.
* **Using SWOT where the question is wrong.** If the boxes will not fill
  because "we do not know what we are deciding", stop and run `reframing`.

## Related skills

* `reframing`: run it first when the decision itself is unclear.
* `argument-analysis`: use it when the result is a contest between proposals
  and sides need a fair basis.
* `architecture-study`: use it when the subject is another team's proposal.
* `writing-adrs`: record the decision after the people have chosen. The tags
  match.
* `text-writer`: revise the final report if it reads dense.