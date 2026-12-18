---
name: stakeholder-situation-brief
description: >
  Use when you must prepare a negotiation, a proposal or a first conversation
  with a peer leader of another team, and you want to show the other side's
  situation fairly before you show any solution of your own: "what pressures
  does the other team face", "build a page about their situation", "start from
  their view", "stakeholder picture", "situation brief". Also use when a draft
  of a proposal opens with our solution and the other team has not yet seen its
  own situation described. Output is one picture (pressures in, goals out, their
  own answer below) plus two appendices (details; figures with certainty). Not for
  weighing two finished competing proposals (argument-analysis), not for a full
  review of their written proposal (architecture-study), not for a SWOT of our own
  team (swot-analysis), and not for the pitch itself (peer-pitch-document, which
  reuses this brief as its section 2).
---

# Stakeholder situation brief

A situation brief shows the situation of the other team, as that team would
describe it. It is written before any proposal. The goal is a page that the
counterpart could read and say: "Yes, this is my situation."

Why this works: a proposal that starts with our solution makes the other side
defend. A page that starts with their pressures and goals makes the other side
correct details. Correcting details is a cooperative act. It also shows us early
where we misunderstood them.

## Inputs

Collect what the counterpart said in their own words:

- meeting notes, call transcripts, chat threads, mails
- documents they wrote (plans, requirements, status pages)
- statements about them made by third parties (lowest weight)

Sort every item into one of three piles before you draw anything:

| Pile | Meaning | Example |
|---|---|---|
| Their statement | They said it, we heard or read it | "We must serve three customers by the end of the quarter." |
| Document | Written in a document we can cite | A plan that lists the dates |
| Our inference | We concluded it ourselves | "So they probably lack capacity." |

Our inference never goes into the picture as a fact. Either find a source, or
leave it out, or mark it `Uncertain` in the figures table.

## The picture

Layout, from left to right:

- Center: the counterpart (one box with their team name and role).
- Left, in red: the pressures that come in. Arrows point toward the center.
  Each pressure is one box: a short name plus two short lines of explanation.
- Right, in green: the goals they pursue. Arrows point away from the center.
  Each goal is one box in the same style.
- Below the center, dashed box: their own proposed answer. This is the thing
  they offer or plan to do. It is not our solution.

Size: 5 to 8 pressures and 4 to 6 goals. Fewer than 5 pressures usually means
we have not listened enough. More than 8 means we have not grouped them. Merge
pressures that have the same cause.

Title: the title states the finding, not the topic.

- Good: "Six pressures meet Team A at once; a shared service is its answer"
- Bad: "Situation of Team A"

Use the counterpart's own words for names and terms. If they say "deployment",
do not write "instance". When they correct a word, replace it everywhere:
in the picture, in the appendix, and in the figures table.

Two versions are useful:

1. Animated HTML for screens: glowing chevrons move along the arrows on the
   left and right lanes. Respect `prefers-reduced-motion`: with that setting the
   chevrons stand still. A starting file is in
   `references/picture-template.html` (neutral placeholders only).
2. Static version (SVG or PNG) for documents and mails. Same content, no motion.

Do not add our solution to the picture. Not even as a small hint. If you feel the
urge, you are mixing this brief with the pitch.

## Appendix A: in detail

One bullet per pressure and one bullet per goal. Each bullet gives the reason
behind the box: what happens, who feels it, and where we learned it.

Example bullet (all names are placeholders):
- Pressure "Fixed delivery dates": Team A has promised Product X to three
  customers. Their statement, planning call. A missed date means a contract
  review.

## Appendix B: figures and how certain they are

Every number in the picture must appear in this table. A number that is in the
picture but not in the table is a defect.

| Figure | Source | Certainty |
|---|---|---|
| Example: "12 deployments" | Their status page | Documented |

Certainty values (use exactly these five):

| Value | Meaning |
|---|---|
| Documented | A document we can cite states it |
| Their statement | They said it; no document yet |
| Uncertain | We estimate it, or sources are thin |
| Conflicting | Two sources give different values |
| Not confirmed | Often repeated, but no document and no owner confirms it |

Never state an unverified number as a fact. A count that everybody repeats but
no document confirms gets `Not confirmed`, and the picture says "about" or leaves
the number out. Show conflicting values side by side in the table.

## Tone

Write it so the counterpart could read it and agree.

- No blame. Describe pressures as facts of their situation, not as failures.
- No demands and no direct address ("you should"). Third person: "Team A".
- No judgement words ("unfortunately", "still not").
- End with a request to correct: "Does this show your situation right? Please
  correct anything that is wrong or missing."
- Test: read each box aloud as if the counterpart sits next to you. Change any
  line that would make them wince.

## Steps

1. Collect sources and sort them into the three piles.
2. List all pressures and goals as plain sentences. Group by cause.
3. Choose 5 to 8 pressures and 4 to 6 goals. Name each with their words.
4. Write two short lines for each box.
5. Add their own answer as the dashed box.
6. Write the finding title.
7. Write Appendix A and Appendix B. Check that every picture number is in B.
8. Run the checklist below.
9. Send it to the counterpart, or to someone who knows them, with the request
   to correct it. Update the page with their corrections and keep a short
   change note.

## Checklist

- [ ] The title states a finding.
- [ ] 5 to 8 pressures, 4 to 6 goals, one dashed box for their answer.
- [ ] Every box uses their wording.
- [ ] Nothing in the picture comes from our own inference only.
- [ ] Every number appears in Appendix B with a source and a certainty value.
- [ ] No unverified number is stated as a fact.
- [ ] No blame, no demand, no direct address.
- [ ] Our own solution is not drawn anywhere.
- [ ] The animated version stops moving under `prefers-reduced-motion`.
- [ ] A static version exists for documents.
- [ ] The page asks the reader to correct it.

## Common mistakes

| Mistake | Fix |
|---|---|
| Mixing their statements with our conclusions | Sort sources first; mark inferences or drop them |
| Numbers without a source | Put the number in Appendix B, or remove it |
| Drawing our solution instead of their situation | Keep our solution for the pitch; the dashed box is their answer only |
| Using our terms ("instance") where they use theirs ("deployment") | Use their term everywhere; replace after a correction |
| Topic title ("Situation of Team A") | Write the finding ("N pressures meet X; Y is their answer") |
| Too many boxes | Merge boxes with the same cause |
| A tone that reads as an accusation | Describe the pressure, not who caused it |
| Treating a repeated number as fact | Label it `Not confirmed` |

## Reuse

The finished brief becomes section 2 of a pitch: see `peer-pitch-document`.
When the other team's own proposal needs a full review first, use
`architecture-study`. When two finished proposals compete, use
`argument-analysis`.
