---
name: peer-pitch-document
description: >
  Use when you must write a pitch, pre-read or proposal document for a leader of
  another team (a peer, not a boss), and the topic will later go to senior
  management, so the main risk is that the two teams are not aligned, not that
  the technology is wrong: "write the pre-read for the other team", "structure
  our proposal to the platform team", "how do I pitch this to a peer", "which
  part goes where", "prepare the alignment before the senior meeting". The
  result is a written document that works without a speaker, with at most 8
  action-title sections, a plan for one-to-one talks before the meeting, and
  an appendix. Not for slides unless the user asks for slides, not for a pitch to
  a boss or customer, not for the fair weighing itself (argument-analysis), not
  for the picture of the other team's situation (stakeholder-situation-brief),
  not for recording a decision (writing-adrs), and not for an RFC that collects
  comments on one design (writing-rfcs).
---

# Peer pitch document

A peer pitch is a written document for the leader of another team. It proposes
who owns which part of a shared problem. Later, senior management may decide.
Before that, the two teams must agree on the split. This skill structures the
document so that the other leader can read it alone, forward it, and recognise
their own view in it.

Pairs with two other skills:

- `stakeholder-situation-brief` builds section 2.
- `argument-analysis` weighs the options in section 6.

Use `text-writer` for plain wording.

## Where the structure comes from

The outline is a derived application of public sources. The sources are mostly
practitioner summaries, not studies. No source covers peer-to-peer internal
pitching directly. Treat the outline as a well-founded starting point, and adapt
it after the first real use.

| Idea | What the outline takes from it |
|---|---|
| Pyramid Principle and SCQA (Barbara Minto) | Answer first. Situation, Complication, Question, Answer. Groups that do not overlap and leave nothing out (MECE: mutually exclusive, collectively exhaustive). |
| Action titles, titles test, ghost deck | Every heading is a full sentence with a claim. Read only the headings: they must tell the whole story. Write the headings first. |
| Nancy Duarte, Resonate | Alternate "what is" and "what could be". End with a clear ask. |
| Fisher and Ury, Getting to Yes | Separate people from the problem. Talk about interests, not positions. Invent options for mutual gain. Use objective criteria. Know your BATNA (best alternative to a negotiated agreement). |
| Pre-wiring | Talk to people one to one before the meeting. This avoids surprises and shows objections early. Risk: people who are left out feel decided over. |

## The outline

Eight main sections and an appendix. Each heading is an action title: a full
sentence that makes a claim. The headings below show the pattern. Replace the
placeholders.

| # | Section (action title pattern) | Role | Content |
|---|---|---|---|
| 1 | "We recommend that Team A owns X and Team B owns Y; we ask for two decisions" | Answer first | One sentence of recommendation. The concrete asks, as a short list. |
| 2 | "Team A faces N pressures and has one answer of its own" | Situation, "what is" | The situation brief from `stakeholder-situation-brief`. End with: "Does this show your situation right? Please correct it." |
| 3 | "Three gaps have no owner today" | Complication | The real gaps that nobody owns yet. Each gap: what is missing, who feels it, evidence. |
| 4 | "The work splits into four parts with different owners" | Question and answer | How the thing splits into parts. For each part: a proposed owner. Frame it as "which part goes where". Never "we take over everything". Parts are MECE. |
| 5 | "Each team gains something and keeps what matters to it" | Interests | Per team: what it gains, what it keeps, what it gives up. Interests, not positions. |
| 6 | "Option B meets the shared criteria best; declining is the fallback" | Objective criteria | Options weighed against shared criteria. Short table here, full weighing in the appendix. Always include "do nothing / decline". It is also our BATNA. |
| 7 | "Three open questions decide the split" | The ask | The questions that only the other team (or a third party) can answer. For each: who decides, by when. |
| 8 | "A two-week joint test can settle the split before the senior meeting" | "What could be" | A small joint next step. Small, reversible, shared effort. |

Appendix:

- A. Figures and how certain they are (table: Figure, Source, Certainty).
  Certainty values: Documented, Their statement, Uncertain, Conflicting, Not
  confirmed. Every number in the main text appears here.
- B. The full option weighing (criteria, options, evidence, result). Use
  `argument-analysis` when the options are competing proposals.
- C. Sources.

If the topic needs fewer sections, drop one. Never add a ninth. Move extra
material to the appendix.

## Rules

1. Works without a speaker. The document will be forwarded to people who were
   not in the room. Define terms on first use. Do not rely on a verbal story.
2. At most 8 main sections. One claim per heading.
3. Start from their view. Section 2 comes before any solution of ours.
4. Frame as an ownership split, not as power. Ask "who is best placed to own
   this part?", not "who should be in charge?".
5. Plain language. Short sentences, common words, no idioms.
6. Titles test: copy only the headings into a list. A reader must understand the
   whole argument from that list. If not, rewrite the headings.
7. Write the headings first (ghost outline). Share it with one trusted reader
   before you write the body.
8. Separate people from the problem. Describe the problem, not the counterpart's
   faults. No blame.
9. Use shared criteria. Agree on criteria before you score options, or at least
   state them openly. Name the do-nothing option and what it costs each side.
10. Know the BATNA. Write down what we do if the other team declines. Keep it
    in the appendix or in private notes; do not use it as a threat.
11. Mark unverified numbers. Use the certainty values above.

## Pre-wiring plan

Pre-wiring means short one-to-one talks before the formal meeting. Benefit: no
surprises, early objections. Risk: people left out feel decided over, and
talks can look like back-room deals. Reduce the risk: tell everyone who will be
asked, keep the same message in every talk, and share the same document.

Template:

| Who | Question to ask | Before which date | Outcome (fill in after) |
|---|---|---|---|
| Counterpart leader | "Does section 2 show your situation right?" | `<date>` | |
| Their senior sponsor (if any) | "Which of the open questions in section 7 matter most?" | `<date>` | |
| Our own manager | "Can we offer the split in section 4?" | `<date>` | |
| A person who is affected but easy to forget | "What would you lose in this split?" | `<date>` | |

Rules for the talks: ask, listen, write down changes. Change the document after
each talk and name the change in a short change note.

## Steps

1. Write the section headings only (ghost outline). Run the titles test.
2. Build the situation brief (`stakeholder-situation-brief`). It is section 2.
3. List the gaps nobody owns. Check they are real: each has a witness or a
   document.
4. Split the work into parts. Check MECE: no overlap, nothing missing.
5. For each team, write interests: gains, keeps, gives up.
6. Define the criteria. Weigh the options, including decline. Use
   `argument-analysis` for competing proposals. Move the detail to the appendix.
7. Write the open questions with decider and date.
8. Design the small joint test.
9. Write section 1 last, so it matches the rest.
10. Fill the pre-wiring plan and run the talks. Update the document after each.
11. Run the checklist.

## Checklist

- [ ] At most 8 main sections, each heading is a full sentence with a claim.
- [ ] The headings alone tell the story (titles test).
- [ ] Section 1 contains the answer and the concrete asks.
- [ ] Section 2 uses their terms and asks them to correct it.
- [ ] Section 4 says "which part goes where"; no part is "we take everything".
- [ ] Section 4 parts do not overlap and nothing is missing.
- [ ] Section 6 includes the decline / do-nothing option.
- [ ] Every open question in section 7 has a decider and a date.
- [ ] Section 8 is small, joint and reversible.
- [ ] Every number is in the appendix table with source and certainty.
- [ ] The document is understandable without a speaker.
- [ ] No blame, no threat, no hidden BATNA used as pressure.
- [ ] A pre-wiring plan exists, with who, what question, and date.

## Common mistakes

| Mistake | Fix |
|---|---|
| Opening with our solution | Answer first in section 1, but build the view of the other side in section 2 before the details of our solution |
| Topic headings ("Background", "Options") | Action titles with a claim |
| "We take over everything" | Split into parts with named owners |
| Describing power ("who leads") | Describe ownership of parts and reasons |
| Hiding the decline option | Show it; it makes the other options credible |
| Scoring options with criteria only we chose | Agree or state criteria openly |
| Pre-wiring only the friendly people | Include the people who are affected most |
| More than 8 sections | Merge, or move to the appendix |

## Sources

- Barbara Minto, the Pyramid Principle: https://barbaraminto.com/concept
- Summary of the Pyramid Principle: https://managementconsulted.com/the-pyramid-principle/
- Storylining and deck structure, action titles, ghost deck: https://umbrex.com/resources/the-consulting-career-guide/storylining-and-deck-structure/
- Quality of consulting slides, titles test: https://deckary.com/blog/consulting-quality-slides
- Nancy Duarte, the secret structure of great talks: https://www.duarte.com/resources/secret-structure-great-talks/
- Fisher and Ury, six guidelines for Getting to Yes: https://www.pon.harvard.edu/daily/negotiation-skills-daily/six-guidelines-for-getting-to-yes/
- Pre-wiring: https://unwrittenbusinessguide.substack.com/p/pre-wiring-the-art-of-getting-stakeholder
- The downsides of pre-wiring: https://unwrittenbusinessguide.substack.com/p/the-downsides-of-pre-wiring

Limits: most sources are practitioner summaries. None covers pitching to a peer
team inside one organisation. The outline is a derived application.
