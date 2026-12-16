---
description: Show a weekly report of where Claude Code time goes — topics, correction and steering rates, and sessions that produced no change. Use when the user asks "where does my Claude time go", "weekly stats", "what do I spend time on", or invokes /usage-stats.
---

# Usage statistics

Reports on the user's own Claude Code transcripts. It reads
`~/.claude/projects/*/*.jsonl`, which Claude Code writes for every session, and
stores derived rows in a private database outside this repository.

## Commands

Scripts live in `${CLAUDE_PLUGIN_ROOT}/scripts`. Run them with `python3`; they
need only the standard library.

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/extract.py"              # index new transcripts
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/classify.py" --dry-run   # cost estimate, calls nothing
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/classify.py"             # assign topics and prompt kinds
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/report.py"               # previous completed week
```

`$ARGUMENTS` may contain:

| Argument | Effect |
|---|---|
| a week such as `2026-W36` | report that week |
| a number such as `4` | compare the last 4 completed weeks |
| `refresh` | run `extract.py` and `classify.py` before reporting |
| `cost` | run `classify.py --dry-run` only |

With no argument, run `extract.py` first (it takes about a second), then
`report.py` for the previous completed week. Print the table as it comes out;
do not reformat the columns.

## Reading the report

| Column | Meaning |
|---|---|
| `You` | active time in interactive sessions. A lower bound: pauses over 5 minutes are dropped, so time spent reading an answer is not counted. |
| `Backgrd` | active time of background jobs. Machine time, never added to `You`. |
| `Corr` | share of prompts that reject or fix the previous answer. High means the assistant misread a clear request. |
| `Steer` | share of prompts that change direction during the task. High means the goal was unclear when the session started. |
| `->Edit` | median number of prompts before the first file change. |

`Corr` and `Steer` need different fixes, so never add them together. A high
`Corr` points at how the assistant is being instructed. A high `Steer` points at
the first prompt of the session.

Every table prints its own data basis: how many sessions were found, how many
carry a topic, and how many prompts are labelled. A week that is only partly
classified must not be read as complete.

## First run

`classify.py` calls a model, so check the estimate first:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/classify.py" --dry-run
```

Sessions are classified in batches because one `claude -p` call carries a fixed
floor of roughly 19,000 input tokens whatever the prompt size. Batching ten
sessions per call cut a measured list price of about USD 0.04 per session to
about USD 0.004. Results are cached per session and never recomputed.

## When classification fails for every session

`classify.py` prints how many sessions could not be classified and stores the
last 800 characters of the failing command's stderr in the `runs` table:

```bash
sqlite3 ~/.claude/usage-stats/stats.db \
  "SELECT note FROM runs WHERE kind='classify' ORDER BY id DESC LIMIT 1"
```

The common cause is that `claude` on `PATH` is a wrapper rather than the
program itself. A wrapper that starts a sandbox has to write its own state, and
a nested call started from inside an already sandboxed session may be refused.
The stderr tail names the path it could not write.

Run the backfill with the real binary ahead of the wrapper on `PATH`:

```bash
PATH="$HOME/.local/bin:$PATH" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/classify.py"
```

Check `command -v claude` first to confirm which one is being picked up. The
plugin resolves `claude` from `PATH` on purpose, so nothing needs changing on a
machine without such a wrapper.

## Configuration

`~/.claude/usage-stats/config.json`, created on demand:

```json
{
  "model": "claude-haiku-4-5-20251001",
  "batch_size": 10,
  "zero_output_token_threshold": 50000,
  "ticket_prefixes": ["PROJ", "OPS"],
  "topic_hints": ["billing", "infra", "data-pipeline"],
  "categories": {
    "billing": "invoices and payments",
    "infra": "servers and deployment",
    "automatic": "calls made by tools, not by a person"
  },
  "hidden_categories": ["automatic"]
}
```

`topic_hints` steers topic naming so sessions on the same subject group
together instead of getting three similar names.

`categories` groups topics into a few broad categories. A topic names one
subject and most topics occur once, so single topics cannot be compared. With
categories set, the report groups by category. A topic that fits none goes to
`other`. Categories listed in `hidden_categories` are left out of the report and
counted in one line.

Some sessions are started by a program, not by a person. One example is a tool
that runs `claude -p` to give a chat a title. `extract.py` marks such a session
with `session_kind = auto` when its entrypoint is `sdk-cli` (print mode) or its
working directory is in the system temp directory. The report leaves these
sessions out and counts them in the same line as hidden categories. The
classifier does not send them to the model. This needs no category and no
model call.

## Hardest sessions

`HARDEST SESSIONS` lists up to five sessions per week with the most corrections
and direction changes, each with at least two of them in five or more prompts.
Every entry shows the title, the start of the first prompt and the first
correction or direction change, so the opening prompt can be compared with the
later trouble. Long sessions collect more of both, so read the count together
with the number of prompts. The entries quote prompt text. The weekly files live
in the state directory, never in this repository.

## Tools, skills and servers

`extract.py` also counts, per session, every built-in tool, skill, slash command,
MCP server (per server), subagent and program started from Bash. The report shows
the five most used of each kind in `TOOLS USED`.

`inventory.py` stores the names of the installed skills, subagents and MCP
servers, read from the Claude Code folders, the installed plugins and the
`mcpServers` keys of the user settings file. Only names are stored; the settings
file also holds tokens, so its values are never read into the database.
`INSTALLED BUT NOT USED` lists every installed item that no session used in the
last `unused_after_days` days (default 28). Only a plugin that the settings switch
on is listed (`enabledPlugins` set to `true`, in `settings.json` or
`settings.local.json`; the local file wins). A plugin set to `false` and a plugin
with no entry at all are left out, because neither adds anything to the context.
This matches `claude plugin list`. Only those booleans are read. A plugin that is
switched on only by a project setting is not listed; compare with
`claude plugin list` when a count looks too low.

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/inventory.py"                   # refresh the installed list
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/inventory.py" --skip-user-mcp   # without the settings file
```

Programs that every session uses (`ls`, `grep`, `python3` and so on) are left
out of the program list by `cli_noise` in `config.json`. Skills are matched by
folder name, so a skill whose own name differs from its folder shows as unused.

## Rules that need no model

`classify.py` first applies exact rules, in every mode, before it calls a model:

- A prompt that starts with a task notification, a system reminder, command
  output, a `!` shell command, an interruption marker or a lone IDE block gets
  the kind `auto`. The rule overrides a label the model gave earlier, and these
  prompts are never sent to the model.
- A prompt that holds a hashtag listed in `error_tags` gets the mapped kind, even
  if the model chose another. A hashtag inside an automatic prompt is ignored.

```json
{ "error_tags": { "ProblematicAnswer": "correction", "DidNotFollow": "correction" } }
```

Write such a tag into your own prompt when an answer is wrong, for example
`#DidNotFollow`. `extract.py` reads tags from the whole prompt text, not only
from the stored head, and the report counts them under `FLAGGED BY YOU`. A tag
listed in `error_tags` matches in any capitalisation, so `#didnotfollow` works.
Any other tag must be two or more capitalised words glued together; it is counted
and marked "not mapped" but changes no label. A prompt that only talks about a
tag also carries it, so a rare false flag is possible. A tag inside an automatic
prompt, such as a conversation summary that quotes it, is ignored.

## Waiting for you

Most people run several sessions at once. `extract.py` splits the time after
each typed prompt into three parts and stores them per prompt:

| Column | Meaning |
|---|---|
| `agent_s` | the agent worked: gaps of up to 5 minutes between its records |
| `stall_s` | a silence of more than 5 minutes inside the turn: a permission question, or a long command or background job. The transcript cannot tell these apart |
| `wait_s` | from the last record of the turn to the next typed prompt: the session waited for you, or you worked elsewhere |

The report prints `WAITING FOR YOU` with the median wait, how many waits exceed
10 and 30 minutes, and the stalls. A wait over 4 hours counts as an absence and
is left out of the totals. The last prompt of a session has no wait. A long wait
is not a loss when you were busy in another session; it is a loss when every
session was idle. The data does not say which case applies.

Records that carry the time of the next prompt (queue notes, attachments) are not
agent work, so they are ignored. Only assistant records and tool results count.

`extract.py` also stores `end_kind` for each turn: how the turn ended. The report
splits the waits over 10 minutes by it (`waits over 10 min after: ...`):

| `end_kind` | Meaning |
|---|---|
| `question` | the turn ended on a question tool (`AskUserQuestion`, `ExitPlanMode`), or the last paragraph of the last message holds a question mark. The session waited for a decision |
| `report` | the last message is text with no question in its last paragraph. The session waited for you to read it |
| `tool` | the last record is a tool call: the turn was cut off, for example by an interrupt or a permission question |
| not known | no assistant message in the turn, or a row indexed before this column existed |

This is a heuristic on the last message. A rhetorical question counts as a question,
and a request without a question mark counts as a report. Only the text of the last
paragraph is inspected; it is never stored. Rows indexed before the column existed
stay empty until `extract.py --all` runs once; it keeps the labels from `classify.py`.

## Attention

`ATTENTION` answers one question: does a long wait cost time? A session that
waits while you work in another session costs nothing. It costs time when no
session works at all. `extract.py` stores `agent_end`, the end of the agent's work
in each turn, so the report can lay all turns of a day on one time line. It counts
only days with at least five typed prompts.

| Line | Meaning |
|---|---|
| some session working | share of the span from first prompt to last agent work in which at least one session ran. Shown as a range: the lower end uses only turns without a stall, the upper end all turns, because a stall cannot be placed in time |
| no session working | the rest, split into gaps up to 5 minutes, 5 to 30 minutes and over 30 minutes. Long gaps are usually breaks and meetings; the data cannot tell |
| 5-minute slots with a typed prompt | a lower bound of your active time: reading and thinking leave no trace |
| waits during which another session worked | share of the waiting time of all sessions that overlaps work in a different session, again as a range |

A low share means that waiting sessions mostly wait for you while nothing else
runs. It does not say whether you were reading, thinking or away.

### Stalls by cause

`STALLS INSIDE A TURN` groups every pause of more than five minutes inside a turn
by what ended it:

| Group | What it means |
|---|---|
| background event | an automatic message arrived in the silence (a finished job, a timer) and woke the agent. The session was not waiting for you |
| question to you, edit tool | the tool finishes at once, so a long pause means a person had to answer. These two groups are the sure part of your wait |
| shell command, read or web tool, MCP tool, other tool | a permission question or a slow run; the transcript cannot tell which |
| no tool | an assistant message after a long silence with no tool result and no automatic message; cause unknown |

A scheduled wakeup (a loop) can arrive as an ordinary user message. Such a prompt
counts as typed, so it adds to the typed-prompt numbers.

## Closing the gaps

The first pass sends at most 40 prompts per session to the model, and the model
sometimes leaves out turns. A session that is resumed later also gains prompts
the first pass never saw. Run both passes below after `classify.py`:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/classify.py" --label-gaps   # label every prompt without a kind
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/classify.py" --categorize   # sort new topics into categories
```

Both accept `--dry-run`. Without the gap pass, `Corr` and `Steer` are lower
bounds, because the unlabelled prompts sit late in long sessions.

## Where files live

Every path the plugin writes resolves against `$CLAUDE_USAGE_STATS_HOME`,
default `~/.claude/usage-stats`:

| File | Content |
|---|---|
| `stats.db` | one row per session and per prompt |
| `config.json` | settings above |
| `weekly/<week>.md` | snapshot written by `report.py --write-snapshot` |

Nothing is written inside the plugin directory. The database holds the first 200
characters of each prompt and the snapshots name real repositories and topics,
so they stay out of version control. Assistant replies, tool results and file
contents are never stored.

`classify.py` runs from an empty scratch directory. Claude Code finds
`CLAUDE.md` by walking up from the working directory, and `--setting-sources ""`
does not stop that, so running from a project directory would send that
project's instructions on every call.
