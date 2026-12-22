Task sheet for step 7a, agent part, of line agent-ops-1222 (`aos-fork`: make a new fsm agent that keeps what another one learned): spec, code and test, one sol each.

# Step 7a (agent): `aos-fork` for fsm agents

Read first: `thinking/2026-12/22/agent-ops-1222/design-fork.md` (all of it), `plan-fork.md` step 7a. The kernel part (`kernel exec --stopped --like ID --staging`, `start`/`wake` refuse `staging`, `rename` clears it) is done this morning in `proto9/spec/proc/kernel/exec.md` "Stopped instances": use it, do not change kernel files. Rules: `proto9/spec/impl/`. **Change no line you do not need.** Do not touch `~/aos/run`. You run no tests.

Facts from the code (check them, do not trust blindly):
- `PROC/agent/save.json` is written whole by `agentsave.py` `save()`; keys `SAVED` (`n llm llm_timeout system history tools descs hooks cwd_set usage original`) + plug keys (`agent.py` `SAVED`) + `groups inbox known answers heard`; kept paths are `$AOS_HOME/…` folded (`kept_paths`). Goal and mail are their own files/exts under `PROC/agent/` (find them; they are reset = not copied).
- Pictures: history entries carry `media: [{"path": …}]` pointing into `PROC/agent/media/…` (`image/agentmedia.py`).
- Timers: `PROC/agent/timer/list.json` `{"n", "timers": [...]}` written by `timer/timerproc`; each timer has `next`, `last`, `cannot_call`, `anchor`, `period` (periodic) or is a one-shot; `timerclock.py` needs `next`.
- The system text is read by `agentround.py` (`req = {'system': self.system …}`), `compact/agentcompact.py` (`system = self.system`), `eca/agentecaopen.py`.

## What it does (all parts follow this exactly)

`aos-fork K ID NEW [--cwd DIR] [--recap FILE] [--apply] [--start]`, K a kernel endpoint (as `aos req` takes it), ID an fsm agent proc of K.
1. Read ID's instance (row `path` from `procview.ls(K)`; `lib/proc/procview.py`) and its `agent/save.json` **once**. Refuse (exit 1, English) unless `groups` and `inbox` are empty or missing: `"<ID> has open rounds or queued messages: wait, or sleep it, then fork"`. Refuse an eca parent (`PROC/agent/eca/` exists, or the proc's source is eca: pick a check and say which) in this step: `"eca agents need --recap; not in this version"`. NEW: kernel name rules and at most 56 chars.
2. Without `--apply`: print a preview (one line per fact: what is copied, what is reset, history entries, media files, timers kept, tools/hooks that differ from `original`, paths that point into ID's instance) and exit 0. Nothing is written.
3. `--apply`: `K kernel exec --stopped --like ID --staging --name NEW.forking [--cwd DIR]`; write the child's files into the printed instance from the one read; then `K kernel rename NEW.forking NEW`; print NEW. Any failure after exec: print the error and leave `NEW.forking` (unstartable); exit 1.
4. `--start` (with `--apply`): `K kernel start NEW` after the rename.
5. The child's `agent/save.json`: copied keys `system history llm llm_timeout tools descs hooks original cwd_set n` and plug keys except the reset ones; reset: `usage` (zero, as a fresh agent writes it), `groups`/`inbox` empty, `known`/`answers`/`heard` empty; plus `"forked": {"from": "<ID>", "at": "<UTC ISO>"}`. `--cwd DIR` also drops `cwd_set`. Not copied: goal, mail, log, anything else under `agent/` except media and timers.
6. Media: each `media[*].path` in the copied history that lies in ID's `agent/media/` is copied to the child's `agent/media/` (same relative path) and the path rewritten.
7. Timers: child `agent/timer/list.json` keeps periodic timers only, with `last: null`, `cannot_call: false`, and `next` = the first grid time after now (use `timerclock.next_on_grid(anchor, period, now)`); one-shots dropped; same `n`.
8. `--recap FILE` (fsm): the child's history is one summary entry with that file's text, of the shape `compact` writes (find it in `compact/agentcompact.py`), and no media.
9. Notice: one helper `effective_system(agent)` (in `agentbase.py` or a small new module) returns `self.system` plus, when the save has `forked`, one line `You are <NEW>, forked from <ID> at <t>; its mail and open messages are not yours.` The agent loads `forked` from save.json (add it to `SAVED` so it survives saves). `agentround.py`, `compact/agentcompact.py` and `eca/agentecaopen.py` use the helper instead of `self.system`. `agent system` (show/set) still shows and sets only the plain text. The child's NEW id is its own proc id (`AOS_PROC_SELF` basename), not stored.

## sol A: spec

New `proto9/spec/agent/fork.md` (English, first line one sentence; the file style of `spec/agent/*.md`): the command, the copied/reset table, `forked`, the notice line, media, timers, `--recap`, the refusals; link it from `spec/agent/readme.md` and `index.md` (one row each). Answer: files.

## sol B: code

`proto9/lib/agent/agentfork.py` (the save reading, child writing, preview facts, media, timers, recap; the only place that knows the field names), `proto9/lib/agent/fork/aos-fork` (executable python, the CLI: args, kernel calls via `aos_req`, prints; header like `lib/proc/watch/aos-watch`), the `forked` key and `effective_system` helper and its three uses, `proto9/install/install-bin` one line linking `bin/aos-fork` (as for aos-watch). Every file under the limits. Answer: files, sizes, what you could not do.

## sol C: test `proto9/test/misc/p-fork.sh`

Like `p-round.sh` / `p-watch.sh` (same frame, fake llm as `p-round.sh` uses). Cases:
1. Parent fsm agent with a few history entries (one with an `--image` picture) and one periodic timer (`agent timer add`) and one one-shot; stop at idle. Preview: exit 0, nothing new under K's procs.
2. `--apply` → NEW listed, not `.forking`; child save.json has the same `history` length, `forked.from` = parent, zero usage, no inbox/groups; its media path points into the child's instance and the file exists; timers: periodic kept with `next` in the future, one-shot gone; parent's `save.json` and media files unchanged byte for byte (sha before/after).
3. `--start`: child runs; ask it one thing through the fake llm and check the request the fake llm got carries the copied history and the notice line in its system text.
4. Parent with a queued message (inbox not empty; e.g. sleep it while one waits, or write a save by hand) → refused, nothing created.
5. A failed write (make the child's `agent` folder unwritable is hard; instead: `--apply` with a NEW whose `.forking` name already exists → exec refuses, exit 1) and `kernel start NEW.forking` of a hand-made staging entry is refused.
6. `--recap FILE`: child history is one summary entry with the file's text.
Answer: file, size, what you could not make work from the sheet.
