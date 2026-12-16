#!/usr/bin/env python3
"""Shared paths, config and schema for the usage-stats plugin.

Every write path in this plugin resolves against STATE_DIR. Nothing is ever
written inside the plugin repository: the database holds excerpts of real
prompts and the weekly snapshots name real repositories and topics, and this
repository is public. Enforcing one base directory is the property; the
.gitignore entry is only a second layer under it.
"""
import json
import os
import re
import sqlite3
import tempfile

STATE_DIR = os.path.expanduser(
    os.environ.get("CLAUDE_USAGE_STATS_HOME", "~/.claude/usage-stats")
)
DB_PATH = os.path.join(STATE_DIR, "stats.db")
CONFIG_PATH = os.path.join(STATE_DIR, "config.json")
WEEKLY_DIR = os.path.join(STATE_DIR, "weekly")
SCRATCH_DIR = os.path.join(STATE_DIR, "scratch")

TRANSCRIPT_ROOT = os.path.expanduser("~/.claude/projects")

# Gaps longer than this between two records mean the user was away. Those
# seconds are excluded from active_seconds but still counted in wall_seconds.
IDLE_GAP_SECONDS = 300

# Only the first this-many characters of a user prompt are stored. Assistant
# text, tool results and file contents are never stored at all.
PROMPT_HEAD_CHARS = 200

PROMPT_KINDS = (
    "task",
    "correction",
    "steer",
    "clarify_answer",
    "info_request",
    "meta",
    # Not typed by the user. Excluded from every ratio.
    "auto",
)

# Category for a topic that fits none of the configured ones.
FALLBACK_CATEGORY = "other"

# A hashtag the user writes into a prompt to flag a problem, for example
# #ProblematicAnswer. Two or more capitalised words glued together, so a
# markdown heading ("# Title") or a one-word tag ("#Title") never matches.
TAG_RE = re.compile(r"(?<![\w&#])#([A-Z][a-z]+(?:[A-Z][a-z]+)+)\b")
# Any word after a #. Used only to recognise a configured tag in any spelling,
# so "#kontextmissing" matches a configured "ContextMissing"-style tag, while a
# colour such as "#ffcc00" or an issue number never does.
WORD_TAG_RE = re.compile(r"(?<![\w&#])#([A-Za-z][A-Za-z0-9]{3,40})\b")


def find_tags(text, known=()):
    """Comma-separated hashtags of a prompt, without the #; "" when there are none.

    A tag in `known` matches in any capitalisation and is returned in the
    spelling of `known`. Other tags must be two or more capitalised words.
    """
    canon = {k.lower(): k for k in known}
    seen = []
    for word in WORD_TAG_RE.findall(text or ""):
        tag = canon.get(word.lower())
        if tag is None and TAG_RE.fullmatch("#" + word):
            tag = word
        if tag and tag not in seen:
            seen.append(tag)
    return ",".join(seen)


# A pause between the end of the agent's work and the next prompt that is longer
# than this means the user was away (lunch, night), not that the session waited.
AWAY_SECONDS = 4 * 3600

# A prompt that starts with one of these is never a message to the assistant.
# The rule is exact, so it needs no model call and it overrides a model label.
AUTO_PREFIXES = (
    "<task-notification>",
    "<system-reminder>",
    "<local-command-stdout>",
    "<local-command-caveat>",
    "<bash-input>",
    "<bash-stdout>",
    "<bash-stderr>",
    "<artifact-content-authored-by-others",
    "<artifact-view-context",
    "[Request interrupted by user",
)
# Only IDE blocks and nothing else. A block followed by text is a real prompt.
IDE_ONLY_RE = re.compile(r"^(?:<ide_[a-z_]+>.*?</ide_[a-z_]+>\s*)+$", re.S)


def is_automatic(text):
    """True when the stored head of a prompt cannot be a message to the assistant."""
    t = (text or "").lstrip()
    if t.startswith(AUTO_PREFIXES):
        return True
    # "! cmd" runs a shell command from the prompt box; it steers nothing.
    if t.startswith("! ") and t[2:].strip():
        return True
    return bool(IDE_ONLY_RE.match(t))


# A session that a program starts gets this session_kind. The report leaves it
# out and the classifier does not send it to the model.
AUTO_KIND = "auto"
# Entrypoint of `claude -p` (print mode). Nobody types into such a session: a
# program sends one prompt and reads the answer, for example to name a chat.
SCRIPT_ENTRYPOINTS = ("sdk-cli",)
# Tools start throwaway sessions in the system temp directory. The launchd run
# may have no TMPDIR set, so the macOS per-user temp root is listed as well.
TEMP_ROOTS = tuple(
    sorted({
        os.path.realpath(tempfile.gettempdir()),
        "/private/var/folders",
        "/var/folders",
    })
)


def is_scripted_session(entrypoint, cwd):
    """True when a program, not a person, started the session."""
    if entrypoint in SCRIPT_ENTRYPOINTS:
        return True
    if not cwd:
        return False
    return any(cwd == root or cwd.startswith(root + "/") for root in TEMP_ROOTS)


DEFAULT_CONFIG = {
    "model": "claude-haiku-4-5-20251001",
    "batch_size": 10,
    "zero_output_token_threshold": 50000,
    # Ticket prefixes are organisation-specific, so they live here and never in
    # the published code. Example: ["PROJ", "OPS"].
    "ticket_prefixes": [],
    # Free-text hints that steer topic naming, e.g. ["billing", "infra"].
    "topic_hints": [],
    # Broad groups the report uses instead of single topics. A topic names one
    # subject and most topics occur once, so single topics cannot be compared.
    # Maps a category name to a one-line description for the model, for example
    # {"billing": "invoices and payments", "infra": "servers and deployment"}.
    # Empty means the report groups by topic. A topic that fits no category goes
    # to FALLBACK_CATEGORY.
    "categories": {},
    # Categories left out of the report, for example calls made by tools.
    "hidden_categories": [],
    # Hashtags the user writes to flag a problem, mapped to the prompt kind they
    # force. Any other hashtag is stored and counted, but does not change a kind.
    "error_tags": {"ProblematicAnswer": "correction", "DidNotFollow": "correction"},
    # An installed skill, subagent or MCP server that no session used for this
    # many days is listed as unused.
    "unused_after_days": 28,
    # Programs started from Bash that the "programs" list leaves out because
    # every session uses them. They are still stored.
    "cli_noise": [
        "cd", "ls", "cat", "echo", "grep", "sed", "awk", "head", "tail",
        "find", "sort", "uniq", "wc", "mkdir", "rm", "cp", "mv", "touch",
        "chmod", "export", "test", "true", "false", "sleep", "date", "pwd",
        "which", "tr", "cut", "xargs", "tee", "diff", "read", "printf",
        "source", "set", "unset", "exit", "env", "basename", "dirname",
        "readlink", "ln", "stat", "file", "python", "python3", "node",
        "bash", "sh", "zsh", "ps", "kill", "open", "jq", "sqlite3", "curl",
    ],
    # A session produced a result when it changed state outside the chat. File
    # edits and commits are always counted. These patterns add the write calls
    # that leave no file edit behind. Names only approximate the property, so a
    # missed tool is a one-line change here, not a code change.
    #
    # Matched case-insensitively against the last part of an MCP tool name
    # (mcp__server__<this part>).
    "result_tool_patterns": [
        "create",
        "commit",
        "update",
        "edit",
        "supersede",
        "synthesi[sz]e",
        "link",
        "transition",
        "delete",
        "publish",
        "send",
        "write",
        "(^|_)set_",
        "(^|_)add",
        "attach",
        "rename",
        "todo_claim",
    ],
    # Matched against the whole Bash command.
    "result_bash_patterns": [
        r"\bgit( -C \S+)? push\b",
        r"\bgh (pr|issue) (create|edit|comment|merge|close)\b",
        r"\batlassian-cli\b.*\b(create|update|transition|add|delete)\b",
        r"\bdatabricks\b.*\b(run-now|submit|deploy)\b",
        r"\bcurl\b.*-X\s*(POST|PUT|PATCH|DELETE)\b",
    ],
}

SCHEMA = """
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS sessions (
  session_id TEXT PRIMARY KEY,
  transcript_path TEXT NOT NULL,
  transcript_mtime REAL NOT NULL,
  project_slug TEXT,
  cwd TEXT,
  repo TEXT,
  git_branch TEXT,
  session_kind TEXT,
  is_sidechain INTEGER DEFAULT 0,
  ai_title TEXT,
  started_at TEXT,
  ended_at TEXT,
  wall_seconds REAL,
  active_seconds REAL,
  n_user_prompts INTEGER DEFAULT 0,
  n_assistant INTEGER DEFAULT 0,
  tokens_in INTEGER DEFAULT 0,
  tokens_out INTEGER DEFAULT 0,
  tokens_cache_read INTEGER DEFAULT 0,
  tokens_cache_write INTEGER DEFAULT 0,
  models TEXT,
  n_tool_calls INTEGER DEFAULT 0,
  n_edit INTEGER DEFAULT 0,
  n_write INTEGER DEFAULT 0,
  n_bash INTEGER DEFAULT 0,
  n_commits INTEGER DEFAULT 0,
  n_claude_questions INTEGER DEFAULT 0,
  first_edit_turn INTEGER,
  indexed_at TEXT,
  -- NULL means "never measured" (the row predates these columns and its
  -- transcript was not read again). 0 means "measured, none found".
  n_external_write INTEGER,
  n_subagent_calls INTEGER,
  n_subagent_produced INTEGER
);
CREATE INDEX IF NOT EXISTS idx_sessions_started ON sessions(started_at);
CREATE INDEX IF NOT EXISTS idx_sessions_repo ON sessions(repo);

CREATE TABLE IF NOT EXISTS prompts (
  session_id TEXT NOT NULL,
  turn INTEGER NOT NULL,
  ts TEXT,
  chars INTEGER,
  text_head TEXT,
  kind TEXT,
  tags TEXT,
  agent_s REAL,
  stall_s REAL,
  wait_s REAL,
  agent_end REAL,
  stall_tools TEXT,
  end_kind TEXT,
  PRIMARY KEY (session_id, turn)
);
CREATE INDEX IF NOT EXISTS idx_prompts_kind ON prompts(kind);

CREATE TABLE IF NOT EXISTS classifications (
  session_id TEXT PRIMARY KEY,
  topic TEXT,
  model TEXT,
  classified_at TEXT,
  batch_tokens_in INTEGER,
  batch_tokens_out INTEGER
);

CREATE TABLE IF NOT EXISTS topic_categories (
  topic TEXT PRIMARY KEY,
  category TEXT NOT NULL,
  assigned_at TEXT
);

-- How often a session called each tool. kind is one of: tool (built-in),
-- skill, command (a slash command typed by the user), mcp (per server),
-- subagent, cli (a program started from Bash).
CREATE TABLE IF NOT EXISTS tool_usage (
  session_id TEXT NOT NULL,
  kind TEXT NOT NULL,
  name TEXT NOT NULL,
  calls INTEGER NOT NULL,
  PRIMARY KEY (session_id, kind, name)
);
CREATE INDEX IF NOT EXISTS idx_tool_usage_name ON tool_usage(kind, name);

-- What is installed right now: skills, subagents and MCP servers. Names only.
CREATE TABLE IF NOT EXISTS inventory (
  kind TEXT NOT NULL,
  name TEXT NOT NULL,
  source TEXT,
  seen_at TEXT,
  PRIMARY KEY (kind, name)
);

CREATE TABLE IF NOT EXISTS runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  started_at TEXT,
  finished_at TEXT,
  kind TEXT,
  files_scanned INTEGER,
  sessions_indexed INTEGER,
  sessions_classified INTEGER,
  calls INTEGER,
  cost_usd REAL,
  note TEXT
);
"""


def load_config():
    """Read the private config, filling in defaults for missing keys."""
    cfg = dict(DEFAULT_CONFIG)
    try:
        with open(CONFIG_PATH) as fh:
            cfg.update(json.load(fh))
    except (OSError, ValueError):
        pass
    return cfg


def assert_state_dir_outside_git():
    """Refuse to store data inside a git working tree.

    The database holds excerpts of real prompts and the snapshots name real
    repositories, so they must never become committable. Checking whether any
    parent directory contains a .git entry states the property. A list of
    ignored filenames in .gitignore would not: it protects the names it
    happens to mention and misses every file added later.
    """
    path = os.path.abspath(STATE_DIR)
    while True:
        if os.path.exists(os.path.join(path, ".git")):
            raise SystemExit(
                "refusing to run: %s lies inside the git repository at %s.\n"
                "Prompt excerpts must not be storable in version control.\n"
                "Set CLAUDE_USAGE_STATS_HOME to a directory outside any repository."
                % (STATE_DIR, path)
            )
        parent = os.path.dirname(path)
        if parent == path:
            return
        path = parent


def connect():
    """Open the database, creating the state directory and schema if needed."""
    assert_state_dir_outside_git()
    os.makedirs(STATE_DIR, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    migrate(con)
    return con


# Columns added after the first release. CREATE TABLE IF NOT EXISTS does not add
# columns to a table that already exists, so an older database gets them here.
ADDED_SESSION_COLUMNS = (
    "n_external_write",
    "n_subagent_calls",
    "n_subagent_produced",
)


def migrate(con):
    """Add columns that an older database does not have yet. Values stay NULL."""
    have = {r["name"] for r in con.execute("PRAGMA table_info(sessions)")}
    for col in ADDED_SESSION_COLUMNS:
        if col not in have:
            con.execute("ALTER TABLE sessions ADD COLUMN %s INTEGER" % col)
    prompt_cols = {r["name"] for r in con.execute("PRAGMA table_info(prompts)")}
    for col, kind in (
        ("tags", "TEXT"),
        ("agent_s", "REAL"),
        ("stall_s", "REAL"),
        ("wait_s", "REAL"),
        ("agent_end", "REAL"),
        ("stall_tools", "TEXT"),
        ("end_kind", "TEXT"),
    ):
        # An empty set means the table does not exist yet; the schema creates it.
        if prompt_cols and col not in prompt_cols:
            con.execute("ALTER TABLE prompts ADD COLUMN %s %s" % (col, kind))
    # Rows indexed before AUTO_KIND existed. Their transcript may be deleted, so
    # extract.py cannot read them again; the stored cwd is enough for the rule.
    for root in TEMP_ROOTS if {"cwd", "session_kind"} <= have else ():
        con.execute(
            "UPDATE sessions SET session_kind = ?"
            " WHERE COALESCE(session_kind, '') NOT IN (?, 'bg')"
            " AND (cwd = ? OR cwd LIKE ? ESCAPE '\\')",
            (AUTO_KIND, AUTO_KIND, root, _like_prefix(root)),
        )
    con.commit()


def _like_prefix(path):
    """A LIKE pattern that matches every path below path, taken literally."""
    for ch in ("\\", "%", "_"):
        path = path.replace(ch, "\\" + ch)
    return path + "/%"
