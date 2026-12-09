# Methods behind the architecture-study steps

Read this file when a step needs more depth, or when a reader asks where a rule
comes from. Each entry says which step it supports and what to take from it.
Use the methods as sources of questions and table columns, not as full
workshops: a full ATAM evaluation takes several days, an Event Storming session
needs a room of people.

| Method | Step | What to take from it | Source |
|---|---|---|---|
| Promise Theory (Burgess) | 3 | A team can only promise its own behaviour. What it needs from others is a demand until they promise it. This is the reason for the three classes. | markburgess.org/promises.html |
| System-of-systems view (Kopetz) | 3, 5 | Parts owned by other organisations cannot be forced, only given reasons to take part. Specify the interfaces you rely on exactly. | Kopetz, *System-of-Systems Complexity*, 2013 |
| Conway's law; Team Topologies | 3, 5 | Systems follow the communication paths between teams. Check that the path a requirement needs exists. Team Topologies names interaction modes: collaboration costs more than "X as a service". | melconway.com; teamtopologies.com/key-concepts |
| DDD strategic design, context mapping | 3, 6 | Words for the relation at one interface: customer-supplier, conformist, anticorruption layer, published language. These describe interfaces, not who decides; keep them in a separate column from the three classes. | contextmapper.org/docs/context-map |
| Requirements quality (ISO/IEC/IEEE 29148) | 2 | Characteristics of a good requirement: necessary, unambiguous, complete, singular, feasible, verifiable, correct, conforming. Use them as defect names. | iso.org/standard/72089.html |
| EARS templates | 2 | Sentence patterns for requirements. Use them to diagnose vague requirements, not to rewrite the other team's text. | alistairmavin.com/ears |
| Impact mapping | 2 | Goal, actor, impact, deliverable. A requirement with no path to a goal is a defect. | impactmapping.org |
| Back-of-the-envelope estimates | 2 | Put a unit on every number; 1 day ≈ 10⁵ s; peaks are often 3–5 times the daily average. | any capacity planning text |
| Decision records, one-way and two-way doors | 4 | Record decisions; spend review time on decisions that are hard to undo. | adr.github.io; Amazon shareholder letter 2016 |
| DACI | 4 | One approver per decision. Others are contributors or are informed. | atlassian.com/team-playbook/plays/daci |
| Advice process (Harmel-Law) | 4, 11 | Anyone may decide after asking those affected and the experts; the decision is recorded. Useful for "consulted" in the register. | martinfowler.com/articles/scaling-architecture-conversationally.html |
| Cynefin (Snowden, Boone) | 4, 7 | Decide per question whether to analyse it (complicated) or to probe it with a small test (complex). | *A Leader's Framework for Decision Making*, HBR 2007 |
| Real options, assumption mapping | 4, 8 | For each open decision: what would trigger it, and what waiting costs. Sort assumptions by importance and by evidence. | infoq.com/articles/real-options-enhance-agility |
| Near decomposability (Simon) | 5 | Cut themes where coupling is weak; strong coupling belongs inside one theme. | Simon, *The Architecture of Complexity*, 1962 |
| Design structure matrix (DSM) | 5 | A theme-by-theme matrix shows dependency loops that a graph drawing hides. | dsmweb.org |
| Critical path, Mikado method | 5, 10 | Walk back from fixed dates along the longest chain; a chain longer than the time left means the date cannot hold. | mikadomethod.info |
| ATAM, quality attribute scenarios | 6 | Write the most important qualities as scenarios with a stimulus, a response and a measure. Use a light version: a utility tree of the ten scenarios that matter. | SEI ATAM collection, sei.cmu.edu |
| Wardley mapping | 6 | Evolution stage per component (genesis, custom, product, commodity) as an extra column when the question is build or reuse. | learnwardleymapping.com |
| Unit economics, FinOps | 6 | When the study must choose a billing or metering unit: does the unit follow cost, follow value, give a predictable bill, and can both sides measure it the same way? | finops.org/framework/capabilities/unit-economics |
| Consumer-driven contracts | 8 | Ask early for a one-page contract sketch: fields, units, owner, change rule. Contract tests come later in the build. | martinfowler.com/articles/consumerDrivenContracts.html |
| Fitness functions | 8, 10 | For each must-have, say how it will be checked automatically later; these checks become gates on the roadmap. | *Building Evolutionary Architectures*, Ford, Parsons, Kua |
| Pre-mortem (Klein) | 7 | Assume the plan failed a year from now and list why. Unaddressed reasons become register rows or questions. | hbr.org/2007/09/performing-a-project-premortem |
| Risk storming, STRIDE | 7 | Risks per box and arrow of the C4 diagram; for metering and audit, tampering and repudiation matter most. | riskstorming.com |
| arc42, C4 | 5, 11 | arc42 is a checklist of what an architecture description contains; C4 gives the diagram levels. | arc42.org; c4model.com |

## Why the skill does not label a theme with its "strictest" class

Labelling a theme with the strictest class of its requirements follows the
high-water-mark idea from security labels. It has known problems:

- One hard requirement marks the whole theme, so after a while most themes
  carry the strictest label and the label no longer separates anything.
- It hides how much of the theme is deliverable now.
- The classes are not a ranking of effort or time: a decision by Sales can
  take ten minutes, a change by another team can take a year.
- A theme that is "ours" can still wait on a stricter theme upstream.

Step 3 handles this by keeping the class per requirement and printing counts
per theme. If one requirement blocks a theme, consider splitting it into its
own theme.
