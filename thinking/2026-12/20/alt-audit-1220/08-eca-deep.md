This file is the alt-audit-1220 item 1 second pass (eca, part 1): new findings on the guard, the claude extension's hooks and sessions, and the usage ledger, ranked by severity. Nothing from 01-eca*.md or 07-*.md is repeated.

# 08 eca deep: second pass (part 1 of 2)

Scope read for this pass, file by file: `lib/agent/eca/claude/*` (ecaclaude, ecaclaudebase, ecaclaudelist, ecaclaudellm, ecaclaudehook, eca-usage, ecausage, README), `guard/*` (eca-guard-hook, ecaguardstart, ecaguard, README), `steps/eca-steps-hook` and the reader part of `ecasteps.py`, `eca-a2a/ecaa2aset.py` and `eca-a2a-hook` (only for the hooks they register), `eca-llm`, `ecallmturn.py`, `ecallmclaude.py`, `ecallmusage.py`, `ecallmrun.py`, `ecaargv.py`, `ecaopts.py`, `ecamedia.py`, `ecalib.py`, `ecaagy.py`, `agentclaude.py`, `agentecaopen.py`, `eca-sleep`, `compact/agentcompact.py` (claude part), `compact/compact_auto`; `src/eca-{claude,butler,translator}` and `install/eca-*-system.md`. Spec: every page of `spec/agent/eca/claude/`, plus `guard.md`, `impl/guard.md`, `events.md`, `ledger.md`, `restart.md`, `timeout.md`, `eca-usage.md`, `impl/eca-usage.md`, `as-eca.md`, `impl/main.md`, `main.md`, `main-screen.md`, `aos-mcp/readme.md`.

Snippets were run with `python3 -I`, importing the repo modules with made-up input in a `mktemp -d` folder. No CLI or model was run.

Counts for both parts: HIGH 1, MED 2, LOW 9, plus 5 spec contradictions (part 2) and leads.

## HIGH-1: when TMPDIR is unset, the guard counts any path that starts with `$TMPDIR` as scratch, so `rm -rf $TMPDIR/*` (which is `rm -rf /*`) passes with no line

- Spec: `proto9/spec/agent/eca/guard.md:32` "`no-destroy-outside-scratch`: deleting or resetting … aimed outside the scratch folders." `:44` "When a rule cannot tell, the step passes, with a line." `proto9/spec/agent/eca/impl/guard.md:20` lists the default scratch folders as `~/aos/scratch/`, `/tmp/`, `$TMPDIR/`.
- Code: `proto9/lib/agent/eca/guard/eca-guard-hook:118-119` sets `tmpdir=None` when `TMPDIR` is not in the hook's env. `proto9/lib/agent/eca/guard/ecaguard.py:68-71` (`Places.place`): when a path matches `^\$\{?TMPDIR\}?(/.*)$` and tmpdir is None, it returns `('tmpdir', p, False)` at once. It does not fold `..` and does not check for a glob. Then `:90-92` (`under`) counts any `'tmpdir'` path as being under the `$TMPDIR/` scratch root.
- Effect: TMPDIR is unset by default on most Linux systems, including this machine (`${TMPDIR-unset}` → `unset`). In that case bash expands `$TMPDIR` to an empty string, so every one of these commands reaches the real root or home:
  - `rm -rf $TMPDIR/*` → allow (bash runs `rm -rf /*`)
  - `rm -rf "$TMPDIR"/../home` → allow
  - `rm -rf $TMPDIR/../home/u/repo` → allow
  - `find $TMPDIR/../home -delete` → allow
  - `echo x > $TMPDIR/../home/u/repo/p/f` → allow (the heredoc rule is bypassed the same way)

  Each verdict is `allow`, so mode `block` stops nothing and mode `log` writes no line.
- With `TMPDIR=/tmp` set, the same `rm -rf $TMPDIR/../home/u/x` is correctly denied (it is folded through `B.norm`). Only the unset case is broken.
- Fix: when TMPDIR is unset, treat `$TMPDIR` as `''`, the way bash does, and judge the rest as a plain path. At the least, fold `..` and treat a glob as `inner` before the tmpdir shortcut.
- Confidence: verified by running a snippet (`ecaguard.judge(cmd, '/home/u/repo/proj', Places('/home/u', None, None, None))`).

## MED-2: a symlink under a scratch folder lets `rm -rf` empty a repo

- Spec: `proto9/spec/agent/eca/guard.md:32` (as above). `:50-55` ("What it cannot stop") lists script files, variables, `cp`/`mv`/`sed -i`, and Write/Edit. It does not list symlinks.
- Code: `proto9/lib/agent/eca/guard/ecaguard.py:85` folds paths lexically (`B.norm(self.tilde(p))`) and never resolves links. `under()` (`:87-100`) compares strings only.
- Run:
  - `ln -s /home/u/repo /tmp/l && rm -rf /tmp/l/` → allow.
  - `rm -rf /tmp/l/*` → allow.
  - I checked GNU rm in a fresh `mktemp -d`: `rm -rf $T/l/`, where `l` is a link to `$T/repo`, exits 0 and leaves `repo` empty.

  The same applies to any link from `~/aos/scratch/` into `~/repo/` (worktrees and "shortcuts" are common there).
- Fix: `os.path.realpath` the fixed part of each target before `under()`. The hook runs on the same machine before the step, so the link already exists, except when the same command creates it; that case can stay unsure.
- Confidence: verified by running a snippet (guard) and a real `rm` on throwaway files.

## MED-3: usage.jsonl keeps every denied tool call's full input, unmasked and with default permissions; one line has no size limit

- Spec: `proto9/spec/agent/eca/ledger.md:17` "`cli` is the CLI response unchanged except for removing the answer text."; `:21` 1 MiB rotation. `proto9/spec/agent/eca/claude/hook.md:28` "No person is present in a round off screen. If a step needs a person's approval, … the CLI treats it as denied."
- Code: `proto9/lib/agent/eca/ecallmusage.py:55-63` writes the whole result except `result`. That includes `permission_denials`, whose entries carry `tool_name` and the full `tool_input`; the adapter itself reads them at `proto9/lib/agent/eca/ecamedia.py:137-141`. The file is opened with `open(f, 'a')` (mode 0644 under the usual umask), inside `X/eca` made with the default mode (`ecalib.py:25`).
- What happens: in every round off screen without `--dangerously-skip-permissions`, each Bash command or Write that is not pre-approved is denied, and its whole input lands in `X/eca/usage.jsonl`. Examples: `curl -H 'Authorization: Bearer sk-…'`, or the full content of a denied Write. The steps file deliberately masks keys and is 0600 in a 0700 folder (`steps/eca-steps-hook:7-9,132,151,260-262`), and the guard log masks too (`eca-guard-hook:167`). The ledger, which "is for people and status pages", does neither. A denied Write of a 5 MiB file makes one 5 MiB line. The 1 MiB check runs before the write, so rotation does not bound a line.
- The code follows the ledger's "unchanged" rule. The leak comes from that rule. Fix: drop or mask `permission_denials[].tool_input` (keep `tool_name` and the count), and write the file 0600.
- Confidence: verified by reading. The `permission_denials` shape is the one ecamedia.denied already relies on.

## LOW-4: off screen, and in a screen without eca-a2a, `eca_stop` lacks the `"hook"` key

- Spec: `proto9/spec/agent/eca/claude/hook.md:39` says `eca_stop` has the extra key `"hook"`: "the source CLI hook event, `Stop`, `StopFailure`, or `Interrupt`".
- Code: `proto9/lib/agent/eca/claude/ecaclaudehook.py:31,39-46` builds `{'agent': root}` and adds only `error`. Only the a2a screen's hook (`eca-a2a/eca-a2a-hook:41`) adds `hook`.
- Run (emit stubbed): Stop → `{'event': 'eca_stop', 'agent': X}`; StopFailure → `{…, 'error': True}`. No `hook` in either. An agent hook cannot rely on the key; it is there only in one of the three kinds of start.
- Confidence: verified by running a snippet.

## LOW-5: `agent compact` with the compact item checks `-k` and the screen before "no conversation", in the opposite order to the spec

- Spec: `proto9/spec/agent/eca/claude/compact.md:51` "With `compact` and no CLI conversation yet … (looked at first, before `-k` and the screen) … Return exit code 0 with one line on stdout starting with `nothing to compact`".
- Code: `proto9/lib/agent/compact/agentcompact.py:101-109` checks `-k` first (returns 2), then the screen (returns 1), then `not sid or not claude_saved(sid)` (returns 0).
- What happens:
  - `X agent compact -k 3` on a new eca on Claude Code returns 2 instead of 0 `nothing to compact`.
  - With a fresh screen open and nothing typed yet, `X agent compact` returns 1 ("ask in the screen") instead of 0. The id has been written by open, but `claude_saved` is still False.
- Confidence: verified by reading.

## LOW-6: an owed recap is put in front of a `/skill` round, so the slash command reaches Claude Code as plain text

- Spec: `proto9/spec/agent/eca/claude/skills.md:33` "`X agent say /<name>`: pass the message unchanged to the CLI, which treats it as a skill call." `proto9/spec/agent/eca/claude/session.md:20,25` says to prepend the recap to the next round off screen.
- Code: `proto9/lib/agent/eca/ecallmturn.py:49` `text = CL.owed(root, req, text)` → `proto9/lib/agent/eca/claude/ecaclaudellm.py:99-102` returns `recap + text`. `ecallmturn.py:58` then decides stream mode on the changed text (`not text.lstrip().startswith('/')`). The lost-conversation retry does the same: `ecaclaudellm.py:118` `recap(req, GONE) + plain`.
- What happens:
  1. The screen found the conversation lost, so `recap.json` is written.
  2. The next round off screen is `X agent say /review`.
  3. Claude Code gets `(The previous conversation could not be continued …)\n…\n\n/review` in stream-json and answers it as prose. No skill runs.
  4. Because that round succeeds, `answered()` drops the recap. The slash call is silently lost.

  The two spec pages ask for incompatible things here (see S4 in part 2).
- Confidence: verified by reading.
