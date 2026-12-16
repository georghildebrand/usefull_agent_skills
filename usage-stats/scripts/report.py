#!/usr/bin/env python3
"""Print a weekly usage report as a terminal table.

Wall-clock time per session is stored but never reported: a resumed session
spans days between its first and last record, which made the summed figure
meaningless. Active time counts only gaps shorter than IDLE_GAP_SECONDS.

Usage:
  report.py                       previous completed ISO week
  report.py --week 2026-W36       one specific week
  report.py --weeks 4             the last 4 completed weeks, compared
  report.py --write-snapshot      also write the week to a Markdown file
  report.py --write-snapshot --if-missing
                                  ...but leave an existing snapshot untouched
"""
import argparse
import os
import sys
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (  # noqa: E402
    AUTO_KIND,
    AWAY_SECONDS,
    FALLBACK_CATEGORY,
    WEEKLY_DIR,
    connect,
    load_config,
)
from signals import (  # noqa: E402
    fmt_duration,
    fmt_ratio,
    fmt_tokens,
    is_unmeasured,
    is_zero_output,
    summarise_group,
)

TOPIC_COL = 30


def week_bounds(iso_week):
    """Return (start, end_exclusive) as UTC datetimes for an ISO week string."""
    year, week = iso_week.split("-W")
    monday = date.fromisocalendar(int(year), int(week), 1)
    start = datetime(monday.year, monday.month, monday.day, tzinfo=timezone.utc)
    return start, start + timedelta(days=7)


def previous_weeks(n):
    """The n most recent completed ISO weeks, oldest first."""
    today = datetime.now(timezone.utc).date()
    last_monday = today - timedelta(days=today.weekday())
    weeks = []
    for i in range(n, 0, -1):
        monday = last_monday - timedelta(weeks=i)
        y, w, _ = monday.isocalendar()
        weeks.append("%d-W%02d" % (y, w))
    return weeks


def load_week(con, iso_week, use_categories=False, hidden=()):
    """Sessions and prompts of one week, plus the number of hidden sessions.

    The "topic" key of each session holds the group label: the broad category
    when use_categories is set, otherwise the topic itself. Sessions of a hidden
    category and sessions a program started (session_kind AUTO_KIND) are left
    out and only counted.
    """
    start, end = week_bounds(iso_week)
    if use_categories:
        label = (
            "CASE WHEN c.session_id IS NULL THEN '(unclassified)'"
            " ELSE COALESCE(tc.category, '%s') END" % FALLBACK_CATEGORY
        )
    else:
        label = "COALESCE(c.topic, '(unclassified)')"
    sessions = con.execute(
        """SELECT s.*, %s AS topic
             FROM sessions s
             LEFT JOIN classifications c USING (session_id)
             LEFT JOIN topic_categories tc ON tc.topic = c.topic
            WHERE s.started_at >= ? AND s.started_at < ?
              AND s.n_user_prompts > 0""" % label,
        (start.isoformat(), end.isoformat()),
    ).fetchall()
    kept = [
        s for s in sessions
        if s["topic"] not in hidden and s["session_kind"] != AUTO_KIND
    ]
    hidden_count = len(sessions) - len(kept)
    sessions = kept
    ids = [r["session_id"] for r in sessions]
    prompts = []
    if ids:
        prompts = con.execute(
            "SELECT * FROM prompts WHERE session_id IN (%s)"
            % ",".join("?" * len(ids)),
            ids,
        ).fetchall()
    return sessions, prompts, hidden_count


def group_by_topic(sessions, prompts, threshold):
    by_session = {}
    for p in prompts:
        by_session.setdefault(p["session_id"], []).append(p)
    groups = {}
    for s in sessions:
        groups.setdefault(s["topic"], {"sessions": [], "prompts": []})
        groups[s["topic"]]["sessions"].append(s)
        groups[s["topic"]]["prompts"].extend(by_session.get(s["session_id"], []))
    return {
        topic: summarise_group(g["sessions"], g["prompts"], threshold)
        for topic, g in groups.items()
    }


USAGE_KINDS = (
    ("skill", "skills"),
    ("command", "slash commands"),
    ("mcp", "MCP servers"),
    ("subagent", "subagents"),
    ("cli", "programs in Bash"),
    ("tool", "built-in tools"),
)
TOP_TOOLS = 5
LINE_WIDTH = 78


def wrap_names(prefix, names):
    """Join names with commas and wrap them under a fixed prefix."""
    lines, line = [], prefix
    for name in names:
        piece = name + ", "
        if len(line) + len(piece) > LINE_WIDTH and line.strip():
            lines.append(line.rstrip())
            line = " " * len(prefix)
        line += piece
    lines.append(line.rstrip().rstrip(","))
    return lines


FRICTION_KINDS = ("correction", "steer")
MIN_PROMPTS_FOR_HARD = 5
TOP_HARD = 5
EXCERPT_CHARS = 90


def excerpt(text, limit=EXCERPT_CHARS):
    """One line of at most `limit` characters from a prompt head."""
    flat = " ".join((text or "").split())
    return flat if len(flat) <= limit else flat[: limit - 1] + "…"


def hard_lines(sessions, prompts):
    """Sessions with the most corrections and direction changes.

    A session is hard when the user had to reject or redirect often. Each entry
    shows how the session started and where the first correction or direction
    change came, so the opening prompt can be compared with the later trouble.
    Prompts typed by nobody (kind auto) are not counted.
    """
    out = ["HARDEST SESSIONS (corrections and direction changes)"]
    by_session = {}
    for p in prompts:
        if p["kind"] and p["kind"] != "auto":
            by_session.setdefault(p["session_id"], []).append(p)
    ranked = []
    for s in sessions:
        rows = sorted(by_session.get(s["session_id"], []), key=lambda p: p["turn"])
        friction = [p for p in rows if p["kind"] in FRICTION_KINDS]
        if len(rows) >= MIN_PROMPTS_FOR_HARD and len(friction) >= 2:
            ranked.append((s, rows, friction))
    ranked.sort(key=lambda t: (-len(t[2]), -len(t[2]) / len(t[1])))
    if not ranked:
        return out + ["  none: no session with 2 or more of them in %d prompts"
                      % MIN_PROMPTS_FOR_HARD]
    for s, rows, friction in ranked[:TOP_HARD]:
        corr = sum(1 for p in friction if p["kind"] == "correction")
        out.append(
            "  %d corrections, %d direction changes in %d prompts, %s, %s"
            % (corr, len(friction) - corr, len(rows),
               fmt_duration(s["active_seconds"]), s["topic"])
        )
        out.append("    title:  %s" % excerpt(s["ai_title"] or "(no title)", 70))
        out.append("    start:  %s" % excerpt(rows[0]["text_head"]))
        first = friction[0]
        out.append(
            "    first:  turn %d, %s: %s"
            % (first["turn"], first["kind"], excerpt(first["text_head"]))
        )
    return out


def tag_lines(prompts, error_tags):
    """Hashtags the user wrote to flag a problem, counted per tag; [] when none."""
    counts = {}
    for p in prompts:
        if p["kind"] == "auto":
            continue
        for tag in (p["tags"] or "").split(","):
            if tag:
                counts[tag] = counts.get(tag, 0) + 1
    if not counts:
        return []
    names = ["#%s %d%s" % (t, n, "" if t in error_tags else " (not mapped)")
             for t, n in sorted(counts.items(), key=lambda kv: -kv[1])]
    return ["", "FLAGGED BY YOU (hashtags)"] + wrap_names("  ", names)


END_KIND_LABELS = (
    ("question", "a question to you"),
    ("report", "a finished report"),
    ("tool", "a cut-off tool call"),
    (None, "not known"),
)


def _end_kind(prompt):
    """end_kind of a prompt row; None for a row from before the column existed."""
    try:
        return prompt["end_kind"]
    except (KeyError, IndexError):
        return None


def end_kind_lines(rows):
    """Waits over 10 minutes, grouped by how the turn before them ended.

    A turn that ends on a question waits for a decision. A turn that ends on a
    finished report waits for the user to read it. The split is a heuristic
    from the last message (see extract.turn_end_kind). [] when no wait is that
    long, or when no row carries the information yet.
    """
    long_waits = [
        p for p in rows
        if p["wait_s"] is not None and 600 < p["wait_s"] <= AWAY_SECONDS
    ]
    if not long_waits or all(_end_kind(p) is None for p in long_waits):
        return []
    parts = []
    for key, label in END_KIND_LABELS:
        group = [p["wait_s"] for p in long_waits if _end_kind(p) == key]
        if group:
            parts.append("%s %d (%s)" % (label, len(group), fmt_duration(sum(group))))
    return ["  waits over 10 min after: " + ", ".join(parts)]


def wait_lines(prompts):
    """Where sessions lose time to the user: waiting after a turn, and stalls in it.

    Only typed prompts count. A wait over AWAY_SECONDS means the user was away,
    so it is counted apart and left out of the totals. A stall is a pause of more
    than five minutes inside a turn: a permission question, or a long command or
    background job. The data cannot tell those two apart. [] when nothing is
    measured.
    """
    typed = [p for p in prompts if p["kind"] != "auto"]
    rows = [p for p in typed if p["wait_s"] is not None]
    if not rows:
        return []
    away = [p for p in rows if p["wait_s"] > AWAY_SECONDS]
    waits = sorted(p["wait_s"] for p in rows if p["wait_s"] <= AWAY_SECONDS)
    agent = sum(p["agent_s"] or 0 for p in typed)
    stalls = [p["stall_s"] for p in typed if (p["stall_s"] or 0) > 0]
    out = ["", "WAITING FOR YOU"]
    out.append(
        "  %d typed prompts with a measured wait; %d absence%s over %d h left out"
        % (len(rows), len(away), "" if len(away) == 1 else "s",
           AWAY_SECONDS // 3600)
    )
    if waits:
        over10 = sum(1 for w in waits if w > 600)
        over30 = sum(1 for w in waits if w > 1800)
        out.append(
            "  agent worked %s, sessions waited %s after a turn; median wait %s"
            % (fmt_duration(agent), fmt_duration(sum(waits)),
               fmt_duration(waits[len(waits) // 2]))
        )
        out.append(
            "  %d of %d waits over 10 min, %d over 30 min"
            % (over10, len(waits), over30)
        )
        out.extend(end_kind_lines(rows))
    if stalls:
        out.append(
            "  %d turns stalled over 5 min inside the turn, %s in total"
            " (permission question or long job)"
            % (len(stalls), fmt_duration(sum(stalls)))
        )
    return out


# Stalls are grouped by the tool that was pending when the silence ended. A tool
# that finishes at once (a question to the user, an edit) can only be slow when a
# person has to answer, so those two groups are the sure part of the user's wait.
STALL_SURE = ("question to you", "edit tool")
STALL_CLASSES = (
    ("AskUserQuestion", "question to you"),
    ("Edit", "edit tool"), ("Write", "edit tool"), ("MultiEdit", "edit tool"),
    ("NotebookEdit", "edit tool"),
    ("Bash", "shell command"),
    ("Agent", "subagent running"), ("Task", "subagent running"),
    ("Monitor", "waiting tool"), ("TaskOutput", "waiting tool"),
    ("ScheduleWakeup", "waiting tool"),
    ("Read", "read or web tool"), ("Grep", "read or web tool"),
    ("Glob", "read or web tool"), ("WebFetch", "read or web tool"),
    ("WebSearch", "read or web tool"),
)


def stall_class(tool):
    for name, label in STALL_CLASSES:
        if tool == name:
            return label
    if tool.startswith("mcp__"):
        return "MCP tool"
    if tool == "(background event)":
        return "background event"
    if tool == "(none)":
        return "no tool (model or other)"
    return "other tool"


def stall_lines(prompts):
    """Stalls inside a turn, grouped by the tool that was pending. [] without data."""
    groups = {}
    for p in prompts:
        if p["kind"] == "auto" or not p["stall_tools"]:
            continue
        for item in p["stall_tools"].split(","):
            tool, _, secs = item.rpartition(":")
            if secs.isdigit():
                groups.setdefault(stall_class(tool), []).append(int(secs))
    if not groups:
        return []
    total = sum(sum(v) for v in groups.values())
    sure = sum(sum(v) for k, v in groups.items() if k in STALL_SURE)
    out = ["", "STALLS INSIDE A TURN (pause over 5 min, by the tool that was pending)"]
    for label, secs in sorted(groups.items(), key=lambda kv: -sum(kv[1])):
        secs.sort()
        out.append(
            "  %-26s %4d stalls  %8s  median %s"
            % (label, len(secs), fmt_duration(sum(secs)), fmt_duration(secs[len(secs) // 2]))
        )
    bg = sum(groups.get("background event", []))
    out.append(
        "  waiting for you for sure (question, edit tool): %s of %s; a background event"
        " (finished job, timer) woke the agent after %s; the rest may be a permission"
        " question or a long run" % (fmt_duration(sure), fmt_duration(total), fmt_duration(bg))
    )
    return out


ATTENTION_MIN_PROMPTS = 5   # a day needs this many typed prompts to count
SLOT_SECONDS = 300          # a typed prompt shows the user was there in this slot


def _epoch(iso):
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
    except (AttributeError, ValueError):
        return None


def _merge(intervals):
    """Union of (start, end) intervals as a sorted list."""
    out = []
    for s, e in sorted(i for i in intervals if i[1] > i[0]):
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out


def _overlap(start, end, merged):
    """Seconds of (start, end) that lie inside a merged interval list."""
    return sum(max(0.0, min(end, e) - max(start, s)) for s, e in merged)


def attention_stats(prompts):
    """Numbers behind the ATTENTION section; None when no day has enough data.

    A typed turn is busy from the prompt to the end of the agent's work. Stalls
    inside a turn are part of that span, because the transcript cannot place
    them. So "some session working" is shown as a range: the lower bound uses
    only turns without a stall, the upper bound uses all turns.
    """
    turns = []
    for p in prompts:
        if p["kind"] == "auto" or p["agent_end"] is None:
            continue
        t0 = _epoch(p["ts"])
        if t0 is None:
            continue
        turns.append({
            "sid": p["session_id"], "t0": t0, "t1": max(t0, p["agent_end"]),
            "stall": (p["stall_s"] or 0) > 0, "wait": p["wait_s"],
        })
    by_day = {}
    for t in turns:
        by_day.setdefault(datetime.fromtimestamp(t["t0"]).date(), []).append(t)
    days = {d: ts for d, ts in by_day.items() if len(ts) >= ATTENTION_MIN_PROMPTS}
    if not days:
        return None
    spans, busy_low, busy_high, slots = [], 0.0, 0.0, 0
    idle = {"short": 0.0, "mid": 0.0, "long": 0.0}
    for ts in days.values():
        start = min(t["t0"] for t in ts)
        end = max(t["t1"] for t in ts)
        spans.append(end - start)
        high = _merge([(t["t0"], t["t1"]) for t in ts])
        low = _merge([(t["t0"], t["t1"]) for t in ts if not t["stall"]])
        busy_high += sum(e - s for s, e in high)
        busy_low += sum(e - s for s, e in low)
        slots += len({int(t["t0"] // SLOT_SECONDS) for t in ts})
        cursor = start
        for s, e in high + [(end, end)]:
            gap = s - cursor
            if gap > 0:
                key = "short" if gap <= 300 else "mid" if gap <= 1800 else "long"
                idle[key] += gap
            cursor = max(cursor, e)
    # A wait is covered when a different session works during it.
    all_turns = [t for ts in days.values() for t in ts]
    total_wait = covered = covered_high = 0.0
    for t in all_turns:
        if t["wait"] is None or t["wait"] > AWAY_SECONDS or t["wait"] <= 0:
            continue
        w0 = t["t1"]
        w1 = w0 + t["wait"]
        near = [
            o for o in all_turns
            if o["sid"] != t["sid"] and o["t1"] > w0 and o["t0"] < w1
        ]
        total_wait += t["wait"]
        covered += _overlap(
            w0, w1, _merge([(o["t0"], o["t1"]) for o in near if not o["stall"]])
        )
        covered_high += _overlap(w0, w1, _merge([(o["t0"], o["t1"]) for o in near]))
    spans.sort()
    return {
        "days": len(days), "median_span": spans[len(spans) // 2],
        "span": sum(spans), "busy_low": busy_low, "busy_high": busy_high,
        "idle": idle, "slots": slots, "wait": total_wait, "covered": covered,
        "covered_high": covered_high,
    }


def attention_lines(prompts):
    s = attention_stats(prompts)
    if s is None:
        return []
    span = s["span"] or 1.0
    idle_total = sum(s["idle"].values())
    out = ["", "ATTENTION (workdays with at least %d typed prompts)" % ATTENTION_MIN_PROMPTS]
    out.append(
        "  %d days, median %s from the first prompt to the last agent work"
        % (s["days"], fmt_duration(s["median_span"]))
    )
    out.append(
        "  some session working: %d%% to %d%% of that time (stalls counted at the"
        " upper end)" % (round(100 * s["busy_low"] / span), round(100 * s["busy_high"] / span))
    )
    out.append(
        "  no session working: %s in total; %s in gaps up to 5 min, %s in 5 to 30 min,"
        " %s in gaps over 30 min"
        % (fmt_duration(idle_total), fmt_duration(s["idle"]["short"]),
           fmt_duration(s["idle"]["mid"]), fmt_duration(s["idle"]["long"]))
    )
    out.append(
        "  5-minute slots with a typed prompt: %d (%s), a lower bound of your active time"
        % (s["slots"], fmt_duration(s["slots"] * SLOT_SECONDS))
    )
    if s["wait"]:
        out.append(
            "  waits (up to 4 h) during which another session worked: %d%% to %d%% of %s"
            % (round(100 * s["covered"] / s["wait"]),
               round(100 * s["covered_high"] / s["wait"]), fmt_duration(s["wait"]))
        )
    return out


def tool_lines(con, sessions, noise):
    """Most used tools, skills, MCP servers, subagents and programs of a week."""
    out = ["TOOLS USED (calls)"]
    ids = [s["session_id"] for s in sessions]
    if not ids:
        return out + ["  no sessions"]
    marks = ",".join("?" * len(ids))
    rows = con.execute(
        "SELECT kind, name, SUM(calls) AS calls FROM tool_usage"
        " WHERE session_id IN (%s) GROUP BY kind, name" % marks,
        ids,
    ).fetchall()
    have = {
        r["session_id"]
        for r in con.execute(
            "SELECT DISTINCT session_id FROM tool_usage"
            " WHERE session_id IN (%s)" % marks,
            ids,
        )
    }
    missing = sum(
        1 for s in sessions
        if s["session_id"] not in have and (s["n_tool_calls"] or 0) > 0
    )
    for kind, label in USAGE_KINDS:
        picked = sorted(
            (r for r in rows if r["kind"] == kind
             and not (kind == "cli" and r["name"] in noise)),
            key=lambda r: (-r["calls"], r["name"]),
        )[:TOP_TOOLS]
        if picked:
            out.extend(
                wrap_names(
                    "  %-17s" % label,
                    ["%s %d" % (r["name"], r["calls"]) for r in picked],
                )
            )
    if len(out) == 1:
        out.append("  no tool data for this week yet; run extract.py --all")
    if missing:
        out.append(
            "  %d sessions have no tool data (transcript gone or indexed earlier)"
            % missing
        )
    return out


def unused_lines(con, end, days):
    """Installed skills, subagents and MCP servers that no session used lately."""
    out = ["INSTALLED BUT NOT USED (last %d days up to this week)" % days]
    inventory = con.execute("SELECT kind, name, seen_at FROM inventory").fetchall()
    if not inventory:
        return out + ["  no inventory yet; run inventory.py"]
    start = end - timedelta(days=days)
    used = {
        (r["kind"], r["name"])
        for r in con.execute(
            "SELECT DISTINCT tu.kind, tu.name FROM tool_usage tu"
            " JOIN sessions s USING (session_id)"
            " WHERE s.started_at >= ? AND s.started_at < ?",
            (start.isoformat(), end.isoformat()),
        )
    }
    measured = con.execute(
        "SELECT COUNT(DISTINCT tu.session_id) FROM tool_usage tu"
        " JOIN sessions s USING (session_id)"
        " WHERE s.started_at >= ? AND s.started_at < ?",
        (start.isoformat(), end.isoformat()),
    ).fetchone()[0]
    out.append(
        "  basis: %d sessions with tool data; installed list as of %s"
        % (measured, str(inventory[0]["seen_at"])[:10])
    )
    for kind, label in (("skill", "skills"), ("subagent", "subagents"), ("mcp", "MCP servers")):
        names = sorted(r["name"] for r in inventory if r["kind"] == kind)
        unused = [
            n for n in names
            if (kind, n) not in used
            and not (kind == "skill" and ("command", n) in used)
        ]
        if not names:
            continue
        out.append("  %s: %d of %d unused" % (label, len(unused), len(names)))
        shown = unused[:40]
        if shown:
            out.extend(wrap_names("    ", shown))
        if len(unused) > len(shown):
            out.append("    ... and %d more" % (len(unused) - len(shown)))
    return out


def render_week(con, iso_week, threshold, use_categories=False, hidden=()):
    """Return the report for one week as a list of text lines."""
    sessions, prompts, hidden_count = load_week(
        con, iso_week, use_categories, hidden
    )
    start, end = week_bounds(iso_week)
    out = []
    out.append(
        "Week %s  (%s to %s)"
        % (iso_week, start.date(), (end - timedelta(days=1)).date())
    )
    if not sessions:
        out.append("  no sessions with prompts in this week")
        return out

    classified = sum(1 for s in sessions if s["topic"] != "(unclassified)")
    kinded = sum(1 for p in prompts if p["kind"])
    out.append(
        "Basis: %d sessions, %d with a topic; %d of %d prompts labelled"
        % (len(sessions), classified, kinded, len(prompts))
    )
    if prompts and kinded < 0.8 * len(prompts):
        # Both causes for a missing label sit late in a session: the cap on
        # prompts per session, and the model omitting turns near the end of a
        # long list. Late prompts are the ones more likely to be corrections,
        # so Corr and Steer below are floors, not measurements.
        out.append(
            "        only %d%% labelled, and the unlabelled ones sit late in"
            " long sessions," % round(100.0 * kinded / len(prompts))
        )
        out.append(
            "        so Corr and Steer are lower bounds rather than measurements"
        )
    interactive = sum(1 for s in sessions if s["session_kind"] != "bg")
    out.append(
        "        %d interactive, %d background jobs"
        % (interactive, len(sessions) - interactive)
    )
    if hidden_count:
        out.append(
            "        %d automatic sessions are not counted" % hidden_count
        )
    out.append("")

    groups = group_by_topic(sessions, prompts, threshold)
    # Sort by the user's own time, which is the question the report answers.
    order = sorted(groups.items(), key=lambda kv: -kv[1]["active_interactive"])

    fmt = "%-*s %5s %9s %9s %8s %7s %7s %6s"
    header = fmt % (
        TOPIC_COL, "Topic", "Sess", "You", "Backgrd", "Out-tok", "Corr", "Steer", "->Edit",
    )
    out.append(header)
    out.append("-" * len(header))

    def line(label, g):
        return fmt % (
            TOPIC_COL,
            label[:TOPIC_COL],
            g["sessions"],
            fmt_duration(g["active_interactive"]),
            fmt_duration(g["active_background"]),
            fmt_tokens(g["tokens_out"]),
            fmt_ratio(g["correction_ratio"]),
            fmt_ratio(g["steer_ratio"]),
            "-" if g["median_first_edit_turn"] is None
            else "%g" % g["median_first_edit_turn"],
        )

    for topic, g in order:
        out.append(line(topic, g))
    total = summarise_group(sessions, prompts, threshold)
    out.append("-" * len(header))
    out.append(line("TOTAL", total))
    out.append("")
    out.append("You = active time in interactive sessions, the time you spent. This")
    out.append("        is a lower bound: a pause longer than 5 minutes is dropped,")
    out.append("        so reading a long answer before replying is not counted.")
    out.append("Backgrd = active time of background jobs, which ran without you")
    out.append("        watching. The two are never added together.")
    out.append("Corr = share of prompts that reject or fix the previous answer.")
    out.append("Steer = share that change direction mid-task; high means the goal")
    out.append("        was unclear at the start, which needs a different fix.")
    out.append("->Edit = median number of prompts before the first file change.")
    out.append("")

    out.append("WHERE EFFORT PRODUCED NOTHING")
    zero = [s for s in sessions if is_zero_output(s, threshold)]
    unmeasured = [s for s in sessions if is_unmeasured(s, threshold)]
    if not zero:
        out.append("  none: every measured session above the token threshold"
                   " changed something")
    else:
        out.append(
            "  %d sessions spent over %s output tokens with no file edit, no"
            " commit," % (len(zero), fmt_tokens(threshold))
        )
        out.append("  no external write and no subagent result,")
        out.append(
            "  %s of active time in total."
            % fmt_duration(sum(s["active_seconds"] or 0 for s in zero))
        )
        for s in sorted(zero, key=lambda r: -(r["active_seconds"] or 0))[:8]:
            out.append(
                "    %8s  %3d prompts  %-24s %s"
                % (
                    fmt_duration(s["active_seconds"]),
                    s["n_user_prompts"],
                    s["topic"][:24],
                    (s["ai_title"] or "(no title)")[:40],
                )
            )
    if unmeasured:
        # Not listed above: the transcript was gone before the external-write
        # counters existed, so the result is unknown, not zero.
        out.append(
            "  not measurable: %d sessions above the threshold, %s of active time"
            % (
                len(unmeasured),
                fmt_duration(sum(s["active_seconds"] or 0 for s in unmeasured)),
            )
        )
        out.append("  (no file edit or commit; external writes were never counted)")
    out.append("")

    out.append("PROMPT KINDS")
    counts = {}
    for p in prompts:
        if p["kind"] and p["kind"] != "auto":
            counts[p["kind"]] = counts.get(p["kind"], 0) + 1
    if not counts:
        out.append("  no prompts labelled yet; run classify.py")
    else:
        n = sum(counts.values())
        out.append(
            "  "
            + "   ".join(
                "%s %d%%" % (k, round(v / n * 100))
                for k, v in sorted(counts.items(), key=lambda kv: -kv[1])
            )
        )
        out.append("  (%d labelled prompts)" % n)
    cfg = load_config()
    out.extend(tag_lines(prompts, cfg.get("error_tags") or {}))
    out.extend(wait_lines(prompts))
    out.extend(attention_lines(prompts))
    out.extend(stall_lines(prompts))
    out.append("")
    out.extend(hard_lines(sessions, prompts))
    out.append("")
    out.extend(tool_lines(con, sessions, set(cfg["cli_noise"])))
    out.append("")
    out.extend(unused_lines(con, end, cfg["unused_after_days"]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--week", help="ISO week, e.g. 2026-W36")
    ap.add_argument("--weeks", type=int, help="compare the last N completed weeks")
    ap.add_argument("--write-snapshot", action="store_true")
    ap.add_argument(
        "--if-missing",
        action="store_true",
        help="with --write-snapshot: skip a week whose snapshot file exists",
    )
    args = ap.parse_args()

    cfg = load_config()
    threshold = cfg["zero_output_token_threshold"]
    con = connect()

    weeks = [args.week] if args.week else previous_weeks(args.weeks or 1)
    for i, wk in enumerate(weeks):
        path = os.path.join(WEEKLY_DIR, "%s.md" % wk)
        if args.write_snapshot and args.if_missing and os.path.exists(path):
            print("snapshot for %s exists, nothing to do: %s" % (wk, path))
            continue
        if i:
            print("\n" + "=" * 72 + "\n")
        lines = render_week(
            con,
            wk,
            threshold,
            bool(cfg["categories"]),
            tuple(cfg["hidden_categories"]),
        )
        print("\n".join(lines))
        if args.write_snapshot:
            os.makedirs(WEEKLY_DIR, exist_ok=True)
            with open(path, "w") as fh:
                fh.write("# Claude Code usage, week %s\n\n```\n" % wk)
                fh.write("\n".join(lines))
                fh.write("\n```\n")
            print("\nsnapshot written to %s" % path)


if __name__ == "__main__":
    main()
