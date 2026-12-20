This file continues 08-eca-deep.md (alt-audit-1220 item 1, second pass): LOW findings 7 to 12, the hook failure table, what codex/pi/agy do not get, the spec pages of spec/agent/eca that contradict each other, and leads.

# 08 eca deep: second pass (part 2 of 2)

## LOW-7: if `aos req X src` fails, the source's blocking hooks are silently not attached, and inside the agent the failure is cached for its whole life

- Spec: `proto9/spec/agent/eca/claude/hook.md:22` "If hooks that should block cannot be attached, the CLI must not run." A missing file is the only case that is "not an error" (`:23`).
- Code: `proto9/lib/agent/eca/claude/ecaclaudebase.py:70-80` `source_of` asks the agent itself (`aos req X src`, 10 s). On any failure it stores `''` in the module-level `_src[root]`. `ecaclaude.py:29-31` (`source_hooks('')`) then returns `{}`, the same as "no file". This is used:
  - off screen: `ecaclaude.merge`, a new process each call;
  - on the screen: `agentecaopen.py:60-61` and `ecaa2aset.write_settings` → `merge`, inside the agent process. There the cached `''` stays until the agent restarts, so every later `eca open` drops hooks.json and the skills with no warning.

  The agent already holds `self.src` (`agentcalls.py:74-75`), so the round trip is not needed there.
- Confidence: the fail-open path is verified by reading. What makes the request fail (a timeout, serving not up yet) is suspected.

## LOW-8: codex, pi and agy never recover from a lost conversation; every round fails until someone deletes `X/eca/session.json`

- Spec: `proto9/spec/agent/eca/main.md:28` "While the screen is closed, messages must still be answered." Recovery (`claude/session.md:15-21`) is specified only for Claude Code with claude carried.
- Code:
  - codex runs `codex exec resume <sid>` (`proto9/lib/agent/eca/ecaargv.py:60`); a failure is only `codex exited N` (`ecallmturn.py:114-115`).
  - agy's `session/resume` error becomes `agy: …` (`ecaagy.py:150-151,159-165`).
  - pi reuses `--session-id <sid>` (`ecaargv.py:69-70`).
  - Only `ecallmclaude.first_run` (`:37`) looks for "No conversation found".

  After a codex thread or agy session expires or is deleted, each round is a failed llm call, with no log line explaining why.
- Confidence: the code path is verified by reading. What each CLI prints for an unknown id was not run.

## LOW-9: pi returns no usage, and its ledger stays empty (codex is 01-eca MED-2)

- Spec: `proto9/spec/agent/eca/ledger.md:11,27`.
- Code: `proto9/lib/agent/eca/ecaargv.py:67` runs `pi -p` (text mode), and `ecallmturn.py:91-93` replies `{'text': out.strip()}`. With no usage and no ledger line, `compact_auto` (`compact/compact_auto:20-21`) never fires for a pi eca, and `agent tokens` shows nothing.
- Confidence: verified by reading (whether pi's JSON mode carries usage was not checked).

## LOW-10: eca-llm attaches aos-mcp whether or not the agent carries the aos-mcp extension

- Spec: `proto9/spec/agent/aos-mcp/readme.md:17,22`: an agent "can carry aos-mcp"; `X agent ext rm aos-mcp` removes it "immediately".
- Code: `proto9/lib/agent/eca/ecaargv.py:13-23` adds `--mcp-config … --allowedTools mcp__aos` for every run with a root, and pi and agy do the same (`:29-35`, `ecaagy.py:33-41`). No extension is checked. `src/eca-translator/agent/meta.json` does not carry aos-mcp, yet its CLI gets the aos server, pre-approved. `ext rm aos-mcp` on an eca changes nothing.
- Confidence: verified by reading.

## LOW-11: deletes the guard does not see, beyond the spec's "cannot stop" list

- Spec: `proto9/spec/agent/eca/guard.md:32` "(`rm -r`, `find -delete`, `git reset --hard`, `git clean -f` and the like)"; `:50-55`.
- Run (`judge`, with cwd inside a repo). Each of these is `allow` with no line:
  - `rsync -a --delete /tmp/empty/ /home/u/repo/`
  - `shred -u /home/u/x`
  - `python3 -c 'import shutil; shutil.rmtree("/home/u/x")'`
  - `perl -e 'system("rm -rf /home/u/x")'`

  Commands over 64 KiB (`ecaguard.py:19,247-249`) are unsure and pass, so a slip padded with a long comment is not judged.

  For contrast, `bash -c`, `eval`, `sudo`, `env`, `command`, `\rm`, `busybox rm`, `-C`, `cd` / `pushd` / subshells, `~`, `$HOME`, `..`, braces and globs are all caught.
- Confidence: verified by running a snippet.

## LOW-12: a steps line does not hold "the whole step"

- Spec: `proto9/spec/agent/eca/events.md:17` "The line before records the whole step: the tool, input, and folder."
- Code: `proto9/lib/agent/eca/steps/eca-steps-hook:34,66-89` cuts `tool_input` to 4 KiB (8 KiB per line, `:218-240`, where the last fallback also drops `session_id` and `tool_use_id`, so the step cannot be paired). A Bash command over 4 KiB therefore reads as "the command was cut … not read" in the view. `steps/README.md:5` still says "規範：還沒有規範" ("no spec yet"), but events.md exists.
- Confidence: verified by reading.

## (a) Hooks Claude Code runs: input, failure, exit

| Hook | Bad stdin | Its own limit | Exit / blocks? |
|---|---|---|---|
| `ecaclaudehook.py` (SessionStart, Stop, StopFailure, PostCompact) | exception swallowed | none of its own; `emit` 10 s, `src` 10 s; off screen all but PostCompact run under `setsid -f` (not waited for) | always 0, never blocks |
| `eca-a2a-hook` (screen) | swallowed | lock 2 s | always 0 |
| `eca-steps-hook` (Pre/Post/PostFailure, `*`) | not JSON: no line; >32 MiB: salvaged | lock 2 s, then seq null (01-eca LOW-5) | always 0 |
| `eca-guard-hook` (PreToolUse, Bash) | `verdict: error` line, passes | 1.8 s SIGALRM, stdin 8 MiB | 0; deny only as JSON |
| guard wrapper `test -e mode && exec … \|\| :` | | | program missing: `exec` fails, the shell exits 127, Claude Code treats that as non-blocking, the step runs, no line (`guard.md:48` wants a line) |
| `S/eca/claude/hooks.json` groups | the file's top level is checked (`ecaclaude.py:37`); entries inside the lists are not | | the user's own |

So no eca hook fails closed. Each one passes the step, as the spec asks. The exceptions are LOW-7 (hooks.json silently missing) and 01-eca LOW-9 (`--settings`).

## (d) What codex, pi and agy do not get

The spec scopes these to Claude Code, so they are allowed: the guard (guard.md:15), eca-a2a, joining a running turn, images, the claude extension, eca-usage.

These the spec does not scope, and the other CLIs miss them:
- usage and the ledger: codex (01-eca MED-2), pi (LOW-9), agy (01-eca LOW-8 shape).
- recovery from a lost conversation (LOW-8).
- the steps file for a codex or pi screen: events.md:15 says "each CLI tool call", but no hook is registered for them (`agentecaopen.py:75-85`); see S5.
- following a person's `/resume` in the screen (claude only; allowed by session.md).
- agy approves every tool off screen (01-eca lead).

## (f) Spec pages in spec/agent/eca that contradict each other

- **S1** The llm line has its own `--settings` (extends the first pass's hook.md:22 vs claude/main.md:66). There are four different outcomes for one condition:
  - `claude/hook.md:22`: the CLI "must not run";
  - `claude/main.md:66`: it runs and "the agent bears that risk";
  - `claude/compact.md:21`: the agent's own summary call runs through that same CLI;
  - `guard.md:66-67`: `block` refuses, `log` runs.

  The code follows main.md and guard.md.
- **S2** `claude/hook.md:30` "The adapter pre-approves only the agent's tools (those through aos-mcp)" vs `main.md:24` "The adapter arranges permission for the CLI to read the image folder". The code pre-approves `Read(/X/agent/media/**)` in the screen (`ecaargv.py:90`) and uses `--add-dir` off screen.
- **S3** `claude/hook.md:39` lists `Interrupt` as an `eca_stop` source, but `claude/impl.md:47` maps only `Stop` and `StopFailure` to `eca_stop`.
- **S4** `claude/skills.md:33` "pass the message unchanged" vs `claude/session.md:20` (prepend a recap) and `timeout.md:15` (prepend the reminder). A `/name` round cannot be both (LOW-6; the eca-a2a side is 01-eca-kernel 8).
- **S5** `events.md:7,15` defines the steps file for "each CLI tool call" with no CLI named. `guard.md:15-16` limits the guard to Claude Code and calls the steps file "the screen's". Nothing says whether codex and pi screens owe it.

## Checked and fine

- hooks.json that is a folder, a dangling link, not JSON, or not event → list: Blocked before anything is written.
- The claude level's ext ls/rm/add of compact and memory (run): "ext-deleted" is recorded, and compact is back after add.
- `--fresh` keeps the newest id for every CLI (restart.md:13).
- A never-saved id is restarted under the same id with no recap.
- `new_argv` drops `--resume`, `--allow-account-switch` and `--system-prompt-snapshot off`.
- A2a-off screens still follow `/clear` through `eca-a2a-hook X session`.
- eca-usage refuses before typing, and backspaces its text.
- compact_auto asks `--who` before the "big" shortcut.

## Unverified leads

- `E.claude_saved` (`ecalib.py:69-73`) globs every `projects/*` folder, but `--resume` may only look in the current cwd's project. After the agent's cwd changes (`claude/memory.md:15`), the screen would `--resume` an id the CLI cannot find there, and the round off screen would "lose" a conversation that still exists. `CLAUDE_CODE_PROJECT_DIR_NAME` (`claude/impl.md:59`) is not used anywhere.
- Claude Code has other tools that run shell commands (for example a monitoring or background-shell tool). The guard's matcher `Bash` (`ecaguardstart.py:28`) does not see them. Whether they get a PreToolUse with `tool_name` other than `Bash` was not checked.
- A hooks.json whose lists hold non-objects passes `source_hooks`. If Claude Code then rejects the whole `--settings` file, the guard and memory-off go with it.
- `eca-sleep` (`lib/agent/eca/eca-sleep`) has no spec and, per its README, nothing links `X/eca/bin/sleep`, so it is dead code.
