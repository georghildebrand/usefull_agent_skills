---
name: text-writer
description: Use when writing or revising prose that a human will read - PR descriptions, tickets, commit bodies, README and design docs, Confluence pages, release notes, code comments, or chat answers - and when a draft reads as dense, abstract, bureaucratic, or hedged, or a reviewer says it is hard to follow.
---

# Text Writer

The reader has a fixed working memory and no access to what the writer knows.
This skill revises drafts so the reader spends effort on the subject, not on
decoding the sentence.

Every rule below follows from two ideas.

**Classic style.** Write as if showing a competent equal something in the world.
The reader should notice the subject, not the writing. No opening sentences that
say nothing, no announcements of what comes next, no display of how much work the
text took.

**The curse of knowledge.** You cannot un-know the context you have. Everything
you skipped as obvious is missing for the reader. This is the single largest source
of bad drafts, and the problem is larger for agents than for humans: an agent
holds the whole repository, the diff, and the tool output in context, while the
reader sees only a Jira notification and reads it for about forty seconds.

## When to use

* Any prose an agent produces for a human: PR body, ticket, design doc, RFC,
  incident report, wiki page, release note, commit body, docstring, chat answer.
* Revising a draft, yours or someone else's.
* A reviewer says the text is unclear, long, or vague and you need a concrete
  diagnosis rather than "tighten it up".

## When NOT to use

Do not apply this skill to text where the exact string is the content. Leave
these byte-identical:

| Never rewrite                                            | Why                                          |
| -------------------------------------------------------- | -------------------------------------------- |
| Identifiers, file paths, commands, flags                 | The reader copies them                       |
| Error messages and log lines                             | They are evidence, and they are searched for |
| Quoted user or third-party text                          | Quoting means quoting                        |
| API field names, schema keys, ticket keys, config values | They are contracts                           |
| Legal, licence, security, or compliance wording          | Precision is regulated                       |
| Code inside fenced blocks                                | Style rules do not apply to code             |

Also skip it when the user asked for a mechanical edit ("fix the typo"). In a
style pass, do not rewrite what nobody asked about.

## The revision pass

Work through four groups in order. The order matters: group 1 can add words, so
shorten after group 1, not before.

### 1. Add what the reader does not know

* **Gloss the jargon.** One clause, inline, no footnote. "Arabidopsis, a flowering
  mustard plant". "the DAB, the Databricks Asset Bundle that defines how the job is deployed".
* **Restore the skipped step.** Reconstruct the reasoning you treated as obvious.
  Agents skip the step that came from a tool call the reader never saw.
* **Drop nerdview.** Internal or process-facing terms the reader does not share:
  say what changed for them, not what your pipeline calls it.
* **Name the concrete artifact.** "the deploy failed" → "the staging deploy of
  job 412 failed". Vagueness here is almost always curse of knowledge, not brevity.
* **Give a correction its antecedent.** A sentence that revises an earlier belief
  must name that belief in the same sentence. "One of my two assumptions was wrong"
  is a definite reference to a set the reader was never given; the assumptions
  existed only in your reasoning. Write the old claim and the new fact together:
  "I assumed both tests were redundant; only `test_preflight_returns_empty` is."
  To keep it short, drop the apology, never the content of the error.

### 2. Fix sentence mechanics

* **Keep subject and verb close.** The reader must hold every word between them
  in working memory.
* **Unnest (centre-embedding).** Break centre-embedded clauses into separate
  sentences. A clause inside a clause inside a clause makes the reader hold three
  unfinished clauses at once.
* **Use the verb, not its noun (buried verbs).** Turn nominalisations back into
  verbs: "we performed an analysis of" → "we analysed"; "the implementation of a
  fix" → "we fixed".
* **Prefer the active voice.** Use the passive deliberately, when the actor is
  unknown or irrelevant, or when the object is the topic of the paragraph.
* **Human verbs need a human subject.** A human verb names a wish, a belief or a
  promise: *want, hope, try, promise, forget, insist, believe*. Its subject is a
  person or a team: "the docstring says they are skipped", not "the docstring
  promises they are skipped". Verbs for what a thing does are fine: "the function
  returns", "the test checks", "the script reads". When no person acts, use such a
  verb or the passive.
* **No bare demonstratives.** Not "This shows" but "This regression shows". After
  a bare "this", the reader must read the previous sentence again.

### 3. Unpack heavy noun phrases

The five causes of heavy noun phrases (DeScioli & Pinker, 2021):

| Problem              | Symptom                                                                               | Fix                                                                                                                |
| -------------------- | ------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| Piled modifiers      | `noun noun noun`, `adjective adjective noun`                                          | Unpack with a preposition or relative clause: "precinct-level electoral returns" → "electoral returns by precinct" |
| Needless words       | The modifier is already implied by the noun                                           | "local economic conditions" → "the local economy"                                                                  |
| Nebulous nouns       | *level, approach, context, perspective, process, system, variable, framework, aspect* | Replace with something the reader can picture                                                                      |
| Missing prepositions | Two nouns stand side by side; the reader must guess the relation                      | Insert the preposition that states the relation                                                                    |
| Buried verbs         | The action is written as a noun                                                       | See group 2                                                                                                        |

### 4. Remove metadiscourse and filler

* **No metadiscourse.** Delete "In this section we will", "As mentioned above",
  "It is worth noting that", "Let me", "I will now". Headings and lists show the
  structure; do not announce it in words.
* **No abbreviations you invented.** A short real name is better than an acronym
  the reader must decode.
* **No filler hedges** — "somewhat", "relatively", "arguably", "I would suggest",
  "it seems that" — when nothing is actually uncertain.

**Keep real hedges (a rule for agents).** Tell filler hedges apart from real
uncertainty. If you did not verify something, the hedge is the content and it
stays. Never let a style pass turn "the tests probably pass, I did not run the
integration suite" into "the tests pass". Replace the vague hedge with the precise
limit instead: "unit tests pass; integration suite not run".

## Output contract

Never return the revised text alone as one long block of prose. Return exactly
three parts, in this order:

1. **Diagnosis** — at most three bullets naming which problems dominate, using the
   names above (buried verbs, nebulous nouns, centre-embedding). Named problems
   are learnable; "it was unclear" is not.
2. **Revised text** — the complete text, ready to paste. Not a diff, not excerpts.
3. **Two before/after pairs** — one sentence each, showing the problem that was
   removed. Two, not ten.

When the revision would change meaning, do not guess. Revise everything else, and
list the meaning-level questions under a fourth heading, **Open questions**.

## Language notes

The rules are the same in every language; the word forms to look for are not.

**German.** Nominalisations end in *-ung, -heit, -keit, -ation, -ismus*. In a
subordinate clause the verb comes last, so subject and verb are often far apart,
and unnesting matters more than in English. Use *der/die/das* as the relative
pronoun, not *welcher/welche/welches*; use *welcher* only to avoid a doubled form
such as "die die". A German relative clause always needs its pronoun. Compound
nouns are the German form of piled modifiers.

**English.** Watch `-tion`, `-ment`, `-ance` nominalisations and stacked nouns
used as modifiers, such as "build cache key". Cut `which is` or `that are` only
when a phrase with a preposition (in, on, from, with) follows: "the files that are
in the folder" → "the files in the folder". Before a single adjective, move the
adjective in front of the noun: "the files that are empty" → "the empty files".
Keep them before a participle: "the files that were copied", not "the files
copied". Keep `that` when a new subject and verb follow it: "the job that you
started", not "the job you started"; "we found that the test fails", not "we found
the test fails".

## Common mistakes

| Mistake                                                       | Fix                                                        |
| ------------------------------------------------------------- | ---------------------------------------------------------- |
| Rewriting for style and silently changing a claim             | Keep the meaning. Unclear meaning goes to Open questions.  |
| Stripping a real hedge and asserting an unverified fact       | State verified facts plainly; for others, state the limit. |
| Editing identifiers, paths, or error strings inside prose     | They are quoted content. Leave them.                       |
| Producing a shorter text that is now missing the jargon gloss | Group 1 runs before group 4, and it may add words.         |
| Applying the pass to a one-line answer                        | A short direct answer is already classic style.            |
| Adding "In summary" to a three-paragraph text                 | That is metadiscourse.                                     |
| Announcing that a belief was wrong without naming the belief  | Old claim and new fact belong in the same sentence.        |
| Dropping "of" or "the", or "that" before a subject and verb   | Shorten by cutting sentences and repeated content instead. |

## Attribution

The framework is **Steven Pinker, *The Sense of Style: The Thinking Person's Guide
to Writing in the 21st Century*** (Viking, 2014) — classic style, the curse of
knowledge, and the cognitive account of why syntax that overloads working memory
feels like bad writing. Pinker is a cognitive psychologist and linguist at Harvard,
and his approach is descriptive rather than prescriptive: he keeps a rule only
when it makes the reader's job easier, not because of tradition.

Classic style itself comes from **Francis-Noël Thomas & Mark Turner, *Clear and
Simple as the Truth*** (Princeton, 1994), which Pinker uses as his starting point.

The five problems in group 3 are not from the book. They come from **Peter DeScioli
& Steven Pinker, "Piled Modifiers, Buried Verbs, and Other Turgid Prose in the
American Political Science Review", *PS: Political Science & Politics* 55(1), 2021**
— an empirical audit of one journal issue that documented over a thousand examples
and grouped them into these five causes of heavy noun phrases.

The rules on human verbs and on keeping small words such as `that` come from
**Clark et al., "Why is AI-generated language so hard to understand?", arXiv
2610.29162, 2026**. The authors find human verbs with a thing as subject, and
dropped small words, more often in recent model output than in paraphrases of the
same content. They link both to training that rewards short output. They did not
test human readers, and the paper covers English only.
