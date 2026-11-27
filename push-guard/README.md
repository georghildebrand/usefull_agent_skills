# push-guard

Stops a `git push` that would publish a term you keep private.

You keep a list of terms (company names, project names, ticket prefixes) in a file
outside every repository. Before a push, the check reads the lines the push adds
and the commit messages. If one of them holds a listed term, the push stops and
the check prints the file, the line number and the term.

Why a list and not a reviewer: a person or an agent that scans by hand only looks
for the names it already knows. A project name that nobody thought of passes. A
fixed list does not forget a name once it is on it.

## Set up

1. Create the term list. The default path is `~/.config/push-guard/terms.txt`,
   or set `PUSH_GUARD_TERMS`.

   ```text
   # One term per line, matched without regard to capitalisation.
   example-company
   internal-project-name
   re:\b(ABC|XYZ)-[0-9]+\b
   ```

   A line that starts with `re:` is a regular expression. A line that starts with
   `#` is a comment.

2. Call the check from your `pre-push` hook. Git writes the pushed refs to stdin,
   so pass stdin through:

   ```sh
   python3 -I /path/to/push-guard/scripts/push_guard.py hook "$1" "$2"
   ```

   If you already have a `pre-push` hook, save stdin to a file first and read it
   twice, once for the check and once for your own loop.

By default the check runs only for remotes whose URL contains `github.com`. Change
that with `PUSH_GUARD_REMOTES`, a comma-separated list of URL fragments.

If the term list does not exist, the check prints a warning and lets the push
pass. It does not fail closed, so a missing file never blocks all pushes.

## Scan without pushing

```sh
python3 scripts/push_guard.py scan --range origin/main..HEAD   # what a push would add
python3 scripts/push_guard.py scan --range HEAD                # the whole history
python3 scripts/push_guard.py scan --tree HEAD                 # every line of a revision
```

The exit code is 0 when clean and 1 when a term was found.

## Allow a safe line

Add `push-guard:allow` to an added line that holds a listed term on purpose. To
skip the check for one push, use `git push --no-verify`.

## Limits

- It finds listed terms only. A name that is not on the list passes.
- It checks added lines and commit messages. It does not check author e-mail
  addresses, binary files or content that was already pushed. Use `scan --range
  HEAD` to look at the history.
- It matches text. A term spelled in a way the list does not cover, for example
  with a space inside, passes. Add a regular expression for such spellings.

## Tests

```sh
python3 -I tests/test_push_guard.py
```

The tests use throwaway repositories and invented terms.
