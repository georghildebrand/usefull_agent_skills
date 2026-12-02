#!/usr/bin/env python3
"""Tests for push_guard.py. Run: python3 -I push-guard/tests/test_push_guard.py

Every repository, term and name below is invented. Nothing reads a real term list.
"""
import io
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import push_guard  # noqa: E402

GIT = ["git", "-c", "commit.gpgsign=false", "-c", "user.name=t",
       "-c", "user.email=t@example.invalid"]


def run(args, cwd):
    return subprocess.run(
        GIT + args, cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


class Repo:
    """A throwaway repository with a few commits."""

    def __init__(self):
        self.dir = tempfile.mkdtemp(prefix="push-guard-")
        run(["init", "-q", "-b", "main"], self.dir)

    def commit(self, files, message="change"):
        for name, body in files.items():
            path = os.path.join(self.dir, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(body)
        run(["add", "-A"], self.dir)
        run(["commit", "-q", "-m", message], self.dir)
        return run(["rev-parse", "HEAD"], self.dir)


def terms(*lines):
    path = os.path.join(tempfile.mkdtemp(prefix="push-guard-terms-"), "terms.txt")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return push_guard.load_terms(path)


class ScanRangeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = Repo()
        cls.base = cls.repo.commit({"a.txt": "nothing here\n"}, "start")
        cls.leak = cls.repo.commit(
            {"notes/b.txt": "line one\nthe Acme Project plan\nline three\n"},
            "add notes",
        )
        cls.msg = cls.repo.commit({"c.txt": "clean\n"}, "mention acmeproject here")
        cls.allowed = cls.repo.commit(
            {"d.txt": "Acme Project push-guard:allow\n"}, "allowed line"
        )

    def scan(self, a, b, *lines):
        return push_guard.scan_range([a + ".." + b], terms(*lines), self.repo.dir)

    def test_an_added_line_is_found_with_file_and_line_number(self):
        hits = self.scan(self.base, self.leak, "acme project")
        self.assertEqual(len(hits), 1)
        _commit, path, line_no, label, text = hits[0]
        self.assertEqual((path, line_no, label), ("notes/b.txt", 2, "acme project"))
        self.assertIn("plan", text)

    def test_matching_ignores_capitalisation(self):
        self.assertTrue(self.scan(self.base, self.leak, "ACME PROJECT"))

    def test_a_commit_message_is_checked(self):
        hits = self.scan(self.leak, self.msg, "acmeproject")
        self.assertEqual([h[1] for h in hits], ["(commit message)"])

    def test_a_regular_expression_term(self):
        self.assertTrue(self.scan(self.base, self.leak, r"re:acme\s+proj"))

    def test_a_line_marked_allow_is_skipped(self):
        self.assertEqual(self.scan(self.msg, self.allowed, "acme project"), [])

    def test_an_unrelated_range_is_clean(self):
        self.assertEqual(self.scan(self.base, self.leak, "other-term"), [])

    def test_a_removed_line_is_not_a_hit(self):
        removal = self.repo.commit({"notes/b.txt": "line one\nline three\n"}, "drop")
        self.assertEqual(self.scan(self.allowed, removal, "acme project"), [])


class TermFileTest(unittest.TestCase):
    def test_comments_and_blank_lines_are_ignored(self):
        t = terms("# a comment", "", "  real-term  ")
        self.assertEqual([label for label, _ in t], ["real-term"])

    def test_a_missing_file_gives_none(self):
        self.assertIsNone(push_guard.load_terms("/nonexistent/terms.txt"))


class HookTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = Repo()
        cls.base = cls.repo.commit({"a.txt": "ok\n"}, "start")
        cls.leak = cls.repo.commit({"b.txt": "secret-name inside\n"}, "add b")
        cls.old_cwd = os.getcwd()
        os.chdir(cls.repo.dir)
        path = os.path.join(tempfile.mkdtemp(prefix="push-guard-terms-"), "t.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("secret-name\n")
        cls.terms_file = path

    @classmethod
    def tearDownClass(cls):
        os.chdir(cls.old_cwd)

    def setUp(self):
        os.environ["PUSH_GUARD_TERMS"] = self.terms_file
        os.environ.pop("PUSH_GUARD_REMOTES", None)

    def tearDown(self):
        os.environ.pop("PUSH_GUARD_TERMS", None)
        os.environ.pop("PUSH_GUARD_REMOTES", None)

    def push(self, remote_sha, url="git@github.com:o/r.git", local=None):
        line = "refs/heads/main %s refs/heads/main %s\n" % (
            local or self.leak, remote_sha)
        return push_guard.hook("origin", url, stdin=io.StringIO(line))

    def test_an_update_with_a_listed_term_is_blocked(self):
        self.assertEqual(self.push(self.base), 1)

    def test_an_update_without_a_listed_term_passes(self):
        self.assertEqual(self.push(self.base, local=self.base), 0)

    def test_a_remote_that_is_not_public_is_not_checked(self):
        self.assertEqual(self.push(self.base, url="git@git.example.invalid:o/r"), 0)

    def test_the_remote_filter_can_be_changed(self):
        os.environ["PUSH_GUARD_REMOTES"] = "example.invalid"
        self.assertEqual(self.push(self.base, url="git@git.example.invalid:o/r"), 1)

    def test_a_new_branch_is_checked_against_what_the_remote_lacks(self):
        self.assertEqual(self.push("0" * 40), 1)

    def test_a_deleted_ref_pushes_no_content(self):
        line = "(delete) %s refs/heads/old %s\n" % ("0" * 40, self.base)
        self.assertEqual(
            push_guard.hook("origin", "git@github.com:o/r", io.StringIO(line)), 0
        )

    def test_a_missing_term_list_warns_and_lets_the_push_pass(self):
        os.environ["PUSH_GUARD_TERMS"] = "/nonexistent/terms.txt"
        self.assertEqual(self.push(self.base), 0)


class ScanTreeTest(unittest.TestCase):
    def test_content_and_file_names_are_found(self):
        repo = Repo()
        repo.commit({"docs/secret-name-plan.md": "plain\n", "x.txt": "a secret-name b\n"})
        hits = push_guard.scan_tree("HEAD", terms("secret-name"), repo.dir)
        kinds = sorted(h[1] for h in hits)
        self.assertEqual(kinds, ["docs/secret-name-plan.md", "x.txt"])


class MainErrorTest(unittest.TestCase):
    """A failing git call gives a short message and exit code 2, not a traceback."""

    def setUp(self):
        fd, self.terms = tempfile.mkstemp(prefix="push-guard-terms-")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write("secret-name\n")
        os.environ["PUSH_GUARD_TERMS"] = self.terms
        self.outside = tempfile.mkdtemp(prefix="push-guard-nogit-")
        self.old_cwd = os.getcwd()
        os.chdir(self.outside)

    def tearDown(self):
        os.chdir(self.old_cwd)
        os.environ.pop("PUSH_GUARD_TERMS", None)
        os.remove(self.terms)

    def run_main(self, argv):
        err = io.StringIO()
        old, sys.stderr = sys.stderr, err
        try:
            code = push_guard.main(argv)
        finally:
            sys.stderr = old
        return code, err.getvalue()

    def test_scan_outside_a_repository_reports_the_git_error(self):
        code, err = self.run_main(["scan", "--tree"])
        self.assertEqual(code, 2)
        self.assertIn("push-guard: git failed", err)
        self.assertNotIn("Traceback", err)

    def test_range_without_a_value_is_a_usage_error(self):
        code, err = self.run_main(["scan", "--range"])
        self.assertEqual(code, 2)
        self.assertIn("--range needs a value", err)


if __name__ == "__main__":
    unittest.main(verbosity=2)
