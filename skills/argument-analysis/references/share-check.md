# Page structure and share check

This file is the only source for the section order of the pages.

## Page 1: the analysis

1. Header: the question, a one-sentence answer, the material used, which sides' owners
   were not asked, and an invitation to add missing arguments as comments.
2. Executive summary in three short paragraphs. Then either a recommendation (who does
   what, next steps), or, for a discussion basis, the deciding questions and the options,
   with one sentence on why there is no recommendation.
3. Short summary: five to seven points, each a bold core sentence and then short
   sentences. No abbreviations. People and documents are introduced with their role.
4. Capability table, with one legend line that explains every label or code used in it
   (status labels, advantage marks, requirement numbers from the sources).
5. Frame check: the current frame, the pressure on it, alternative frames with a
   verdict, the invariants, the best frame, a path diagram.
6. Target picture, if one exists: domain boundaries drawn, open decisions numbered on
   the diagram and explained below it.
7. Counterarguments to the recommendation or to the leading option. What it costs each
   side and what each side keeps, marked as a proposal for the conversation.
8. Arguments for each side, each with its evidence tag and strength.
9. Argument tree.
10. What is at stake for each side under each scope option.
11. Limits box.
12. Questions that decide the matter, and one cheap experiment the sides run together.
13. Sources the readers can open.

## Page 2: the ranking (full mode)

1. Executive summary: every conclusion explained in one line, what was scored and how,
   the result, the gap between the best lines, when the winner flips, the limits, and a
   recommendation if page 1 has one.
2. What MinSum and Tchebycheff compute, the profiles and the penalty.
3. Winner matrix (profile × mode × penalty), with the full order on hover.
4. Derivation graph: arguments, lines, conclusions. A thicker line means a cheaper line.
5. Cost table per line: four dimensions, sum, objection count, judge spread, and the
   judges' reasons on demand.
6. New arguments from the strongest-version step.
7. What is robust, where the result flips, the limits.
8. Method.

Put the conclusion id (`C1`, `C2`, ...) on every chart mark, so identity never depends
on colour alone. Use one categorical colour per conclusion and check it for colour-vision
deficiency.

## Reviewer prompts

Run both reviewers on the finished page files. Give each a schema of findings:
`file, exact_text (copied from the file, occurring once), problem, severity (must_fix |
should_fix | nit), suggested_text`. With exact text you can apply each finding as a
replacement that must match exactly once.

**Access and privacy.** "These pages go to colleagues inside the company. Every side of
the comparison may read them. Readers cannot open the author's private notes, memory
store, laptop, local tools or private mail. They can open the shared wiki, the ticket
system and the code host. Find:

- references readers cannot open (memory keys, local paths, localhost links,
  tool-internal ids);
- private content (the author addressed as 'you', mail drafts, personal notes);
- confidential numbers (vendor prices under a non-disclosure agreement, customer volumes);
- jargon that blocks understanding.

Check embedded data blocks too."

**Tone and fairness.** "Find:

- sentences that put any side or its author in a bad light;
- sentences that mock a prototype or imply bad faith or politics;
- estimates stated as facts;
- wording a member of another side would reject as unfair;
- claims that overstate how much of the author's own side is built."

## Findings that come up almost every time

| Finding | Fix |
|---|---|
| "politically the core point" | "the most important open point about scope" |
| "X exceeds its mandate" | "X goes beyond <scope>; who owns this scope is not decided" |
| "if <person> wins" | "if the proposal takes over" |
| "<person> is right in two points" | "two points speak for the proposal" |
| "one commit, two competing architectures" | "concept repo with two prototypes for two variants" |
| the author's estimate tagged as an expert statement | tag it `INFERENCE`: "own estimate, not confirmed by the vendor" |
| "four independent judges" | "four model judges in different roles; the sides were not asked" |
| "did <person> know about it?" | "does the memo apply to it, and how?" |
| "a cheap experiment with their prototype" | "a joint experiment with their team, about half a day (estimate)" |
| "our platform has exactly what they lack" | "has or plans much of what they lack, not all" |
| a link to a second page that is still private | keep the link and add "shared together with this page" |
