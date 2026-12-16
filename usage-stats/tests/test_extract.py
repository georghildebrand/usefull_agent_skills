#!/usr/bin/env python3
"""Tests for extract.py and signals.py against a synthetic transcript.

The fixture is hand-written. Copying a real transcript into this repository
would publish real prompts, so no test ever reads ~/.claude/projects.

Run: python3 usage-stats/tests/test_extract.py
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE = os.path.join(HERE, "fixtures", "sample_session.jsonl")

# Point every write path at a throwaway directory before importing the plugin.
_TMP = tempfile.mkdtemp(prefix="usage-stats-test-")
os.environ["CLAUDE_USAGE_STATS_HOME"] = _TMP

sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import common  # noqa: E402
import extract  # noqa: E402
import signals  # noqa: E402
from common import connect  # noqa: E402


class ExtractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = connect()
        extract.store(cls.con, extract.extract_file(FIXTURE))
        cls.row = cls.con.execute(
            "SELECT * FROM sessions WHERE session_id = 'fixture-s1'"
        ).fetchone()

    def test_counts_only_human_prompts(self):
        # Three human prompts. The tool_result record and the isMeta record
        # both carry role "user" and must not be counted.
        self.assertEqual(self.row["n_user_prompts"], 3)

    def test_assistant_and_token_totals(self):
        self.assertEqual(self.row["n_assistant"], 3)
        self.assertEqual(self.row["tokens_in"], 300)
        self.assertEqual(self.row["tokens_out"], 110)
        self.assertEqual(self.row["tokens_cache_read"], 10)
        self.assertEqual(self.row["tokens_cache_write"], 20)

    def test_tool_counters(self):
        self.assertEqual(self.row["n_tool_calls"], 3)
        self.assertEqual(self.row["n_edit"], 1)
        self.assertEqual(self.row["n_write"], 0)
        self.assertEqual(self.row["n_bash"], 2)
        self.assertEqual(self.row["n_commits"], 1)

    def test_first_edit_turn(self):
        # The Edit happens while answering the second prompt.
        self.assertEqual(self.row["first_edit_turn"], 2)

    def test_wall_time_includes_the_gap_active_time_does_not(self):
        # Records span 3610 seconds, but one gap of 3560 seconds exceeds
        # IDLE_GAP_SECONDS and is excluded from active time.
        self.assertAlmostEqual(self.row["wall_seconds"], 3610.0, places=3)
        self.assertAlmostEqual(self.row["active_seconds"], 50.0, places=3)

    def test_metadata(self):
        self.assertEqual(self.row["session_kind"], "bg")
        self.assertEqual(self.row["git_branch"], "main")
        self.assertEqual(self.row["ai_title"], "add retry to http client")
        self.assertEqual(self.row["repo"], "nonexistent-repo-fixture")

    def test_injected_context_is_stripped_from_the_stored_prompt(self):
        head = self.con.execute(
            "SELECT text_head FROM prompts WHERE session_id='fixture-s1' AND turn=2"
        ).fetchone()["text_head"]
        self.assertEqual(head, "no, that is wrong")

    def test_reextracting_keeps_assigned_kinds(self):
        self.con.execute(
            "UPDATE prompts SET kind='correction'"
            " WHERE session_id='fixture-s1' AND turn=2"
        )
        self.con.commit()
        extract.store(self.con, extract.extract_file(FIXTURE))
        kind = self.con.execute(
            "SELECT kind FROM prompts WHERE session_id='fixture-s1' AND turn=2"
        ).fetchone()["kind"]
        self.assertEqual(kind, "correction")


class SignalsTest(unittest.TestCase):
    def test_ratios_ignore_unclassified_prompts(self):
        rows = [
            {"kind": "task"},
            {"kind": "correction"},
            {"kind": None},
            {"kind": None},
        ]
        # Two prompts carry a kind, one of them is a correction.
        self.assertAlmostEqual(signals.kind_ratio(rows, "correction"), 0.5)
        self.assertAlmostEqual(signals.kind_ratio(rows, "steer"), 0.0)

    def test_auto_prompts_stay_out_of_the_denominator(self):
        rows = [{"kind": "task"}, {"kind": "correction"}, {"kind": "auto"}] * 2
        self.assertAlmostEqual(signals.kind_ratio(rows, "correction"), 0.5)
        self.assertIsNone(signals.kind_ratio([{"kind": "auto"}], "correction"))

    def test_ratio_of_empty_input_is_none(self):
        self.assertIsNone(signals.kind_ratio([], "correction"))
        self.assertIsNone(signals.kind_ratio([{"kind": None}], "correction"))

    def test_median_skips_sessions_without_an_edit(self):
        rows = [
            {"first_edit_turn": 1},
            {"first_edit_turn": 3},
            {"first_edit_turn": None},
        ]
        self.assertEqual(signals.median_first_edit_turn(rows), 2.0)
        self.assertIsNone(signals.median_first_edit_turn([{"first_edit_turn": None}]))

    BASE = {
        "tokens_out": 60000,
        "n_edit": 0,
        "n_write": 0,
        "n_commits": 0,
        "n_external_write": 0,
        "n_subagent_produced": 0,
    }

    def row(self, **changes):
        return dict(self.BASE, **changes)

    def test_zero_output_needs_tokens_and_no_result(self):
        self.assertTrue(signals.is_zero_output(self.row(), 50000))
        self.assertFalse(signals.is_zero_output(self.row(n_edit=2), 50000))
        self.assertFalse(signals.is_zero_output(self.row(tokens_out=100), 50000))

    def test_external_write_and_subagent_result_count_as_a_result(self):
        self.assertFalse(signals.is_zero_output(self.row(n_external_write=1), 50000))
        self.assertFalse(
            signals.is_zero_output(self.row(n_subagent_produced=3), 50000)
        )

    def test_session_never_measured_is_not_called_empty(self):
        # NULL columns: the row predates the counters and its transcript is gone.
        old = self.row(n_external_write=None, n_subagent_produced=None)
        self.assertFalse(signals.is_zero_output(old, 50000))
        self.assertTrue(signals.is_unmeasured(old, 50000))
        self.assertEqual(signals.result_status(old, 50000), "unmeasured")

    def test_file_edit_settles_the_result_even_without_the_new_counters(self):
        old = self.row(n_edit=1, n_external_write=None, n_subagent_produced=None)
        self.assertEqual(signals.result_status(old, 50000), "produced")
        self.assertFalse(signals.is_unmeasured(old, 50000))

    def test_summary_counts_unmeasured_sessions_separately(self):
        old = dict(
            self.row(n_external_write=None, n_subagent_produced=None),
            active_seconds=120,
            wall_seconds=0,
            session_kind=None,
            first_edit_turn=None,
        )
        summary = signals.summarise_group([old], [], 50000)
        self.assertEqual(summary["unmeasured_sessions"], 1)
        self.assertEqual(summary["unmeasured_seconds"], 120)
        self.assertEqual(summary["zero_output_sessions"], 0)


def _write_jsonl(path, records):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        for rec in records:
            fh.write(json.dumps(rec) + "\n")


def _assistant(session_id, ts, *tool_uses):
    return {
        "type": "assistant",
        "sessionId": session_id,
        "timestamp": ts,
        "message": {
            "model": "m",
            "usage": {"output_tokens": 10},
            "content": [
                {"type": "tool_use", "name": name, "input": inp}
                for name, inp in tool_uses
            ],
        },
    }


class ExternalResultTest(unittest.TestCase):
    """Writes that leave no file edit behind must count as a result."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="usage-stats-ext-")
        sid = "ext-s1"
        main = os.path.join(cls.dir, "proj", sid + ".jsonl")
        _write_jsonl(
            main,
            [
                {
                    "type": "user",
                    "sessionId": sid,
                    "timestamp": "2026-01-01T10:00:00Z",
                    "message": {"role": "user", "content": "do it"},
                },
                _assistant(
                    sid,
                    "2026-01-01T10:00:10Z",
                    ("mcp__notes__commit_episode", {}),
                    ("mcp__notes__recall", {}),  # a read
                    ("mcp__notes__todo_list", {}),  # a read
                    ("Bash", {"command": "git push origin main"}),
                    ("Bash", {"command": "git status"}),  # a read
                    ("Agent", {"prompt": "x"}),
                ),
            ],
        )
        # A subagent that edited a file and wrote to a system. Nested on purpose.
        sub = os.path.join(cls.dir, "proj", sid, "subagents", "workflows", "a.jsonl")
        _write_jsonl(
            sub,
            [
                _assistant(
                    sid,
                    "2026-01-01T10:00:20Z",
                    ("Edit", {}),
                    ("mcp__x__createJiraIssue", {}),
                    ("Read", {}),
                )
            ],
        )
        con = connect()
        extract.store(con, extract.extract_file(main))
        cls.row = con.execute(
            "SELECT * FROM sessions WHERE session_id = ?", (sid,)
        ).fetchone()

    def test_mcp_writes_and_bash_pushes_count_reads_do_not(self):
        # commit_episode and git push count. recall, todo_list and
        # git status are reads.
        self.assertEqual(self.row["n_external_write"], 2)

    def test_subagent_calls_are_counted(self):
        self.assertEqual(self.row["n_subagent_calls"], 1)

    def test_subagent_results_are_summed_from_the_nested_folder(self):
        # One Edit and one createJiraIssue. Read is not a result.
        self.assertEqual(self.row["n_subagent_produced"], 2)

    def test_session_has_no_own_file_edit_yet_produced_something(self):
        self.assertEqual(self.row["n_edit"], 0)
        row = dict(self.row, tokens_out=60000)
        self.assertEqual(signals.result_status(row, 50000), "produced")


class LabelGapsTest(unittest.TestCase):
    """The gap pass labels what the first pass left out, and nothing else."""

    @classmethod
    def setUpClass(cls):
        import classify

        cls.classify = classify
        cls.con = connect()
        cls.con.execute(
            "INSERT INTO sessions (session_id, transcript_path, transcript_mtime,"
            " n_user_prompts) VALUES ('gap-s1', '/x', 0, 45)"
        )
        # 45 prompts. Turns 1-40 are labelled except turn 3; turns 41-45 never were.
        for turn in range(1, 46):
            kind = "task" if turn <= 40 and turn != 3 else None
            cls.con.execute(
                "INSERT INTO prompts (session_id, turn, text_head, kind)"
                " VALUES ('gap-s1', ?, ?, ?)",
                (turn, "prompt %d" % turn, kind),
            )
        cls.con.commit()
        cls.segments = [
            s for s in classify.unlabelled_segments(cls.con)
            if s["session_id"] == "gap-s1"
        ]

    def test_a_gap_inside_the_cap_and_the_prompts_past_it_both_form_segments(self):
        self.assertEqual(len(self.segments), 2)
        self.assertEqual(
            [len(s["prompts"]) for s in self.segments], [40, 5]
        )

    def test_labelled_prompts_are_shown_as_context(self):
        text = self.classify.build_segment_prompt(self.segments[:1])
        self.assertIn("1 [task]: prompt 1", text)
        self.assertIn("\n3: prompt 3", text)

    def test_apply_fills_gaps_and_never_replaces_a_stored_kind(self):
        reply = {
            1: {"kinds": {"3": "correction", "1": "steer"}},
            2: {"kinds": {"41": "task", "45": "bogus"}},
        }
        labelled = self.classify.apply_kinds(self.con, self.segments, reply)
        self.assertEqual(labelled, 2)  # turn 3 and turn 41
        kinds = dict(
            self.con.execute(
                "SELECT turn, kind FROM prompts WHERE session_id='gap-s1'"
                " AND turn IN (1, 3, 41, 45)"
            ).fetchall()
        )
        self.assertEqual(kinds, {1: "task", 3: "correction", 41: "task", 45: None})


class CategoryTest(unittest.TestCase):
    """Topics are grouped into broad categories, and some categories are hidden."""

    CATEGORIES = {"build": "code and tests", "auto": "tool calls"}

    def test_reply_keeps_allowed_categories_and_sends_the_rest_to_other(self):
        import classify

        text = '```json\n{"fix-bug": "build", "warmup": "auto", "x": "nonsense"}\n```'
        mapping = classify.parse_category_reply(
            text, ["fix-bug", "warmup", "x", "missing"], self.CATEGORIES
        )
        self.assertEqual(
            mapping,
            {"fix-bug": "build", "warmup": "auto", "x": "other", "missing": "other"},
        )

    def test_week_groups_by_category_and_hides_automatic_sessions(self):
        import report

        con = connect()
        rows = [
            ("cat-s1", "fix-bug", "build"),
            ("cat-s2", "add-tests", "build"),
            ("cat-s3", "warmup", "auto"),
            ("cat-s4", "odd-job", None),  # topic without a category
        ]
        for sid, topic, category in rows:
            con.execute(
                "INSERT INTO sessions (session_id, transcript_path,"
                " transcript_mtime, started_at, n_user_prompts)"
                " VALUES (?, '/x', 0, '2020-03-03T10:00:00+00:00', 1)",
                (sid,),
            )
            con.execute(
                "INSERT INTO classifications (session_id, topic) VALUES (?, ?)",
                (sid, topic),
            )
            if category:
                con.execute(
                    "INSERT INTO topic_categories (topic, category)"
                    " VALUES (?, ?)",
                    (topic, category),
                )
        con.commit()
        sessions, _prompts, hidden = report.load_week(
            con, "2020-W10", use_categories=True, hidden=("auto",)
        )
        labels = sorted(s["topic"] for s in sessions)
        self.assertEqual(labels, ["build", "build", "other"])
        self.assertEqual(hidden, 1)
        # Without categories the week is grouped by topic and nothing is hidden.
        sessions, _prompts, hidden = report.load_week(con, "2020-W10")
        self.assertEqual(len(sessions), 4)
        self.assertEqual(hidden, 0)


class HardSessionTest(unittest.TestCase):
    """The hardest sessions are those with the most corrections and steers."""

    def test_ranking_and_excerpts(self):
        import report

        def session(sid, title):
            return {"session_id": sid, "ai_title": title, "topic": "build",
                    "active_seconds": 600}

        def prompts(sid, kinds):
            return [
                {"session_id": sid, "turn": i, "kind": k, "text_head": "%s %d" % (sid, i)}
                for i, k in enumerate(kinds, 1)
            ]

        sessions = [session("calm", "calm one"), session("rough", "rough one"),
                    session("short", "too short")]
        rows = (
            prompts("calm", ["task", "task", "info_request", "task", "task"])
            + prompts("rough", ["task", "auto", "steer", "correction", "correction", "task"])
            + prompts("short", ["correction", "steer"])
        )
        text = "\n".join(report.hard_lines(sessions, rows))
        self.assertIn("2 corrections, 1 direction changes in 5 prompts", text)
        self.assertIn("title:  rough one", text)
        self.assertIn("start:  rough 1", text)
        # The auto prompt is skipped, so the first steer is the third counted turn.
        self.assertIn("first:  turn 3, steer: rough 3", text)
        self.assertNotIn("calm one", text)
        self.assertNotIn("too short", text)  # fewer than 5 prompts

    def test_nothing_to_show(self):
        import report

        text = "\n".join(report.hard_lines([], []))
        self.assertIn("none", text)


class UsageTest(unittest.TestCase):
    """Counting which tools, skills, servers and programs a session used."""

    def test_programs_come_from_the_first_word_of_each_command_part(self):
        self.assertEqual(
            extract.cli_names("rtk git status && FOO=1 make test | tee out.txt"),
            ["git", "make", "tee"],
        )
        # Quoted text and here-document bodies are data, not programs.
        self.assertEqual(
            extract.cli_names("python3 -c 'import os; print(1)'"), ["python3"]
        )
        self.assertEqual(
            extract.cli_names("tool --x <<'TEXT'\nnot-a-program\nTEXT"), ["tool"]
        )
        self.assertEqual(extract.cli_names("/usr/local/bin/graphify build"), ["graphify"])

    def test_a_session_counts_every_kind(self):
        d = tempfile.mkdtemp(prefix="usage-stats-use-")
        sid = "use-s1"
        main = os.path.join(d, "proj", sid + ".jsonl")
        _write_jsonl(
            main,
            [
                {
                    "type": "user",
                    "sessionId": sid,
                    "timestamp": "2026-01-01T10:00:00Z",
                    "message": {
                        "role": "user",
                        "content": "<command-name>/statustable</command-name>",
                    },
                },
                _assistant(
                    sid,
                    "2026-01-01T10:00:05Z",
                    ("Skill", {"skill": "text-writer"}),
                    ("Skill", {"skill": "text-writer"}),
                    ("mcp__notes__recall", {}),
                    ("mcp__notes__commit_episode", {}),
                    ("Agent", {"subagent_type": "Explore"}),
                    ("Agent", {}),
                    ("Bash", {"command": "make test && git status"}),
                    ("Read", {}),
                ),
            ],
        )
        con = connect()
        extract.store(con, extract.extract_file(main))
        got = {
            (r["kind"], r["name"]): r["calls"]
            for r in con.execute(
                "SELECT kind, name, calls FROM tool_usage WHERE session_id = ?",
                (sid,),
            )
        }
        self.assertEqual(got[("skill", "text-writer")], 2)
        self.assertEqual(got[("command", "statustable")], 1)
        self.assertEqual(got[("mcp", "notes")], 2)  # per server, not per tool
        self.assertEqual(got[("subagent", "Explore")], 1)
        self.assertEqual(got[("subagent", "general-purpose")], 1)
        self.assertEqual(got[("tool", "Bash")], 1)
        self.assertEqual(got[("cli", "make")], 1)
        self.assertEqual(got[("cli", "git")], 1)
        self.assertEqual(got[("tool", "Read")], 1)


class InventoryTest(unittest.TestCase):
    """The installed list holds names only and follows the usage-name format."""

    def test_names_of_skills_agents_and_servers(self):
        import inventory

        home = tempfile.mkdtemp(prefix="usage-stats-home-")
        os.makedirs(os.path.join(home, "skills", "my-skill"))
        open(os.path.join(home, "skills", "my-skill", "SKILL.md"), "w").close()
        os.makedirs(os.path.join(home, "skills", "not-a-skill"))
        os.makedirs(os.path.join(home, "agents"))
        open(os.path.join(home, "agents", "my-agent.md"), "w").close()
        plugin = os.path.join(home, "cache", "pl")
        os.makedirs(os.path.join(plugin, "skills", "sk"))
        open(os.path.join(plugin, "skills", "sk", "SKILL.md"), "w").close()
        os.makedirs(os.path.join(plugin, "agents"))
        open(os.path.join(plugin, "agents", "ag.md"), "w").close()
        with open(os.path.join(plugin, ".mcp.json"), "w") as fh:
            json.dump({"mcpServers": {"srv": {"command": "SECRET"}}}, fh)
        os.makedirs(os.path.join(home, "plugins"))
        with open(os.path.join(home, "plugins", "installed_plugins.json"), "w") as fh:
            json.dump({"plugins": {"pl@market": [{"installPath": plugin}]}}, fh)
        with open(os.path.join(home, "settings.json"), "w") as fh:
            json.dump({"enabledPlugins": {"pl@market": True}}, fh)
        settings = os.path.join(home, "user.json")
        with open(settings, "w") as fh:
            json.dump(
                {"mcpServers": {"claude.ai Docs": {"env": {"TOKEN": "SECRET"}}}}, fh
            )
        items = inventory.installed_items(home, settings)
        self.assertEqual(
            [(k, n) for k, n, _src in items],
            [
                ("mcp", "claude_ai_Docs"),
                ("mcp", "plugin_pl_srv"),
                ("skill", "my-skill"),
                ("skill", "pl:sk"),
                ("subagent", "my-agent"),
                ("subagent", "pl:ag"),
            ],
        )
        # No value from the settings files may end up in the stored list.
        self.assertNotIn("SECRET", repr(items))

    def test_only_a_plugin_switched_on_in_settings_is_listed(self):
        """Off means `false` or no entry at all, as in `claude plugin list`."""
        import inventory

        home = tempfile.mkdtemp(prefix="usage-stats-home-")
        paths = {}
        for name in ("on", "off", "back", "never"):
            plugin = os.path.join(home, "cache", name)
            os.makedirs(os.path.join(plugin, "skills", "sk"))
            open(os.path.join(plugin, "skills", "sk", "SKILL.md"), "w").close()
            paths[name] = plugin
        os.makedirs(os.path.join(home, "plugins"))
        with open(os.path.join(home, "plugins", "installed_plugins.json"), "w") as fh:
            json.dump(
                {"plugins": {k + "@m": [{"installPath": v}] for k, v in paths.items()}},
                fh,
            )
        with open(os.path.join(home, "settings.json"), "w") as fh:
            json.dump(
                {
                    "enabledPlugins": {"off@m": False, "back@m": False, "on@m": True},
                    "env": {"TOKEN": "SECRET"},
                },
                fh,
            )
        # The local file switches one plugin on again.
        with open(os.path.join(home, "settings.local.json"), "w") as fh:
            json.dump({"enabledPlugins": {"back@m": True}}, fh)
        items = inventory.installed_items(home, None)
        self.assertEqual([n for _k, n, _s in items], ["back:sk", "on:sk"])
        self.assertNotIn("SECRET", repr(items))

    def test_report_lists_installed_items_without_recent_use(self):
        import inventory
        import report
        from datetime import datetime, timezone

        con = connect()
        inventory.refresh(
            con,
            [
                ("skill", "used-skill", "user"),
                ("skill", "slash-skill", "user"),
                ("skill", "idle-skill", "user"),
            ],
        )
        con.execute(
            "INSERT INTO sessions (session_id, transcript_path, transcript_mtime,"
            " started_at, n_user_prompts) VALUES ('inv-s1', '/x', 0,"
            " '2020-03-03T10:00:00+00:00', 1)"
        )
        con.executemany(
            "INSERT INTO tool_usage (session_id, kind, name, calls) VALUES (?,?,?,?)",
            [("inv-s1", "skill", "used-skill", 1), ("inv-s1", "command", "slash-skill", 1)],
        )
        con.commit()
        end = datetime(2020, 3, 9, tzinfo=timezone.utc)
        text = "\n".join(report.unused_lines(con, end, 28))
        self.assertIn("skills: 1 of 3 unused", text)
        self.assertIn("idle-skill", text)
        self.assertNotIn("used-skill,", text)
        self.assertNotIn("slash-skill", text)


class MigrationTest(unittest.TestCase):
    def test_old_database_gets_the_new_columns_as_null(self):
        import sqlite3

        home = tempfile.mkdtemp(prefix="usage-stats-mig-")
        con = sqlite3.connect(os.path.join(home, "old.db"))
        con.row_factory = sqlite3.Row
        con.execute("CREATE TABLE sessions (session_id TEXT PRIMARY KEY)")
        con.execute("INSERT INTO sessions VALUES ('old')")
        common.migrate(con)
        row = con.execute("SELECT * FROM sessions").fetchone()
        for col in common.ADDED_SESSION_COLUMNS:
            self.assertIsNone(row[col])
        # Running it twice must not fail.
        common.migrate(con)


class StateDirGuardTest(unittest.TestCase):
    """The state directory must never sit inside a git working tree."""

    CODE = "import common; common.connect(); print('opened')"

    def run_with_home(self, home):
        env = dict(
            os.environ,
            CLAUDE_USAGE_STATS_HOME=home,
            PYTHONPATH=os.path.join(os.path.dirname(HERE), "scripts"),
        )
        return subprocess.run(
            [sys.executable, "-c", self.CODE],
            env=env,
            capture_output=True,
            text=True,
        )

    def test_refuses_a_directory_inside_a_repository(self):
        repo = tempfile.mkdtemp(prefix="usage-stats-guard-repo-")
        subprocess.run(["git", "init", "-q", repo], check=True)
        result = self.run_with_home(os.path.join(repo, "sub", "state"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("refusing to run", result.stderr)

    def test_accepts_a_directory_outside_any_repository(self):
        plain = tempfile.mkdtemp(prefix="usage-stats-guard-plain-")
        result = self.run_with_home(plain)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("opened", result.stdout)


class AutomaticAndTagTest(unittest.TestCase):
    """Local rules settle tool messages, and a hashtag beats a model guess."""

    @classmethod
    def setUpClass(cls):
        import classify

        cls.classify = classify
        cls.con = connect()
        cls.con.execute(
            "INSERT INTO sessions (session_id, transcript_path, transcript_mtime,"
            " n_user_prompts) VALUES ('rule-s1', '/x', 0, 9)"
        )
        rows = [
            (1, "<task-notification> job finished", "steer", ""),
            (2, "<ide_selection>lines 1 to 3</ide_selection>", None, ""),
            (3, "<ide_opened_file>a.py</ide_opened_file> fix the test", "task", ""),
            (4, "! make test", "steer", ""),
            (5, "[Request interrupted by user]", "correction", ""),
            (6, "That is wrong, redo it #ProblematicAnswer", "task", "ProblematicAnswer"),
            (7, "note #SomethingElse for later", "task", "SomethingElse"),
            (8, "<task-notification> done #DidNotFollow", "auto", "DidNotFollow"),
            (9, "hello", None, ""),
        ]
        for turn, text, kind, tags in rows:
            cls.con.execute(
                "INSERT INTO prompts (session_id, turn, text_head, kind, tags)"
                " VALUES ('rule-s1', ?, ?, ?, ?)",
                (turn, text, kind, tags),
            )
        cls.con.commit()
        cls.fixed = classify.mark_automatic(cls.con)
        cls.flagged = classify.apply_error_tags(
            cls.con, {"ProblematicAnswer": "correction", "DidNotFollow": "correction"}
        )

    def kind(self, turn):
        return self.con.execute(
            "SELECT kind FROM prompts WHERE session_id='rule-s1' AND turn=?", (turn,)
        ).fetchone()["kind"]

    def test_tool_messages_and_bang_commands_become_auto(self):
        self.assertEqual([self.kind(t) for t in (1, 2, 4, 5)], ["auto"] * 4)

    def test_an_ide_block_followed_by_text_stays_a_real_prompt(self):
        self.assertEqual(self.kind(3), "task")

    def test_an_unmatched_prompt_is_left_for_the_model(self):
        self.assertIsNone(self.kind(9))

    def test_a_configured_hashtag_forces_the_kind(self):
        self.assertEqual(self.kind(6), "correction")

    def test_an_unmapped_hashtag_changes_nothing(self):
        self.assertEqual(self.kind(7), "task")

    def test_a_hashtag_inside_an_automatic_prompt_is_not_the_users_flag(self):
        self.assertEqual(self.kind(8), "auto")

    def test_counts(self):
        self.assertEqual((self.fixed, self.flagged), (4, 1))

    def test_find_tags_needs_two_capitalised_words(self):
        self.assertEqual(
            common.find_tags("# Title\n#Title and #DidNotFollow, #ProblematicAnswer"),
            "DidNotFollow,ProblematicAnswer",
        )
        self.assertEqual(common.find_tags("see issue #123 and &#Entity"), "")

    def test_report_lists_tags_and_marks_unmapped_ones(self):
        import report

        prompts = self.con.execute(
            "SELECT * FROM prompts WHERE session_id='rule-s1'"
        ).fetchall()
        text = "\n".join(
            report.tag_lines(prompts, {"ProblematicAnswer": "correction"})
        )
        self.assertIn("#ProblematicAnswer 1", text)
        self.assertIn("#SomethingElse 1 (not mapped)", text)
        self.assertNotIn("DidNotFollow", text)


def _user(session_id, ts, text):
    return {
        "type": "user",
        "sessionId": session_id,
        "timestamp": ts,
        "message": {"role": "user", "content": text},
    }


class WaitTimeTest(unittest.TestCase):
    """A turn splits into agent work and the time the session waited for the user."""

    @classmethod
    def setUpClass(cls):
        sid = "wait-s1"
        path = os.path.join(tempfile.mkdtemp(prefix="usage-stats-wait-"), sid + ".jsonl")
        _write_jsonl(
            path,
            [
                _user(sid, "2026-01-01T10:00:00Z", "first request"),
                _assistant(sid, "2026-01-01T10:02:00Z"),
                # A tool message in the middle of the turn is not a typed prompt.
                _user(sid, "2026-01-01T10:02:30Z", "<task-notification> job done"),
                _assistant(sid, "2026-01-01T10:03:00Z"),
                # Bookkeeping records that carry the next prompt's time must not
                # stretch the agent's working time.
                {"type": "queue-operation", "sessionId": sid,
                 "timestamp": "2026-01-01T10:12:59Z"},
                {"type": "attachment", "sessionId": sid,
                 "timestamp": "2026-01-01T10:13:00Z"},
                _user(sid, "2026-01-01T10:13:00Z", "second request"),
                _assistant(sid, "2026-01-01T10:13:20Z"),
                # A 20 minute silence inside the turn: a stall, not agent work.
                _assistant(sid, "2026-01-01T10:33:20Z"),
            ],
        )
        cls.rows = {
            p["turn"]: p for p in extract.extract_file(path)[sid]["prompts"]
        }

    def test_agent_time_runs_to_the_last_record_of_the_turn(self):
        self.assertEqual(self.rows[1]["agent_s"], 180.0)

    def test_wait_runs_from_there_to_the_next_typed_prompt(self):
        self.assertEqual(self.rows[1]["wait_s"], 600.0)

    def test_bookkeeping_records_do_not_stretch_the_turn(self):
        self.assertEqual(self.rows[1]["agent_s"], 180.0)
        self.assertEqual(self.rows[1]["wait_s"], 600.0)

    def test_a_tool_message_does_not_end_the_turn(self):
        self.assertIsNone(self.rows[2]["wait_s"])
        self.assertIsNone(self.rows[2]["agent_s"])

    def test_the_last_prompt_has_agent_time_and_no_known_wait(self):
        self.assertEqual(self.rows[3]["agent_s"], 20.0)
        self.assertIsNone(self.rows[3]["wait_s"])

    def test_a_long_silence_inside_a_turn_is_a_stall_not_agent_work(self):
        self.assertEqual(self.rows[3]["stall_s"], 1200.0)
        self.assertEqual(self.rows[1]["stall_s"], 0.0)

    def test_report_totals_leave_out_long_absences(self):
        import report

        def row(agent, wait, kind="task", stall=0):
            return {"kind": kind, "agent_s": agent, "wait_s": wait,
                    "stall_s": stall}

        text = "\n".join(
            report.wait_lines(
                [
                    row(60, 120),
                    row(60, 1500),
                    row(60, common.AWAY_SECONDS + 1),
                    row(30, None, stall=900),
                    row(99, 99, kind="auto", stall=5000),
                ]
            )
        )
        self.assertIn("3 typed prompts", text)
        self.assertIn("1 absence", text)
        self.assertIn("1 of 2 waits", text)
        self.assertIn("1 turns stalled over 5 min", text)


def _say(sid, ts, text, tool=None, thinking=False):
    """An assistant record with a text block, an optional tool call, or thinking."""
    content = []
    if thinking:
        content.append({"type": "thinking", "thinking": "..."})
    if text:
        content.append({"type": "text", "text": text})
    if tool:
        content.append({"type": "tool_use", "id": "t-" + ts, "name": tool,
                        "input": {}})
    return {"type": "assistant", "sessionId": sid, "timestamp": ts,
            "message": {"model": "m", "usage": {"output_tokens": 1},
                        "content": content}}


class TurnEndKindTest(unittest.TestCase):
    """Sort the end of a turn: question, finished report, cut-off tool call."""

    def kind(self, text, tool=None):
        return extract.turn_end_kind((text, tool))

    def test_text_without_question_is_a_report(self):
        self.assertEqual(self.kind("Done. The tests pass."), "report")

    def test_question_in_the_last_paragraph_is_a_question(self):
        self.assertEqual(
            self.kind("Result below.\n\nShall I push the change?"), "question"
        )

    def test_question_mark_in_an_earlier_paragraph_does_not_count(self):
        # The question was asked and then answered in the same message.
        self.assertEqual(
            self.kind("Why did it fail?\n\nThe cache was stale. I fixed it."),
            "report",
        )

    def test_full_width_question_mark_counts(self):
        self.assertEqual(self.kind("続けますか？"), "question")

    def test_a_tool_that_asks_the_user_is_a_question(self):
        self.assertEqual(self.kind("Pick one.", tool="AskUserQuestion"), "question")
        self.assertEqual(self.kind("", tool="ExitPlanMode"), "question")

    def test_any_other_tool_call_at_the_end_is_a_cut_off_turn(self):
        self.assertEqual(self.kind("Running it now.", tool="Bash"), "tool")

    def test_nothing_shown_gives_none(self):
        self.assertIsNone(extract.turn_end_kind(None))
        self.assertIsNone(self.kind("   \n\n  "))

    def test_thinking_only_record_shows_nothing(self):
        msg = {"content": [{"type": "thinking", "thinking": "hmm"}]}
        self.assertIsNone(extract.last_content(msg))

    def test_last_block_decides_between_text_and_tool(self):
        msg = {"content": [
            {"type": "text", "text": "Checking?"},
            {"type": "tool_use", "name": "Read", "input": {}},
        ]}
        self.assertEqual(extract.last_content(msg), ("Checking?", "Read"))


class EndKindStoredTest(unittest.TestCase):
    """The end of each turn reaches the database and the report."""

    @classmethod
    def setUpClass(cls):
        sid = "endkind-s1"
        path = os.path.join(
            tempfile.mkdtemp(prefix="usage-stats-endkind-"), sid + ".jsonl"
        )
        _write_jsonl(
            path,
            [
                _user(sid, "2026-01-01T10:00:00Z", "one"),
                _say(sid, "2026-01-01T10:00:10Z", "Looking.", tool="Read"),
                _say(sid, "2026-01-01T10:00:20Z", "All done."),
                _user(sid, "2026-01-01T10:20:00Z", "two"),
                _say(sid, "2026-01-01T10:20:10Z", "Should I send it?"),
                # An automatic message arrives after the question. The turn
                # still ends on the question.
                _user(sid, "2026-01-01T10:20:20Z", "<task-notification> done"),
                _user(sid, "2026-01-01T10:40:00Z", "three"),
                _say(sid, "2026-01-01T10:40:10Z", "Starting.", tool="Bash"),
                _user(sid, "2026-01-01T11:00:00Z", "four"),
                _say(sid, "2026-01-01T11:00:10Z", "", tool="AskUserQuestion"),
                _user(sid, "2026-01-01T11:20:00Z", "five"),
            ],
        )
        cls.con = connect()
        extract.store(cls.con, extract.extract_file(path))
        cls.rows = {
            r["turn"]: r
            for r in cls.con.execute(
                "SELECT * FROM prompts WHERE session_id = ?", (sid,)
            )
        }

    def test_each_turn_stores_how_it_ended(self):
        self.assertEqual(self.rows[1]["end_kind"], "report")
        self.assertEqual(self.rows[2]["end_kind"], "question")
        self.assertEqual(self.rows[4]["end_kind"], "tool")
        self.assertEqual(self.rows[5]["end_kind"], "question")

    def test_a_turn_without_an_assistant_message_has_no_end_kind(self):
        self.assertIsNone(self.rows[6]["end_kind"])  # the last prompt, unanswered
        self.assertIsNone(self.rows[3]["end_kind"])  # the automatic message

    def test_report_splits_long_waits_by_end_kind(self):
        import report

        lines = report.end_kind_lines(list(self.rows.values()))
        text = "\n".join(lines)
        self.assertIn("a finished report 1", text)
        self.assertIn("a question to you 2", text)
        self.assertIn("a cut-off tool call 1", text)

    def test_report_skips_the_split_for_old_rows(self):
        import report

        old = {"kind": "task", "agent_s": 5, "wait_s": 1500, "stall_s": 0}
        self.assertEqual(report.end_kind_lines([old]), [])

    def test_an_old_database_gets_the_column(self):
        import sqlite3

        con = sqlite3.connect(":memory:")
        con.row_factory = sqlite3.Row
        con.execute("CREATE TABLE sessions (session_id TEXT)")
        con.execute("CREATE TABLE prompts (session_id TEXT, turn INTEGER)")
        common.migrate(con)
        cols = {r["name"] for r in con.execute("PRAGMA table_info(prompts)")}
        self.assertIn("end_kind", cols)


class StallToolTest(unittest.TestCase):
    """A stall is named after the tool that was pending when the silence ended."""

    @staticmethod
    def call(sid, ts, tool_id, name):
        return {
            "type": "assistant", "sessionId": sid, "timestamp": ts,
            "message": {"model": "m", "usage": {"output_tokens": 1},
                        "content": [{"type": "tool_use", "id": tool_id,
                                     "name": name, "input": {}}]},
        }

    @staticmethod
    def result(sid, ts, tool_id):
        return {
            "type": "user", "sessionId": sid, "timestamp": ts,
            "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": tool_id, "content": "ok"}]},
        }

    def test_the_pending_tool_is_stored_with_the_length_of_the_stall(self):
        sid = "stall-s1"
        path = os.path.join(tempfile.mkdtemp(prefix="usage-stats-st-"), sid + ".jsonl")
        _write_jsonl(path, [
            _user(sid, "2026-01-01T10:00:00Z", "go"),
            self.call(sid, "2026-01-01T10:00:10Z", "t1", "Edit"),
            self.result(sid, "2026-01-01T10:20:10Z", "t1"),  # 20 min wait
            self.call(sid, "2026-01-01T10:20:20Z", "t2", "Bash"),
            self.result(sid, "2026-01-01T10:20:25Z", "t2"),  # quick: no stall
        ])
        row = extract.extract_file(path)[sid]["prompts"][0]
        self.assertEqual(row["stall_tools"], [("Edit", 1200.0)])

    def test_an_automatic_message_in_the_silence_names_a_background_event(self):
        sid = "stall-s2"
        path = os.path.join(tempfile.mkdtemp(prefix="usage-stats-bg-"), sid + ".jsonl")
        _write_jsonl(path, [
            _user(sid, "2026-01-01T10:00:00Z", "start the job"),
            _assistant(sid, "2026-01-01T10:00:30Z"),
            _user(sid, "2026-01-01T11:00:00Z", "<task-notification> job finished"),
            _assistant(sid, "2026-01-01T11:00:20Z"),
        ])
        row = extract.extract_file(path)[sid]["prompts"][0]
        self.assertEqual(row["stall_tools"], [("(background event)", 3590.0)])

    def test_report_groups_stalls_and_names_the_sure_part(self):
        import report

        def row(tools, kind="task"):
            return {"kind": kind, "stall_tools": tools}

        text = "\n".join(report.stall_lines([
            row("Edit:1200,AskUserQuestion:600"),
            row("Bash:3000,mcp__srv__tool:400"),
            row("Edit:60000", kind="auto"),
        ]))
        self.assertIn("edit tool", text)
        self.assertIn("1 stalls", text)
        self.assertIn("for sure (question, edit tool): 30m of 1h 26m", text)
        self.assertIn("background event", text.split("for sure")[1])

    def test_unknown_and_missing_tools_have_their_own_groups(self):
        import report

        self.assertEqual(report.stall_class("(none)"), "no tool (model or other)")
        self.assertEqual(report.stall_class("(background event)"), "background event")
        self.assertEqual(report.stall_class("SomethingNew"), "other tool")
        self.assertEqual(report.stall_class("mcp__a__b"), "MCP tool")
        self.assertEqual(report.stall_lines([{"kind": "task", "stall_tools": None}]), [])


class AttentionTest(unittest.TestCase):
    """Busy time, idle gaps and covered waits come from turn intervals."""

    BASE = datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc).timestamp()

    def turn(self, sid, start, end, wait=None, stall_s=0):
        iso = datetime.fromtimestamp(
            self.BASE + start, timezone.utc
        ).isoformat()
        return {
            "session_id": sid, "kind": "task", "ts": iso,
            "agent_end": self.BASE + end, "stall_s": stall_s, "wait_s": wait,
        }

    def stats(self, stalled=False):
        import report

        old, report.ATTENTION_MIN_PROMPTS = report.ATTENTION_MIN_PROMPTS, 2
        try:
            return report.attention_stats([
                self.turn("A", 0, 600, wait=1200),
                self.turn("B", 300, 1500, wait=900, stall_s=60 if stalled else 0),
                self.turn("A", 1800, 2100),
                self.turn("B", 2400, 2460),
            ])
        finally:
            report.ATTENTION_MIN_PROMPTS = old

    def test_busy_time_is_the_union_of_all_sessions(self):
        s = self.stats()
        self.assertEqual((s["busy_low"], s["busy_high"]), (1860.0, 1860.0))

    def test_stalls_move_only_the_lower_bound(self):
        s = self.stats(stalled=True)
        self.assertEqual((s["busy_low"], s["busy_high"]), (960.0, 1860.0))

    def test_gaps_in_which_nothing_runs_are_binned_by_length(self):
        s = self.stats()
        self.assertEqual(s["idle"], {"short": 600.0, "mid": 0.0, "long": 0.0})

    def test_a_wait_is_covered_by_another_sessions_work(self):
        s = self.stats()
        self.assertEqual((s["wait"], s["covered"]), (2100.0, 1200.0))

    def test_stalled_turns_raise_only_the_upper_bound_of_coverage(self):
        s = self.stats(stalled=True)
        # B1 stalls, so it no longer counts at the lower bound: A1's wait loses
        # its 900 s of cover, B1's own wait is still covered by A2 for 300 s.
        self.assertEqual((s["covered"], s["covered_high"]), (300.0, 1200.0))

    def test_a_session_does_not_cover_its_own_wait(self):
        import report

        old, report.ATTENTION_MIN_PROMPTS = report.ATTENTION_MIN_PROMPTS, 2
        try:
            s = report.attention_stats([
                self.turn("A", 0, 600, wait=1200),
                self.turn("A", 1800, 2100),
            ])
        finally:
            report.ATTENTION_MIN_PROMPTS = old
        self.assertEqual((s["wait"], s["covered"]), (1200.0, 0.0))

    def test_typed_slots_and_days(self):
        s = self.stats()
        self.assertEqual((s["days"], s["slots"]), (1, 4))

    def test_a_day_with_too_few_prompts_is_left_out(self):
        import report

        self.assertIsNone(report.attention_stats([self.turn("A", 0, 600)]))
        self.assertEqual(report.attention_lines([]), [])

    def test_extractor_records_the_end_of_agent_work(self):
        sid = "end-s1"
        path = os.path.join(tempfile.mkdtemp(prefix="usage-stats-end-"), sid + ".jsonl")
        _write_jsonl(path, [
            _user(sid, "2026-01-01T10:00:00Z", "go"),
            _assistant(sid, "2026-01-01T10:02:00Z"),
            _assistant(sid, "2026-01-01T10:20:00Z"),  # a stall, still the same turn
            _user(sid, "2026-01-01T12:00:00Z", "next"),
        ])
        rows = {p["turn"]: p for p in extract.extract_file(path)[sid]["prompts"]}
        end = datetime(2026, 1, 1, 10, 20, tzinfo=timezone.utc).timestamp()
        self.assertEqual(rows[1]["agent_end"], end)


class TagSpellingTest(unittest.TestCase):
    def test_a_configured_tag_matches_in_any_capitalisation(self):
        known = ("ContextMissing", "DidNotFollow")
        self.assertEqual(
            common.find_tags("again #contextmissing and #DIDNOTFOLLOW", known),
            "ContextMissing,DidNotFollow",
        )

    def test_a_colour_or_issue_number_is_never_a_tag(self):
        self.assertEqual(common.find_tags("use #ffcc00 and #1234", ("Fix",)), "")

    def test_an_unknown_lowercase_word_is_not_a_tag(self):
        self.assertEqual(common.find_tags("see #later", ("ContextMissing",)), "")

    def test_is_automatic_lives_in_common(self):
        self.assertTrue(common.is_automatic("! make test"))
        self.assertFalse(common.is_automatic("make the test pass"))


class ScriptedSessionTest(unittest.TestCase):
    """Sessions that a program starts, such as a title generator, are automatic."""

    def test_print_mode_entrypoint_is_scripted(self):
        self.assertTrue(common.is_scripted_session("sdk-cli", "/home/dev/app"))

    def test_session_in_a_temp_directory_is_scripted(self):
        self.assertTrue(
            common.is_scripted_session("claude-vscode", "/private/var/folders/ab/c1/T")
        )
        self.assertTrue(common.is_scripted_session("cli", "/var/folders/ab/c1/T/x"))

    def test_typed_session_is_not_scripted(self):
        self.assertFalse(common.is_scripted_session("cli", "/home/dev/app"))
        self.assertFalse(common.is_scripted_session("claude-vscode", None))
        self.assertFalse(common.is_scripted_session(None, None))

    def _kind(self, sid, **fields):
        path = os.path.join(tempfile.mkdtemp(prefix="usage-stats-kind-"), sid + ".jsonl")
        first = dict(_user(sid, "2026-01-01T10:00:00Z", "name this chat"), **fields)
        _write_jsonl(path, [first, _assistant(sid, "2026-01-01T10:00:05Z")])
        return extract.extract_file(path)[sid]["row"]["session_kind"]

    def test_extract_marks_a_print_mode_session_as_auto(self):
        self.assertEqual(
            self._kind("kind-s1", entrypoint="sdk-cli", cwd="/home/dev/app"), "auto"
        )

    def test_extract_keeps_a_typed_session_interactive(self):
        self.assertEqual(
            self._kind("kind-s2", entrypoint="cli", cwd="/home/dev/app"), "interactive"
        )

    def test_a_background_job_stays_a_background_job(self):
        self.assertEqual(
            self._kind("kind-s3", entrypoint="sdk-cli", sessionKind="bg"), "bg"
        )

    def _db_with_auto_session(self):
        con = connect()
        for sid, kind in (("auto-s1", "auto"), ("auto-s2", "interactive")):
            con.execute(
                # Both tests below call this helper on the shared test DB.
                "INSERT OR REPLACE INTO sessions (session_id, transcript_path,"
                " transcript_mtime, started_at, n_user_prompts, session_kind)"
                " VALUES (?, '/x', 0, '2020-05-05T10:00:00+00:00', 1, ?)",
                (sid, kind),
            )
        con.commit()
        return con

    def test_report_hides_auto_sessions_and_counts_them(self):
        import report

        con = self._db_with_auto_session()
        sessions, _prompts, hidden = report.load_week(con, "2020-W19")
        self.assertEqual([s["session_id"] for s in sessions], ["auto-s2"])
        self.assertEqual(hidden, 1)

    def test_migrate_marks_old_rows_by_their_stored_cwd(self):
        # The transcript of an old row may be gone, so only the cwd is left.
        con = connect()
        for sid, kind in (("old-s1", "interactive"), ("old-s2", "bg")):
            con.execute(
                "INSERT OR REPLACE INTO sessions (session_id, transcript_path,"
                " transcript_mtime, cwd, session_kind)"
                " VALUES (?, '/x', 0, '/private/var/folders/ab/c1/T', ?)",
                (sid, kind),
            )
        common.migrate(con)
        kinds = dict(con.execute(
            "SELECT session_id, session_kind FROM sessions"
            " WHERE session_id IN ('old-s1', 'old-s2')"
        ).fetchall())
        self.assertEqual(kinds, {"old-s1": "auto", "old-s2": "bg"})

    def test_classify_does_not_send_auto_sessions_to_the_model(self):
        import classify

        con = self._db_with_auto_session()
        ids = [r["session_id"] for r in classify.fetch_pending(con, 100)]
        self.assertIn("auto-s2", ids)
        self.assertNotIn("auto-s1", ids)


if __name__ == "__main__":
    unittest.main(verbosity=2)
