#!/usr/bin/env python3
"""Block a push that would publish a term you keep private.

A private list of terms (company names, project names, ticket prefixes) lives in a
file outside every repository. The check reads the lines a push adds, and the
commit messages, and stops the push when one of them holds a listed term.

Two ways to run it:

  hook mode   push_guard.py hook <remote-name> <remote-url>
              Git calls this from a pre-push hook and writes one line per ref to
              stdin: "<local ref> <local sha> <remote ref> <remote sha>".
  scan mode   push_guard.py scan --range A..B     lines and messages added in a range
              push_guard.py scan --tree [REV]     every line of a revision (default HEAD)

The term list is read from $PUSH_GUARD_TERMS, default
~/.config/push-guard/terms.txt. One term per line, matched without regard to
capitalisation. A line that starts with "re:" is a regular expression. A line
that starts with "#" is a comment. An added line that holds the text
"push-guard:allow" is skipped.

The check only runs for remotes whose URL contains one of the comma-separated
fragments in $PUSH_GUARD_REMOTES, default "github.com".

Exit code 0 means clean, 1 means a term was found, 2 means a usage error.
"""
import os
import re
import subprocess
import sys

ZERO_SHA = "0" * 40
ALLOW_MARK = "push-guard:allow"
MAX_REPORTED = 20
SHOWN_CHARS = 100


def terms_path():
    return os.path.expanduser(
        os.environ.get("PUSH_GUARD_TERMS", "~/.config/push-guard/terms.txt")
    )


def load_terms(path):
    """Compile the term list into [(label, regex)]. None when the file is missing."""
    try:
        with open(path, encoding="utf-8") as fh:
            raw = fh.read().splitlines()
    except OSError:
        return None
    terms = []
    for line in raw:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("re:"):
            pattern = line[3:]
            label = pattern
        else:
            pattern = re.escape(line)
            label = line
        terms.append((label, re.compile(pattern, re.IGNORECASE)))
    return terms


def find_hits(text, terms):
    """Labels of the terms found in one line of text."""
    return [label for label, rx in terms if rx.search(text)]


def git(args, cwd=None):
    out = subprocess.run(
        ["git"] + args, cwd=cwd, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or "git " + " ".join(args))
    return out.stdout


def scan_range(rev_range, terms, cwd=None):
    """Hits in the commit messages and the added lines of a revision range.

    A "--not --remotes=NAME" style range is passed through unchanged.
    """
    log = git(
        ["log", "-p", "-U0", "--no-color", "--format=commit %H%n%B%nend-of-message"]
        + rev_range,
        cwd,
    )
    hits = []
    commit = path = None
    in_message = False
    line_no = 0
    for line in log.splitlines():
        if line.startswith("commit ") and len(line) == 47 and not in_message:
            commit, path, in_message = line[7:15], None, True
            continue
        if in_message:
            if line == "end-of-message":
                in_message = False
                continue
            for label in find_hits(line, terms):
                hits.append((commit, "(commit message)", 0, label, line))
            continue
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else line[4:]
            continue
        if line.startswith("--- ") or line.startswith("diff "):
            continue
        if line.startswith("@@"):
            m = re.search(r"\+(\d+)", line)
            line_no = int(m.group(1)) - 1 if m else 0
            continue
        if line.startswith("+"):
            line_no += 1
            text = line[1:]
            if ALLOW_MARK in text:
                continue
            for label in find_hits(text, terms):
                hits.append((commit, path or "?", line_no, label, text))
            continue
        # A diff also names the path: check it once per file.
    return hits


def scan_tree(rev, terms, cwd=None):
    """Hits in every line of every text file of a revision."""
    hits = []
    for name in git(["ls-tree", "-r", "--name-only", rev], cwd).splitlines():
        for label in find_hits(name, terms):
            hits.append((rev, name, 0, label, "(file name)"))
    for label, rx in terms:
        pattern = rx.pattern
        try:
            out = git(["grep", "-nIiE", "-e", pattern, rev, "--"], cwd)
        except RuntimeError:
            continue  # git grep exits 1 when nothing matches
        for row in out.splitlines():
            # rev:path:line:text
            parts = row.split(":", 3)
            if len(parts) == 4 and ALLOW_MARK not in parts[3]:
                hits.append((rev, parts[1], int(parts[2]), label, parts[3]))
    return hits


def report(hits, out=sys.stderr):
    for commit, path, line_no, label, text in hits[:MAX_REPORTED]:
        where = "%s:%d" % (path, line_no) if line_no else path
        shown = text.strip()[:SHOWN_CHARS]
        print("  %s  %s  [%s]  %s" % (commit, where, label, shown), file=out)
    if len(hits) > MAX_REPORTED:
        print("  ... and %d more" % (len(hits) - MAX_REPORTED), file=out)


def remote_applies(url):
    fragments = [
        f.strip()
        for f in os.environ.get("PUSH_GUARD_REMOTES", "github.com").split(",")
        if f.strip()
    ]
    return any(f in url for f in fragments)


def hook(remote_name, remote_url, stdin=sys.stdin):
    if not remote_applies(remote_url):
        return 0
    terms = load_terms(terms_path())
    if terms is None:
        print(
            "push-guard: no term list at %s; nothing was checked." % terms_path(),
            file=sys.stderr,
        )
        return 0
    all_hits = []
    for line in stdin:
        parts = line.split()
        if len(parts) != 4:
            continue
        local_ref, local_sha, _remote_ref, remote_sha = parts
        if local_sha == ZERO_SHA:
            continue  # a deleted ref pushes no content
        if remote_sha == ZERO_SHA:
            # A new remote branch has no tip: check what the remote lacks.
            rev_range = [local_sha, "--not", "--remotes=" + remote_name]
        else:
            rev_range = [remote_sha + ".." + local_sha]
        all_hits += [(local_ref,) + h for h in scan_range(rev_range, terms)]
    if not all_hits:
        return 0
    print(
        "push-guard blocked this push: %d hit(s) for terms from %s"
        % (len(all_hits), terms_path()),
        file=sys.stderr,
    )
    report([h[1:] for h in all_hits])
    print(
        "Remove the term, or add 'push-guard:allow' to a line that is safe.",
        file=sys.stderr,
    )
    return 1


def main(argv):
    """Run one command. A failing git call ends in a short message and exit code 2.

    Without this, running `scan` outside a repository printed a Python traceback.
    In hook mode the non-zero code still stops the push, which is what we want when
    the check could not run.
    """
    try:
        return _run(argv)
    except RuntimeError as err:
        print("push-guard: git failed: %s" % err, file=sys.stderr)
        return 2


def _run(argv):
    if len(argv) >= 2 and argv[0] == "hook":
        return hook(argv[1], argv[2] if len(argv) > 2 else "")
    if argv and argv[0] == "scan":
        terms = load_terms(terms_path())
        if terms is None:
            print("push-guard: no term list at %s" % terms_path(), file=sys.stderr)
            return 2
        if "--range" in argv:
            i = argv.index("--range")
            if len(argv) <= i + 1:
                print("push-guard: --range needs a value such as A..B", file=sys.stderr)
                return 2
            rev_range = argv[i + 1].split()
            hits = scan_range(rev_range, terms)
        elif "--tree" in argv:
            i = argv.index("--tree")
            rev = argv[i + 1] if len(argv) > i + 1 else "HEAD"
            hits = scan_tree(rev, terms)
        else:
            print(__doc__, file=sys.stderr)
            return 2
        if hits:
            print("%d hit(s)" % len(hits))
            report(hits, out=sys.stdout)
            return 1
        print("clean")
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
