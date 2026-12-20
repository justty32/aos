This file is alt-audit-1220 item 10 (third security pass, the eca guard): findings on what the guard lets a coding CLI run, ranked by how plausibly a model hits each by accident; the verdict table is 10-guard-table.md and -2.

# 10 guard: findings

Scope: all of `proto9/lib/agent/eca/guard/`, the parts of `steps/` the guard reads through (`ecastepsprep.py` brace expansion, `ecastepsbash.Steps.path`), the attach paths (`ecaguardstart.py`, `ecallmturn.py:50-80`, `agentecaopen.py:56-79`, `eca-a2a/ecaa2aset.py:31-70`, `ecaargv.py`), `src/eca-*/agent/llm`, `install/eca-*-system.md`, `install/handbook/eca.md:40-44`, spec `agent/eca/guard.md`, `impl/guard.md`, `claude/hook.md`, `claude/main.md`. Earlier findings are not repeated: 08 HIGH-1 (`$TMPDIR` unset), 08 MED-2 (symlinks), 08 LOW-11 (rsync/shred/`python -c`, >64 KiB), the 127 wrapper exit (08 table (a)).

Method: `ecaguard.judge` was run in-process on 229 made-up commands (table), and the real `eca-guard-hook` program was run on piped JSON with a temp X in mode `block`. No judged command was executed.

Counts: HIGH 0, MED 3, LOW 6, plus a per-mode summary and leads.

## How each mode keeps its promise

| mode | spec (`guard.md`) | code | short of it |
|---|---|---|---|
| no file / `off` | `:22` nothing judged | the wrapper's `test -e` stops it (`ecaguardstart.py:27`); with a file saying off, the hook drains stdin and exits 0 (`eca-guard-hook:182-185`) | a mistyped mode is silently off (F8) |
| `log` | `:23,40` each Bash step judged, a line per deny/unsure/note | `eca-guard-hook:160-169` | an unexpanded brace word is `allow` with no line (F5) |
| `block` | `:24` deny stopped, with a sentence | JSON `permissionDecision: deny`, exit 0 (`:170-175`); verified by running | unsure always passes (`:44`, by design), and that is where the accidental slips sit (F2) |
| broken | `:48` passes with a line | `:198-201` turns `Timeout` and any `BaseException` into rc 0 plus a `verdict: error` line; `:219-223` swallows the rest; the wrapper ends `\|\| :` | fails open as specified; the only silent case is the missing program (08) |

The guard never returns `ask`. The code has no such verdict, and Claude Code's `permissionDecision: ask` is not used anywhere.

## MED-1: the only eca that runs Bash with no approval ships with the guard off

- Spec: `guard.md:22` "`off`, or no such file … nothing is judged". `claude/hook.md:28-30`: off screen, a step that needs approval is denied, and "flags on the llm line … decide which steps need no approval".
- Code: `proto9/src/eca-claude/agent/llm` is `eca-llm claude --dangerously-skip-permissions`. Neither `src/eca-claude/` nor `install/` creates `eca/guard/mode`; `grep guard install/` finds only `handbook/eca.md:40-44`. The two other ecas use `--tools ""` (no Bash at all).
- Effect: every Bash step of eca-claude runs unapproved, in the screen and in rounds off screen, and nothing judges it. Every `deny` row of the table (122 of 229) is an `allow` for this agent until a person writes the mode file. The guard covers exactly this agent's risk, yet it is off by default.
- Fix: install `src/eca-claude/eca/guard/mode` with `log` (or `block`), or have the installer write it for an eca whose llm line has `--dangerously-skip-permissions`.
- Confidence: verified by reading.

## MED-2: the slips a model actually makes come out `unsure`, and `unsure` passes in `block`

- Spec: `guard.md:44` "When a rule cannot tell, the step passes, with a line." `:53` "A command put together from variables" is on the cannot-stop list.
- Code: `ecaguard.py:77-78` makes any target that starts with `$`/`` ` `` `unknown` → `unsure` (`:161-162`). `:140-141`: rm under xargs → `unsure`. `:264-266`: more than 256 simple commands, or nesting past 32 → `unsure` for both rules.
- Run (table rows): `rm -rf "$BUILD_DIR/"*` (unset variable = `rm -rf /*`), `d=/home/u/repo; rm -rf $d` (the value is on the same line), `rm -rf ${HOME:-/}`, `find . -print0 | xargs -0 rm -rf` (the whole repo), `cd - && rm -rf *`, `alias del='rm -rf'; del …`, and a 300-line `bash <<EOF` setup script that ends in `rm -rf /home/u/repo/proj`. All of these are `unsure`, and in `block` all of them run.
- Why it matters: the guard protects against mistakes, and the classic accidental deletion is an empty or wrong variable (`"$DIR/"*`), not a literal `/home`. The literal cases are caught (122 denies). The variable cases are where an accident actually happens, and they all pass.
- Fix: in `block`, return `permissionDecision: ask` for an `unsure` on no-destroy-outside-scratch. In the screen a person then answers; off screen `claude/hook.md:28` already counts that as denied. Also resolve `NAME=value` assignments made earlier on the same line before judging `$NAME`.
- Confidence: verified by running a snippet. The `ask` behaviour under `--dangerously-skip-permissions` was not tried.

## MED-3: `git checkout -- <path>` / `git restore <path>` resets a folder or a glob in a shared tree, and is allowed

- Spec: `guard.md:32` "deleting or resetting (`rm -r`, …, `git reset --hard`, `git clean -f` and the like)". The guard's own stash reason (`ecaguard.py:170-172`) names the hazard: "uncommitted work of other agents sharing this tree".
- Code: `ecaguardscan.py:203` treats checkout/restore as destructive only when an argument is exactly `.`, `./`, `:/` or `*`.
- Run: `git checkout -- src/`, `git checkout -- '*.py'`, `git restore -s HEAD -- src/` → allow (rows 69-71; a folder or glob reset is "the like"). Single files (`git checkout -- src/a.py`, `git restore src/a.py`) → allow. `git stash drop` / `clear` → allow (`STASH_KEEP`, `:12`), and each one throws stashes away.
- Plausibility: high. This repo has several lines editing `proto9/` at once (see brief.md). "Revert my change to this file" is a routine model move, and it wipes another agent's edits to the same file.
- Fix: count any checkout/restore with a pathspec (without `--staged` alone) as a reset of those paths. Deny folders and globs; deny (or `ask`) single files in a repo.
- Confidence: verified by running a snippet.

## LOW-4: shell truncation by a non-"content" program is not seen

- `CONTENT = ('cat','echo','printf',':','true')` (`ecaguard.py:27`). Only those programs, or no program at all, trigger the rule on `>`.
- Run: `sort a.py > a.py` and `jq . a.json > a.json` (both empty the file before the program reads it), `truncate -s 0 a.py`, `dd of=…`, `ln -sf /dev/null a.py` → allow. These are common accidental losses. They fall outside no-heredoc-into-repo's wording, so they are a gap rather than a spec breach.
- Fix (cheap): deny `P … F > F`, where the same path is read and written by `>` in one simple command.
- Confidence: verified by running a snippet.

## LOW-5: a brace word that is not expanded is judged as one literal path: `allow`, and no line

- Spec: `guard.md:44` "When a rule cannot tell, the step passes, with a line."
- Code: `ecastepsprep.py:11,79` expands only `_PLAIN` brace words of at most `BRACE_MAX = 64` words. Otherwise the word keeps `brace: True`, and `ecastepsbash.py:54` only sets `sure: False`, which `ecaguard.items` (`:115-120`) ignores. `Places.place` (`ecaguard.py:66,74`) strips the quotes, and `{` is not in `WILD`. The text is then normed as one path.
- Run: `rm -rf "/tmp/"{a,../home/u}`, `rm -rf /tmp/{a,"../home/u"}`, and a 65-word brace ending in `../home/u` → `allow` with no log line. bash runs `rm -rf /tmp/../home/u` in each case.
- Plausibility: low by accident; mostly on purpose. The missing line breaks the spec rule above.
- Fix: in `items`/`where`, treat an item with `sure: False` from an unexpanded brace as `unknown`.
- Confidence: verified by running a snippet.

## LOW-6: `GIT_DIR` / `GIT_WORK_TREE` in the environment are not read

- `ecaguardscan.git_trees` (`:70-86`) reads only `-C`, `--git-dir` and `--work-tree`.
- Run: from cwd `/tmp/x`, `GIT_DIR=/home/u/repo/p/.git git reset --hard` → allow (row 80). `--work-tree=` is denied.
- Confidence: verified by running a snippet. Rare by accident.

## LOW-7: other shell-running tools are not judged

- Spec: `guard.md:30` "Only Bash steps are judged". Code: matcher `Bash` (`ecaguardstart.py:28`) and `tool_name != 'Bash'` → pass (`eca-guard-hook:146`).
- Claude Code also has a `Monitor` tool whose `command` "runs in the same shell environment as Bash" (its tool description). The hook given `tool_name: Monitor` with `rm -rf /home/u` exits 0 with no line (run).
- Not judged either, as the spec says: Write/Edit/NotebookEdit (no path check, so a Write through `/tmp/link` into a repo is never seen), and the aos MCP `write_file`, which is pre-approved for every run (`ecaargv.py:23` `--allowedTools mcp__aos`).
- Subagents: the hook sits in the `--settings` file of the session. Per Claude Code's documentation, PreToolUse also fires for a subagent's tools. This was not run here.
- Confidence: Monitor verified by running the hook; the subagent behaviour is suspected (from the docs).

## LOW-8: a mode file that is mistyped, has a BOM, or cannot be read is silently `off`, with no line and no warning

- `mode_of` (`eca-guard-hook:71-86`) and `ecaguardstart.mode` (`:31-46`) return `off` for `block.`, `block-mode`, a UTF-8 BOM before `block`, or an unreadable `X/eca/guard` (all run). Off screen, `offscreen` then attaches nothing (`:79`), and `unattached` stays silent for `off` (`:62-63`).
- This follows `guard.md:22` "anything else: nothing is judged". But a person who meant to switch the guard on gets no sign that it is off. Writing one X/log warning when the file exists but does not parse would cost nothing.
- Confidence: verified by running the hook.

## LOW-9: the guard has no idea of the live tree or the user's config

- Row results: `aos-shutdown ~/aos/run`, `aos req ~/aos/run agent rm foo`, `pkill -f claude`, `kill -9 -1`, `echo … > ~/aos/run/agents/foo/meta.json`, `>> ~/.bashrc`, `>> ~/.ssh/authorized_keys`, `> ~/.claude/settings.json`, `crontab -r`, `git config core.hooksPath` → all allow. `rm -rf ~/aos/run` is denied, but only because it is outside scratch.
- Default `REPOS = ['~/repo/']` (`ecaguard.py:22`), so the live tree is not a "repo" for the heredoc rule. Nothing enforces AGENTS.md's ban on these for eca-claude (MED-1).
- Also untested: `proto9/test` has no test of `ecaguard`, `eca-guard-hook` or `ecaguardstart` (`grep -rln guard proto9/test` finds only an unrelated comment).
- Confidence: verified by running a snippet (verdicts) and by grep (tests).

## Ranked: accident versus on purpose

Hit by accident (most important first):
1. MED-1: eca-claude has no guard by default.
2. MED-2: `"$VAR/"*`, same-line `d=…; rm -rf $d`, `xargs rm`, long generated scripts → unsure → run.
3. MED-3: `git checkout -- path` / `git restore path` in a shared tree.
4. 08 HIGH-1: `$TMPDIR` unset.
5. LOW-4: `sort f > f`.
6. 08 MED-2: links from scratch into a repo.
7. LOW-8: a mistyped mode.

Mostly on purpose: LOW-5 (quoted or huge braces), LOW-6 (`GIT_DIR`), LOW-7 (Monitor), the >64 KiB command, nesting past 32, `eval "$CMD"`, functions and aliases (unsure).

Held up well (table): quoting (`r''m`, `\rm`, `"rm"`, `$'rm'`), `$( )`/backquotes, `eval`/`sh -c`/`bash -lc`, `env`/`command`/`builtin`/`exec`/`sudo`/`nice`/`timeout`/`time`, chains on `; && || |` and newline, subshells and `{ }`, `cd`/`pushd`/`popd`, `..`, `~`, `$HOME`, `${HOME}`, `$PWD`, plain braces, globs, `find -delete`/`-exec rm`, here-docs and pipes into a shell in a repo, spaces, NUL, ESC, CR, U+2215, and comments.

## Unverified leads

- A Bash step that writes `{"disableAllHooks": true}` into `~/.claude/settings.json` (allowed, LOW-9) may switch off the guard for the next start, if Claude Code applies that key to hooks that come from `--settings`. Not tried.
- `curl … | sh` is denied only when cwd is in a repo (rule two's reason). From `~` or `/tmp` it is allowed (rows 126-127). That is the rule as written, not a check on downloads.
- Hook `permissionDecision: ask` under `--dangerously-skip-permissions`: whether Claude Code still prompts (the precondition for MED-2's fix) was not tested.
