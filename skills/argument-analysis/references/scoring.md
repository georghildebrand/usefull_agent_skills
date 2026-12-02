# Scoring argument lines (MinSum and Tchebycheff)

## Data model

- An **argument** is an atomic unit (`A1`, `B2`, `N1`, ...).
- A **line** (`L1`, ...) is one step: `operator(inputs) -> conclusion`, with 2 to 5 inputs
  and a cost vector `c = (uncertainty, complexity, semantic_drift, effort)`, each in
  `[0, 1]`.
- A **conclusion** (`C1`, ...) is derived by one or more lines. Avoid chains of lines. If
  you need one, add the step vectors into one path vector before scoring.
- An **objection** is a `contradicts` edge from an argument to an argument or a
  conclusion, with an optional `confidence` (default 1.0).

## Storage

**Default, no store:** keep the lines in a JSON list
(`id, conclusion, operator, inputs, cost, objections`) and run the recomputation sketch
below. `objections` is the sum of the confidences of the objection edges that hit the
line (see the penalty formula).

**With relknow** (read the relknow skill for signatures and the write protocol):

- Start the server with `--tools-write`. Use one writer, and rebuild the index after a
  write batch. Then check the incoming edges with `get_neighborhood`.
- Create every conclusion unit first with `create_idea`. `create_operation` needs an
  existing `unit-…` as `output`.
- One line is one `create_operation` call: `type: synthesize`, operator, `inputs`,
  `output`, `cost` with all four keys, `reason` (required).
- `evaluate_candidates` with up to 20 `idea_ids` compares all conclusions in one call,
  with one shared reference point.

## Profiles

Use these ids exactly. They are the values the relknow API accepts.

| Profile id | Weights (uncertainty, complexity, drift, effort) |
|---|---|
| `balanced` | (1, 1, 1, 1) |
| `low-uncertainty` | (4, 1, 2, 1) |
| `low-effort` | (1, 1, 1, 4) |
| `low-semantic-drift` | (2, 1, 4, 1) |

## Formulas

Objection penalty `p` adds `p × s` to uncertainty. `s` is the sum of `confidence` over
the distinct incoming `contradicts` edges that meet both conditions:

- they target a unit of the line, or the note that contains that unit;
- their source is not part of the line.

A missing confidence counts as 1.0. Without confidence values, `s` is therefore the edge
count. The effective cost is `e = c + (p·s, 0, 0, 0)`.

- **MinSum (linear):** `score = Σ w_i · e_i`. The lowest score wins.
- **Tchebycheff (weighted Chebyshev):** reference `r_i = min over all lines of e_i`;
  `score = max_i w_i · (e_i − r_i)`. These scores are comparable only inside one call
  with all conclusions, because the reference depends on the set of lines.

Run 4 profiles × 2 modes × 3 penalties (0, 0.1, 0.2) = 24 runs. Per run, take the best
line per conclusion and order the conclusions. Count the wins. A tie counts for both and
is reported as a tie.

## Checks before you trust the numbers

1. **Penalty is really applied.** Run once with a large penalty (1.0). If no score
   changes although objection edges exist, the tool ignores them. A known cause: edges
   written without a `confidence` value are stored as 0 instead of empty, so the
   default of 1.0 never applies. In that case recompute the penalty yourself. First
   check your recomputation against the tool at penalty 0: every score must match.
2. **Rank versus score.** Some tools list Pareto-optimal lines first and cheaper lines
   that are not Pareto-optimal after them. Compare scores, not rank positions.
3. **No empty alternative.** A conclusion without any line may appear as an alternative
   with zero cost. Give every conclusion at least one line before the comparison.
4. **Symmetric objections.** Report the objection count per conclusion next to the
   result. An option with fewer written objections wins under a penalty partly for that
   reason.

## Recomputation sketch

```python
W = {"balanced": [1, 1, 1, 1], "low-uncertainty": [4, 1, 2, 1],
     "low-effort": [1, 1, 1, 4], "low-semantic-drift": [2, 1, 4, 1]}

def scores(lines, profile, mode, penalty):
    # lines: [{"id", "conclusion", "cost": [u, c, d, e], "objections": s}]
    # s = sum of edge confidences (1.0 each if unset), see the penalty formula
    w = W[profile]
    eff = [[l["cost"][0] + penalty * l["objections"]] + l["cost"][1:] for l in lines]
    if mode == "linear":
        return [sum(a * b for a, b in zip(w, e)) for e in eff]
    ref = [min(e[i] for e in eff) for i in range(4)]
    return [max(w[i] * (e[i] - ref[i]) for i in range(4)) for e in eff]
```

## Judge prompt

Give every judge the arguments, the conclusions, all lines and the anchor table from
SKILL.md phase 7 in one prompt, so the scores are comparable across lines. Ask for one
entry per line id with the four values and a one-sentence reason. Store all four
vectors. Publish the median per dimension and each judge's sum.
