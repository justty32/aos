Argon's round 3 check of agent-ops-1222 `design.md` against `round3-brief.md`, `facts-*.md`, and proto9 code.

# Round 3 Check (argon)

1. §4 L36,L48,L50 (`kill` timeout + `by: kill` = `left`): `kill` waits 5 s (20 s with `kernel/`) + cleanup (`facts-kernel.md` §3, `kernlib.py:20-21,280`),
   beating watch's 5 s cap; kernel then sets `by: kill` = `left` (abandoned, no alert).
   Fix: 30 s timeout on `kill --if-since` + pending-restart mark in `watch.state/1` before `kill` so the next pass runs `start` or notifies `gave_up`.

2. §5 L71 (eca `--recap` unseen): `eca-llm:78` (`ecamedia.py:13-18`) prompts only from `req['round']`, ignoring `history`;
   a `history summarize` entry never reaches a fresh CLI session (`recap.json` also caps at 500 chars, `ecaclaudellm.py:25,95`).
   Fix: save `--recap` as a one-shot seed (`forked.recap`) prepended by `eca-llm` on the first fresh turn (`sid == ''`), cleared once saved.

3. §5 L67-69 (missing `agent/media/`): copied `history` keeps `<parent>/agent/media/` paths (`agentmedia.py:198`),
   blocked by `--ns` (`kernns.py:94-103`) and deleted by parent `media_gc()`.
   Fix: copy referenced media into `<child>/agent/media/` and rewrite `media[*].path` (or strip via `to_marks` with `--recap`).

4. §5 L63,L72 (`--cwd DIR` lost): L63 has no `--cwd` on `exec --stopped --like ID` while L72 drops `cwd_set`;
   `--ns` binds only kernel `e['cwd']` (`kernns.py:100-103,122-123`) and refuses a `cwd` inside `ID`'s instance.
   Fix: add `[--cwd DIR]` to `exec --stopped --like ID` (keep `cwd: null` if unset; refuse/warn if `ID`'s `cwd` is in its instance).

5. §5 L63-65 (`NEW.forking` cap & D7): `exec --name` caps ids at 64 chars (`kernexec.py:10,27`), failing on 57-64-char `NEW`;
   `NEW.forking` is startable in `ls` (`agent.py:81-90`), missing D7's guard.
   Fix: cap staging id at 64 chars and write a marker `agent.py` refuses to start with, removed just before `rename`.

6. §5 L70 (`forked` notice misses `eca open`): adding it only on LLM calls misses `eca open` (`agentecaopen.py:53-54`),
   mismatching `system.json` sha on later off-screen turns (`ecaclaudellm.py:45-58`).
   Fix: compute effective system text in one helper used by `run_round`, `compact1`, and `eca open`.

7. §2 L18, §4 L51 (`round:` `compact` vs `compacting:`): `agent/status` already emits `compacting: ... gives up at <t>` (`facts-agent.md` §1, `agentcompact.py:82-90`);
   idle compact has no `<ids>`/`step`, and L51 `overdue` misses it.
   Fix: keep `round:` to `llm`/`tool`/`hook`; read `compacting:`'s `gives up at` for `overdue` and the accepted deadline guard.

8. §5 L69 (timer `list.json` `next`): `timerclock.py:22-55` needs `next` (`KeyError` if dropped) and fires past-due one-shots / `--missed once` on `startup=True`.
   Fix: drop one-shots (`period is None`), clear `last`/`cannot_call`, and advance periodic `next` past fork/start time.
