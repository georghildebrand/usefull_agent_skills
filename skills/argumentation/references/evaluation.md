# Evaluating the record

Two checks, both small enough to do by hand. `scripts/evaluate.py` runs both.

## Three ways to attack

- **Rebut**: deny the conclusion. In the record: `attacks` the thesis.
- **Undermine**: deny a premise. In the record: `attacks` a reason or evidence.
- **Undercut**: accept the premise and deny that it supports the conclusion
  ("that is true, but it does not show what you say"). In the record:
  `undercuts` a reason.

An `answer` is an attack on an objection. An objection to an answer is again an
`objection` that `attacks` the answer.

## Check 1: grounded labelling

This check uses only the attack edges (`attacks`, `undercuts`, `answers`). It
comes from abstract argumentation frameworks: a set of arguments and an attack
relation, nothing else.

Give every node one of three labels:

- `in`: every attacker of the node is `out`. A node with no attackers is `in`.
- `out`: at least one attacker is `in`.
- `undec`: neither. This happens when attacks form a cycle, for example two
  nodes that attack each other and nothing else decides between them.

By hand:

1. Label every node without attackers `in`.
2. Label every node that has an `in` attacker `out`.
3. Label every node whose attackers are all `out` as `in`.
4. Repeat steps 2 and 3 until nothing changes. What is left is `undec`.

Example: objection O attacks thesis T, answer A attacks O. A has no attackers,
so A is `in`. O has an `in` attacker, so O is `out`. All attackers of T are
`out`, so T is `in`.

How to read it: the thesis must be `in`. An objection that is `in` has no
accepted answer. `undec` on the thesis means that the record contains a dispute
that the record itself does not settle; add the missing answer or say that the
point is open.

This is the most cautious of the standard semantics: it accepts only what is
defended without any choice. It ignores support edges and strengths.

## Check 2: strength with DF-QuAD

This check uses supports and attacks and a base score per node. A base score is
a number from 0 to 1 that says how strong the node is on its own, before its
supporters and attackers are counted. Use 0.5 when you have no reason for another
value.

For a node with base score `v0`:

- Aggregate a group of strengths `v1 … vn` with
  `F(v1 … vn) = 1 − (1 − v1)(1 − v2) … (1 − vn)`, and `F() = 0` for an empty
  group.
- Let `va = F(strengths of the attackers)` and `vs = F(strengths of the
  supporters)`.
- If `va = vs`, the strength is `v0`.
- If `va > vs`, the strength is `v0 − v0 · |vs − va|`.
- If `va < vs`, the strength is `v0 + (1 − v0) · |vs − va|`.

Compute the leaves first, then the nodes they point at. The graph must have no
cycles.

Worked example: a claim with base 0.5 has two attackers with strengths 0.6 and
0.3, and one supporter with strength 0.8. `va = 1 − 0.4 · 0.7 = 0.72`.
`vs = 0.8`. `va < vs`, so the strength is `0.5 + 0.5 · 0.08 = 0.54`.

How to read it: attackers pull the score toward 0, supporters toward 1, and more
members in a group add less and less. The script also prints the thesis score
with every other base score lowered and raised by 0.2. If the thesis stays on
the same side of 0.5 across that range, the verdict does not depend on the exact
base scores. If it flips, report the argument as contested.

## Limits to state every time

- Base scores are judgements. Say who chose them.
- Both checks see only what is in the record. An objection that nobody wrote
  down does not count against the thesis.
- A score is not a probability that the thesis is true. The line at 0.5 is a
  convention, not a tested threshold.
- `in` means "not defeated by the attacks in the record". It says nothing about
  the content of the claim.
- Language models that extract support and attack relations from text make
  errors; published tests report clearly less than perfect accuracy on telling
  support from attack. Have a person who knows the material read the edges.

## Other frameworks, for orientation

- **Structured argumentation** (for example ASPIC+) builds arguments from strict
  and defeasible rules and derives the three attack types above from them.
- **Proof standards** (for example Carneades): a claim can be held to a weaker
  or stronger standard, such as "one good argument for it and none against" or
  "the arguments for it outweigh those against". State the standard that the
  audience applies to the thesis.
- **Issue-based maps** (IBIS): issues, positions and arguments. Better than a
  thesis-centred map when the group has not yet chosen a position. If that is
  the situation, map the issue first and return to this skill once there is one
  thesis.
- **Storage formats**: Argdown is a plain-text format with `+` for support, `-`
  for attack and `_` for undercut. The Argument Interchange Format (AIF) is a
  graph format with information nodes and scheme nodes. The JSON record of this
  skill maps to both.
