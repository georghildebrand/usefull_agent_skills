#!/usr/bin/env python3
"""Read Claude Code transcripts and store one row per session and per prompt.

Reads ~/.claude/projects/*/*.jsonl. Never writes there. Only the first
PROMPT_HEAD_CHARS characters of each user prompt are stored; assistant text,
tool results and file contents are not stored at all.

Usage:
  extract.py                 index transcripts changed since the last run
  extract.py --since 8w      index transcripts changed in the last 8 weeks
  extract.py --all           index every transcript
  extract.py --file PATH     index one transcript (used by the tests)
"""
import argparse
import glob
import json
import os
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (  # noqa: E402
    AUTO_KIND,
    AWAY_SECONDS,
    IDLE_GAP_SECONDS,
    PROMPT_HEAD_CHARS,
    TRANSCRIPT_ROOT,
    connect,
    find_tags,
    is_automatic,
    is_scripted_session,
    load_config,
)

EDIT_TOOLS = {"Edit", "Write", "NotebookEdit"}
SUBAGENT_TOOLS = {"Agent", "Task"}
# The harness injects context into user records inside this tag. It is a single
# fixed protocol tag, not a category, so matching it by name has no hole.
REMINDER_RE = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
DURATION_RE = re.compile(r"^(\d+)([dwh])$")
# A slash command typed by the user is recorded as a tag in the prompt text.
COMMAND_RE = re.compile(r"<command-name>/?([^<\s]+)</command-name>")

QUOTED_RE = re.compile(r"'[^']*'|\"[^\"]*\"")
SEGMENT_RE = re.compile(r"&&|\|\||;|\||\n")
ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
PROGRAM_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,39}$")
# Words that run another program. The name that counts is the one after them.
WRAPPERS = {"rtk", "sudo", "time", "command", "nohup", "env", "exec", "nice"}


def parse_since(spec):
    """Turn '8w', '30d' or '12h' into a unix timestamp, or None."""
    if not spec:
        return None
    m = DURATION_RE.match(spec.strip())
    if not m:
        raise SystemExit("--since expects a form like 8w, 30d or 12h")
    n, unit = int(m.group(1)), m.group(2)
    seconds = {"h": 3600, "d": 86400, "w": 604800}[unit] * n
    return datetime.now(timezone.utc).timestamp() - seconds


def ts_of(rec):
    """Parse a record timestamp into a unix timestamp, or None."""
    raw = rec.get("timestamp")
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def user_text(rec):
    """Return the human-written text of a user record, or None.

    Skips meta records, tool results, and records whose only content was
    harness-injected context.
    """
    if rec.get("isMeta") or rec.get("toolUseResult") is not None:
        return None
    content = rec.get("message", {}).get("content")
    if isinstance(content, str):
        parts = [content]
    elif isinstance(content, list):
        parts = []
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text":
                parts.append(block.get("text", ""))
            elif block.get("type") == "tool_result":
                return None
    else:
        return None
    text = REMINDER_RE.sub("", "\n".join(parts)).strip()
    return text or None


def repo_of(cwd):
    """Name the git repository containing cwd.

    Walks up looking for a .git entry rather than matching known path shapes:
    a worktree stores .git as a file, and a path pattern list would miss
    layouts it does not name.
    """
    if not cwd:
        return None
    path = cwd
    while True:
        if os.path.exists(os.path.join(path, ".git")):
            return os.path.basename(path) or None
        parent = os.path.dirname(path)
        if parent == path:
            return os.path.basename(cwd) or None
        path = parent


def compile_patterns(cfg=None):
    """Compile the result patterns from the private config."""
    cfg = cfg or load_config()
    return (
        [re.compile(p, re.I) for p in cfg["result_tool_patterns"]],
        [re.compile(p) for p in cfg["result_bash_patterns"]],
    )


def result_kind(block, patterns):
    """Say what one tool call changed outside the chat.

    Returns "edit", "commit", "external" or None. "external" is a write call to
    another system: an MCP tool whose name matches a configured pattern, or a
    Bash command that pushes, opens a pull request, writes to Jira and so on.
    """
    name = block.get("name") or ""
    tool_patterns, bash_patterns = patterns
    if name in EDIT_TOOLS:
        return "edit"
    if name == "Bash":
        cmd = (block.get("input") or {}).get("command") or ""
        if "git commit" in cmd:
            return "commit"
        if any(p.search(cmd) for p in bash_patterns):
            return "external"
    elif name.startswith("mcp__"):
        short = name.split("__")[-1]
        if any(p.search(short) for p in tool_patterns):
            return "external"
    return None


def cli_names(command):
    """Names of the programs a Bash command starts.

    Looks at the first word of each part of a pipeline or command list. Text
    inside quotes and the body of a here-document are dropped first, because
    they hold arguments and data, not programs. A wrapper such as rtk is skipped
    so that the program behind it is counted.
    """
    command = command.split("<<", 1)[0]
    command = QUOTED_RE.sub("''", command)
    names = []
    for part in SEGMENT_RE.split(command):
        for word in part.split():
            if ENV_ASSIGN_RE.match(word) or word in WRAPPERS:
                continue
            word = os.path.basename(word)
            if PROGRAM_RE.match(word):
                names.append(word)
            break
    return names


def usage_keys(block):
    """The (kind, name) pairs one tool call adds to the usage counts."""
    name = block.get("name") or ""
    inp = block.get("input") or {}
    if name.startswith("mcp__"):
        parts = name.split("__")
        return [("mcp", parts[1] if len(parts) > 1 else name)]
    if name == "Skill":
        return [("skill", str(inp.get("skill") or "?"))]
    if name in SUBAGENT_TOOLS:
        return [("subagent", str(inp.get("subagent_type") or "general-purpose"))]
    keys = [("tool", name or "?")]
    if name == "Bash":
        keys += [("cli", n) for n in cli_names(inp.get("command") or "")]
    return keys


def subagent_files(path):
    """Transcripts of the subagents that a session started.

    They live next to the session file, in <session-id>/subagents/, possibly
    nested (workflows). The top-level glob in main() never reaches them.
    """
    root = os.path.join(path[: -len(".jsonl")], "subagents")
    for dirpath, _dirs, files in os.walk(root):
        for name in sorted(files):
            if name.endswith(".jsonl"):
                yield os.path.join(dirpath, name)


def count_subagent_results(path, patterns):
    """Count the results (edits, commits, external writes) of all subagents."""
    produced = 0
    for sub in subagent_files(path):
        for rec in iter_records(sub):
            if rec.get("type") != "assistant":
                continue
            for block in (rec.get("message", {}) or {}).get("content") or []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    if result_kind(block, patterns):
                        produced += 1
    return produced


def iter_records(path):
    """Yield each parsable JSON object from a transcript, streaming the file.

    Transcripts reach hundreds of megabytes, so the file is never read whole.
    A line that does not parse is skipped: a session still being written can
    end in a partial line.
    """
    with open(path, errors="ignore") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except ValueError:
                continue


def result_tool(rec, pending):
    """Name of the tool a tool_result record answers, or None."""
    content = (rec.get("message", {}) or {}).get("content")
    if not isinstance(content, list):
        return None
    for block in content:
        if isinstance(block, dict) and block.get("type") == "tool_result":
            return pending.get(block.get("tool_use_id"))
    return None


def advance_turn(prompt, t, tool=None):
    """Add the time up to a working record at t to the open turn of a prompt.

    A gap of up to IDLE_GAP_SECONDS is agent work (agent_s). A longer gap inside
    the turn is a stall (stall_s): the agent asked a permission question, or a
    long command or background job ran; stall_tools names the pending tool of
    each stall. A gap over AWAY_SECONDS is an absence
    and is left out. The prompt keeps a cursor at its last working record; the
    time from there to the next typed prompt is the wait (wait_s).
    """
    gap = max(0.0, t - prompt["_cursor"])
    if gap <= IDLE_GAP_SECONDS:
        prompt["agent_s"] += gap
    elif gap <= AWAY_SECONDS:
        prompt["stall_s"] += gap
        # The tool whose result ended the silence is the one that was pending.
        # With no tool result, an automatic message that arrived in the silence
        # (a finished background job, a timer) is what woke the agent.
        if tool is None and prompt["_auto_since"]:
            tool = "(background event)"
        prompt["stall_tools"].append((tool or "(none)", gap))
    prompt["_auto_since"] = False
    # The busy end stops moving after an absence, so one forgotten turn does
    # not look like many hours of work.
    if gap <= AWAY_SECONDS and not prompt["_absent"]:
        prompt["agent_end"] = t
    else:
        prompt["_absent"] = True
    prompt["_cursor"] = t


# Tools that hand the decision to the user. A turn that ends on one of them is
# a question to the user, whatever the last text says.
QUESTION_TOOLS = ("AskUserQuestion", "ExitPlanMode")


def last_content(msg):
    """(text, tool) of the last thing an assistant record shows, or None.

    tool is the name of the last block when that block is a tool call, else
    None. A record with only thinking blocks shows nothing the user reads, so it
    returns None and the caller keeps the earlier value.
    """
    content = msg.get("content")
    if isinstance(content, str):
        return (content, None) if content.strip() else None
    blocks = [b for b in content or [] if isinstance(b, dict)]
    shown = [b for b in blocks if b.get("type") in ("text", "tool_use")]
    if not shown:
        return None
    text = "\n".join(b.get("text") or "" for b in shown if b["type"] == "text")
    tool = shown[-1].get("name") if shown[-1]["type"] == "tool_use" else None
    return text, tool


def turn_end_kind(last):
    """How a turn ended, from the last thing the assistant showed.

    question: the turn ends on a tool that asks the user, or the last
        paragraph of the last message contains a question mark.
    report: the last message is text without a question in its last paragraph.
    tool: the last record is a tool call, so the turn was cut off (interrupt,
        permission question or a crash) and no final message exists.
    None: the assistant showed nothing.

    A rhetorical question in the last paragraph still counts as a question, and
    a request written without a question mark counts as a report. The result is
    a heuristic for sorting waits, not a measurement of what the user had to do.
    """
    if last is None:
        return None
    text, tool = last
    if tool is not None:
        return "question" if tool in QUESTION_TOOLS else "tool"
    paragraphs = [p for p in text.strip().split("\n\n") if p.strip()]
    if not paragraphs:
        return None
    return "question" if re.search(r"[?？]", paragraphs[-1]) else "report"


def extract_file(path, patterns=None):
    """Aggregate one transcript file into {session_id: {row, prompts, ...}}."""
    patterns = patterns or compile_patterns()
    known_tags = tuple((load_config().get("error_tags") or {}))
    sessions = {}
    for rec in iter_records(path):
        sid = rec.get("sessionId") or rec.get("session_id")
        if not sid:
            continue
        st = sessions.setdefault(
            sid,
            {
                "row": {
                    "session_id": sid,
                    "transcript_path": path,
                    "transcript_mtime": os.path.getmtime(path),
                    "project_slug": os.path.basename(os.path.dirname(path)),
                    "cwd": None,
                    "repo": None,
                    "git_branch": None,
                    "session_kind": "interactive",
                    "is_sidechain": 0,
                    "ai_title": None,
                    "n_user_prompts": 0,
                    "n_assistant": 0,
                    "tokens_in": 0,
                    "tokens_out": 0,
                    "tokens_cache_read": 0,
                    "tokens_cache_write": 0,
                    "n_tool_calls": 0,
                    "n_edit": 0,
                    "n_write": 0,
                    "n_bash": 0,
                    "n_commits": 0,
                    "n_claude_questions": 0,
                    "first_edit_turn": None,
                    "n_external_write": 0,
                    "n_subagent_calls": 0,
                    "n_subagent_produced": 0,
                },
                "prompts": [],
                "models": set(),
                "times": [],
                "usage": {},
                "pending": {},
                "entrypoint": None,
            },
        )
        row = st["row"]
        if rec.get("entrypoint") and not st["entrypoint"]:
            st["entrypoint"] = rec["entrypoint"]

        if rec.get("type") == "ai-title" and rec.get("aiTitle"):
            row["ai_title"] = rec["aiTitle"]
            continue

        if rec.get("cwd") and not row["cwd"]:
            row["cwd"] = rec["cwd"]
        if rec.get("gitBranch") and not row["git_branch"]:
            row["git_branch"] = rec["gitBranch"]
        if rec.get("sessionKind"):
            row["session_kind"] = rec["sessionKind"]
        if rec.get("isSidechain"):
            row["is_sidechain"] = 1

        t = ts_of(rec)
        # Only the assistant and the tool results show the agent working. Other
        # records (queue notes, attachments) carry the time of the next prompt
        # and would make every turn look as long as the pause before it.
        working = rec.get("type") == "assistant" or (
            rec.get("type") == "user" and not user_text(rec)
        )
        if t is not None:
            st["times"].append(t)
            turn = st.get("open_turn")
            if working and turn is not None and turn["_cursor"] is not None:
                advance_turn(turn, t, result_tool(rec, st["pending"]))

        if rec.get("type") == "user":
            text = user_text(rec)
            if text:
                command = COMMAND_RE.search(text)
                if command:
                    key = ("command", command.group(1))
                    st["usage"][key] = st["usage"].get(key, 0) + 1
                row["n_user_prompts"] += 1
                typed = not is_automatic(text[:PROMPT_HEAD_CHARS])
                open_turn = st.get("open_turn")
                if typed and open_turn is not None and t is not None:
                    # The previous typed prompt's turn ended at its last working
                    # record; the session waited for the user from then on.
                    open_turn["wait_s"] = max(0.0, t - open_turn["_cursor"])
                prompt = {
                    "turn": row["n_user_prompts"],
                    "ts": rec.get("timestamp"),
                    "chars": len(text),
                    "text_head": text[:PROMPT_HEAD_CHARS],
                    # Read from the whole text: a tag often sits at the end
                    # of a long prompt, past the stored head.
                    "tags": find_tags(text, known_tags),
                    "agent_s": 0.0 if typed and t is not None else None,
                    "stall_s": 0.0 if typed and t is not None else None,
                    "wait_s": None,
                    "agent_end": t if typed and t is not None else None,
                    "stall_tools": [],
                    "_auto_since": False,
                    "_absent": False,
                    "_cursor": t,
                    "_last": None,
                }
                st["prompts"].append(prompt)
                if typed:
                    st["open_turn"] = prompt
                elif open_turn is not None:
                    open_turn["_auto_since"] = True

        elif rec.get("type") == "assistant":
            row["n_assistant"] += 1
            msg = rec.get("message", {}) or {}
            if msg.get("model"):
                st["models"].add(msg["model"])
            shown = last_content(msg)
            turn = st.get("open_turn")
            if shown is not None and turn is not None:
                # The last thing shown before the next typed prompt is what the
                # user waited on, so each record replaces the one before.
                turn["_last"] = shown
            usage = msg.get("usage") or {}
            row["tokens_in"] += usage.get("input_tokens") or 0
            row["tokens_out"] += usage.get("output_tokens") or 0
            row["tokens_cache_read"] += usage.get("cache_read_input_tokens") or 0
            row["tokens_cache_write"] += usage.get("cache_creation_input_tokens") or 0
            for block in msg.get("content") or []:
                if not isinstance(block, dict) or block.get("type") != "tool_use":
                    continue
                name = block.get("name")
                if block.get("id"):
                    st["pending"][block["id"]] = name
                row["n_tool_calls"] += 1
                for key in usage_keys(block):
                    st["usage"][key] = st["usage"].get(key, 0) + 1
                if name in SUBAGENT_TOOLS:
                    row["n_subagent_calls"] += 1
                if result_kind(block, patterns) == "external":
                    row["n_external_write"] += 1
                if name in EDIT_TOOLS:
                    row["n_edit"] += 1
                    if name == "Write":
                        row["n_write"] += 1
                    if row["first_edit_turn"] is None:
                        row["first_edit_turn"] = max(1, row["n_user_prompts"])
                elif name == "Bash":
                    row["n_bash"] += 1
                    cmd = (block.get("input") or {}).get("command") or ""
                    if "git commit" in cmd:
                        row["n_commits"] += 1
                elif name == "AskUserQuestion":
                    row["n_claude_questions"] += 1

    # The subagent folder is named after the session id, which is also the file
    # name. A forked file that shares an id with another one has no folder.
    own_id = os.path.basename(path)[: -len(".jsonl")]
    if own_id in sessions:
        sessions[own_id]["row"]["n_subagent_produced"] = count_subagent_results(
            path, patterns
        )

    for st in sessions.values():
        row, times = st["row"], sorted(st["times"])
        row["models"] = ",".join(sorted(st["models"])) or None
        if times:
            row["started_at"] = datetime.fromtimestamp(
                times[0], timezone.utc
            ).isoformat()
            row["ended_at"] = datetime.fromtimestamp(times[-1], timezone.utc).isoformat()
            row["wall_seconds"] = times[-1] - times[0]
            row["active_seconds"] = sum(
                b - a for a, b in zip(times, times[1:]) if b - a <= IDLE_GAP_SECONDS
            )
        else:
            row["started_at"] = row["ended_at"] = None
            row["wall_seconds"] = row["active_seconds"] = 0.0
        row["repo"] = repo_of(row["cwd"])
        # A background job keeps its own kind; it is already counted apart.
        if row["session_kind"] != "bg" and is_scripted_session(
            st["entrypoint"], row["cwd"]
        ):
            row["session_kind"] = AUTO_KIND
        row["indexed_at"] = datetime.now(timezone.utc).isoformat()
    return sessions


def store(con, sessions):
    """Insert or replace sessions and their prompts. Returns rows written.

    A session that already exists is only replaced when the new record carries
    at least as many assistant messages. Forked transcripts can share a session
    id, and a short fork must not overwrite the full session.
    """
    written = 0
    for sid, st in sessions.items():
        row = st["row"]
        prev = con.execute(
            "SELECT n_assistant FROM sessions WHERE session_id = ?", (sid,)
        ).fetchone()
        if prev and prev["n_assistant"] > row["n_assistant"]:
            continue
        cols = sorted(row)
        con.execute(
            "INSERT OR REPLACE INTO sessions (%s) VALUES (%s)"
            % (",".join(cols), ",".join("?" * len(cols))),
            [row[c] for c in cols],
        )
        # Keep any kind already assigned to a prompt so re-extracting a growing
        # transcript does not throw away classification work.
        old = {
            r["turn"]: r["kind"]
            for r in con.execute(
                "SELECT turn, kind FROM prompts WHERE session_id = ?", (sid,)
            )
        }
        con.execute("DELETE FROM tool_usage WHERE session_id = ?", (sid,))
        con.executemany(
            "INSERT INTO tool_usage (session_id,kind,name,calls) VALUES (?,?,?,?)",
            [(sid, k, n, c) for (k, n), c in st["usage"].items()],
        )
        con.execute("DELETE FROM prompts WHERE session_id = ?", (sid,))
        con.executemany(
            "INSERT INTO prompts"
            " (session_id,turn,ts,chars,text_head,kind,tags,agent_s,stall_s,"
            " wait_s,agent_end,stall_tools,end_kind)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    sid,
                    p["turn"],
                    p["ts"],
                    p["chars"],
                    p["text_head"],
                    old.get(p["turn"]),
                    p["tags"],
                    p["agent_s"],
                    p["stall_s"],
                    p["wait_s"],
                    p["agent_end"],
                    ",".join("%s:%d" % (n, s) for n, s in p["stall_tools"]) or None,
                    turn_end_kind(p["_last"]),
                )
                for p in st["prompts"]
            ],
        )
        written += 1
    con.commit()
    return written


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--since", help="only files changed in this window, e.g. 8w")
    ap.add_argument("--all", action="store_true", help="index every transcript")
    ap.add_argument("--file", help="index a single transcript file")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    con = connect()
    started = datetime.now(timezone.utc).isoformat()

    if args.file:
        files = [args.file]
    else:
        files = sorted(glob.glob(os.path.join(TRANSCRIPT_ROOT, "*", "*.jsonl")))
        if not args.all:
            cutoff = parse_since(args.since)
            if cutoff is None:
                last = con.execute(
                    "SELECT MAX(transcript_mtime) AS m FROM sessions"
                ).fetchone()["m"]
                cutoff = last or 0
            files = [f for f in files if os.path.getmtime(f) >= cutoff]

    indexed = 0
    for path in files:
        try:
            indexed += store(con, extract_file(path))
        except OSError as exc:
            print("skipped %s: %s" % (path, exc), file=sys.stderr)

    con.execute(
        "INSERT INTO runs (started_at,finished_at,kind,files_scanned,sessions_indexed)"
        " VALUES (?,?,?,?,?)",
        (
            started,
            datetime.now(timezone.utc).isoformat(),
            "extract",
            len(files),
            indexed,
        ),
    )
    con.commit()
    if not args.quiet:
        print("scanned %d transcripts, indexed %d sessions" % (len(files), indexed))


if __name__ == "__main__":
    main()
