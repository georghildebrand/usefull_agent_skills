# Models of argument structure

Each model below answers a different question. Use the one that fits; the record
format of this skill can hold all of them.

| Question | Model |
|---|---|
| What does one step from a fact to a claim need? | Toulmin |
| How do several premises work together? | serial, linked, convergent, divergent |
| Is this kind of reason good enough here? | argumentation schemes with critical questions |
| How do I lay out a written argument for a general reader? | the German school scheme |
| Is the discussion itself fair? | pragma-dialectics |

## Toulmin: one step in detail

Six elements:

- **Claim**: the statement being argued for.
- **Grounds** (data): the facts the claim rests on.
- **Warrant**: the general rule that lets the grounds count for the claim. It is
  often unstated.
- **Backing**: what certifies the warrant, needed when the warrant alone does
  not convince.
- **Qualifier**: how strongly the claim holds ("probably", "in most cases").
- **Rebuttal**: the conditions under which the claim does not hold. Some
  teaching sources use "rebuttal" for "counterargument plus reply". This skill
  uses the first meaning: an exception condition. A counterargument is an
  `objection`.

Usual layout: grounds on the left, an arrow to the claim on the right, the
qualifier next to the claim, the warrant under the arrow, the backing under the
warrant, the rebuttal under the claim.

Mapping to the record: claim = `thesis` or `reason`, grounds = `evidence`,
warrant = `warrant`, backing = `evidence` that points at the warrant, qualifier =
a word inside the claim text, rebuttal = `objection` with `undercuts`.

Known limit: scholars do not agree on how to identify a warrant, so two analysts
can lay out the same text differently. Write the warrant down only when the step
from grounds to claim is not obvious to the audience.

## Four basic structures

- **Serial**: a chain. A supports B, B supports C.
- **Linked**: premises that only support the conclusion together.
- **Convergent**: premises that each support the conclusion alone.
- **Divergent**: one premise supports two conclusions.

Test for linked against convergent: delete one premise. If the rest still gives
some support, the premises are convergent. Textbook tests can disagree on the
same argument, so when the verdict is unclear, record the choice and say so.

In the record: convergent premises are separate `reason` nodes. Linked premises
are one `reason` with a `warrant` (or a second premise) that points at it.
Conventions from the literature that are worth keeping: number the statements,
mark premises you added with a letter, draw reasons against a conclusion with a
dotted line.

## Argumentation schemes and critical questions

A scheme is a common, defeasible pattern of reasoning. Each scheme comes with
critical questions. An argument that fits a scheme is defeated when a critical
question is asked and not answered. Use the questions to find objections and
open tests.

**Expert opinion.** Premises: E is an expert in the field of statement A; E
asserts A. Conclusion: A is true. Critical questions:

1. Expertise: how credible is E as an expert source?
2. Field: is E an expert in the field that A is in?
3. Opinion: what did E assert that implies A?
4. Trustworthiness: is E personally reliable as a source?
5. Consistency: is A consistent with what other experts assert?
6. Backup evidence: is E's assertion based on evidence?

**Position to know.** Premises: a is in a position to know whether A is true; a
asserts A. Conclusion: A may plausibly be taken to be true. Ask the same kind of
questions: was the person really in that position, and are they reliable?

**Sign.** Premises: A is true in this situation; B is generally true when its
sign A is true. Conclusion: B is true here. Critical questions: how strong is the
link between the sign and what it signifies? Are there other events that would
account for the sign more reliably?

**Analogy.** Critical questions: is the statement true in the first case? Are
the two cases similar in the respects that matter?

For other common patterns (consequences of an action, a causal claim, an
example, popular opinion) no verified wording of the standard critical questions
was available when this file was written. Ask the plain questions instead, and
do not present them as quotations from a scheme catalogue:

- Consequences: how likely is the consequence, how large, and what else follows?
- Cause: does the cause come first, is there another cause, is the link only a
  correlation?
- Example: is the case typical, and are there counterexamples?
- Popular opinion: do the people who hold the view have a reason to know?

## The German school scheme (erweiterte Argumentation)

A layout used in German-language teaching, good for a general reader because the
linking words carry the structure:

1. **These** (thesis): the claim.
2. **Argument**, linked with "weil" (because).
3. **Beleg / Stützung** (evidence, support), linked with "denn" (since).
4. **Beispiel** (example), linked with "wie" or "zum Beispiel" (for example).
5. **Folgerung** (conclusion), linked with "daher" (therefore): the thesis again,
   now as a result.

A free argument sketch puts the base claim in the centre or at the top, draws a
branch per support with the linking word on the branch, and marks examples. The
record roles of this skill follow this scheme: `thesis`, `reason`, `evidence`,
`example`, and a closing step that returns to the thesis.

## Pragma-dialectics: is the discussion fair?

Pragma-dialectics treats an argument as part of a critical discussion that aims
to resolve a difference of opinion. Its structure types:

- **Multiple argumentation**: several independent defences of the same
  standpoint.
- **Coordinative argumentation**: reasons that defend the standpoint only
  together.
- **Subordinative argumentation**: a reason that is itself defended by a
  further reason.

These are close to convergent, linked and serial, but they are not the same
distinction, so do not use the terms as synonyms.

Rules of a critical discussion that are useful as a checklist: do not prevent
the other side from stating a standpoint; defend your standpoint when asked;
attack the standpoint the other side really advanced; argue with reasons that
relate to the standpoint; do not deny a premise you left implicit, and do not
attribute an implicit premise to the other side that they did not hold; accept a
standpoint that was defended successfully.

## Fair reconstruction

- **Charity, with a limit.** Read the other side in its most reasonable form.
  Do not go further and attribute premises its author never held.
- **A concrete test** (Rapoport's rules, as reported by Dennett): restate the
  other position so clearly and fairly that its holder would thank you for the
  wording; list the points of agreement; say what you learned from it; only then
  criticise.
- **Implicit premises.** Add one only when the argument does not work without
  it, choose the weakest premise that makes the step work, and mark it as added.
- In text for readers, call this "the strongest version" of a position.
