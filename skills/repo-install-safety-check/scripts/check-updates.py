#!/usr/bin/env python3
"""List which installed Claude Code plugins and skills have new upstream code.

Read-only towards installed code: it runs `git fetch` in skill repos and plugin
marketplace checkouts (this only updates remote-tracking refs) and, for plugins whose
code lives in a separate GitHub repo, calls `gh api .../compare`. It never pulls,
installs or runs anything from those repos.

The output tells you WHERE an update would bring new code. Review that code with the
repo-install-safety-check skill before you update.

Usage: check-updates.py [--no-fetch]
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
CLAUDE = HOME / ".claude"
SKILLS = CLAUDE / "skills"
PLUGINS = CLAUDE / "plugins"
MARKETS = PLUGINS / "marketplaces"
FETCH = "--no-fetch" not in sys.argv


def run(*cmd: str, cwd: Path | None = None) -> tuple[int, str]:
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return p.returncode, (p.stdout or p.stderr).strip()


def git(repo: Path, *args: str) -> tuple[int, str]:
    return run("git", "-C", str(repo), *args)


def repo_state(repo: Path) -> str:
    """Return 'behind=N ahead=M dirty=K' for a git checkout against its upstream."""
    if FETCH and git(repo, "fetch", "-q")[0] != 0:
        return "fetch failed"
    rc, out = git(repo, "rev-list", "--left-right", "--count", "HEAD...@{u}")
    if rc != 0:
        return "no upstream branch"
    ahead, behind = out.split()
    dirty = len(git(repo, "status", "--porcelain")[1].splitlines())
    return f"behind={behind} ahead={ahead} uncommitted={dirty}"


def github_repo(source: dict) -> str | None:
    if source.get("source") == "github":
        return source.get("repo")
    m = re.match(r"(?:https://|git@)github\.com[/:]([^/]+/[^/.]+)", source.get("url", ""))
    return m.group(1) if m else None


def compare_github(repo: str, sha: str, ref: str) -> str:
    if not shutil.which("gh"):
        return f"cannot check: gh CLI missing (source github.com/{repo})"
    rc, out = run("gh", "api", f"repos/{repo}/compare/{sha}...{ref}", "--jq", ".ahead_by")
    if rc != 0:
        return f"cannot check github.com/{repo}: {out.splitlines()[-1] if out else rc}"
    return f"new upstream commits={out} (github.com/{repo}@{ref})"


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def check_skills() -> None:
    section(f"Skills in {SKILLS}")
    repos: dict[Path, list[str]] = {}
    no_git: list[str] = []
    for entry in sorted(SKILLS.iterdir()):
        if entry.name.startswith("."):
            continue
        target = entry.resolve()
        rc, top = git(target, "rev-parse", "--show-toplevel")
        if rc == 0:
            repos.setdefault(Path(top), []).append(entry.name)
        elif entry.is_dir():
            no_git.append(entry.name)
    for repo, names in sorted(repos.items()):
        print(f"{repo} | {repo_state(repo)} | skills: {len(names)}")
    if no_git:
        print("not in git, cannot check: " + ", ".join(no_git))


def load_marketplace(name: str) -> tuple[dict | None, bool]:
    """Return (marketplace.json as of upstream if it is a git checkout, is_git)."""
    root = MARKETS / name
    rel = ".claude-plugin/marketplace.json"
    if (root / ".git").exists():
        rc, out = git(root, "show", f"@{{u}}:{rel}")
        if rc == 0:
            return json.loads(out), True
    f = root / rel
    return (json.loads(f.read_text()) if f.exists() else None), (root / ".git").exists()


def check_marketplaces() -> None:
    section(f"Marketplaces in {MARKETS}")
    known_file = PLUGINS / "known_marketplaces.json"
    known = set(json.loads(known_file.read_text())) if known_file.exists() else set()
    for root in sorted(p for p in MARKETS.iterdir() if p.is_dir()):
        state = repo_state(root) if (root / ".git").exists() else "not a git checkout"
        orphan = "" if root.name in known else " | NOT in known_marketplaces.json (leftover?)"
        print(f"{root.name} | {state}{orphan}")


def check_plugins() -> None:
    section("Installed plugins: new code since the installed commit")
    data = json.loads((PLUGINS / "installed_plugins.json").read_text())
    plugins = data.get("plugins", data)
    for key, entries in sorted(plugins.items()):
        entries = entries if isinstance(entries, list) else [entries]
        if len(entries) > 1:
            print(f"{key} | listed {len(entries)} times in installed_plugins.json")
        e = entries[-1]
        name, _, market = key.partition("@")
        sha = e.get("gitCommitSha") or ""
        head = f"{key} | {e.get('version')} | {sha[:8]}"
        mp, is_git = load_marketplace(market)
        entry = next((p for p in (mp or {}).get("plugins", []) if p.get("name") == name), None)
        if entry is None:
            print(f"{head} | cannot check: plugin not found in marketplace '{market}'")
            continue
        src = entry.get("source")
        if isinstance(src, str):
            # Code lives inside the marketplace repo.
            if not is_git:
                print(f"{head} | cannot check: marketplace is not a git checkout")
                continue
            path = src.removeprefix("./") or "."
            rc, n = git(MARKETS / market, "rev-list", "--count", f"{sha}..@{{u}}", "--", path)
            print(f"{head} | " + (f"new upstream commits={n} (in marketplace, path {path})"
                                  if rc == 0 else "cannot check: installed commit not in marketplace history"))
        elif isinstance(src, dict) and (repo := github_repo(src)):
            ref = src.get("sha") or src.get("ref") or "HEAD"
            stale = "" if is_git or not src.get("sha") else \
                " | pin read from local marketplace copy; run `claude plugin marketplace update` to refresh it"
            print(f"{head} | {compare_github(repo, sha, ref)}{stale}")
        else:
            print(f"{head} | cannot check: source type {src!r}")


def main() -> None:
    check_skills()
    check_marketplaces()
    check_plugins()
    print("\nNext: for every row with new commits > 0 or behind > 0, run the "
          "repo-install-safety-check review on that code before updating.")


if __name__ == "__main__":
    main()
