Second independent review (opus, 12-18 ~16:01) of stage B's patch stage/B-wip2.patch (base = b/base2 = HEAD 25acec573 + stages A, D, C); verdict FIX-NEEDED (one new must-fix, A). Read by code only, nothing run.

## Rebase merge onto stage D (eca-llm): intact
- `G.offscreen` runs and returns its refusal before `turn_argv`, `MT.pending` and `E.write_session`; `MT.plan` before it only reads the record, so nothing is written before a refusal.
- The guard is passed to `CL.start`; the not-carrying case still gets its guard-only `--settings` file.
- A switch round (`sid=''`) builds the same `cmd`, so it keeps the guard; the lost-conversation retry rebuilds from the same `cmd` (`CL.new_argv(cmd, cur)`), so it keeps the guard too.

## First review's findings
- 1 — CLOSED-BUT: a busy mark with no prompt_id (older hook) is left alone on Interrupt; not stuck forever (the next Stop, StopFailure or SessionStart clears it; mail_gate ignores marks older than 3 h). UserPromptSubmit carries prompt_id in this CLI version (facts line 67).
- 2 — CLOSED-BUT: several sentences are fine (each receipt with our ack keeps the state "running"); an `interrupt` row from before our receipt is ignored. The remaining hole is new finding A.
- 3 — CLOSED (`MT.pending` before `write_session`); a tiny window remains, nit B.
- 4 — CLOSED: `pending` writes `owed=why`, `answered` clears it once. A round that fails after the CLI saved the new conversation does not paste twice into it: `plan` sees the owed reason on the same session and switches again into a fresh one (cost: one orphan conversation).
- 6 — CLOSED (owed carried only when `rec.session == sid`).
- 7 — CLOSED (`agentcompact.py:186` calls `rebase(..., h[:1], ...)`).
- 5 and 8 were open in this patch (the worker was on them); 9–14 not rechecked.

## New findings

A. **must-fix** — `eca-a2a-hook` Interrupt branch, with `ecaa2arun.answer` (line 148) and `ecaa2aesc.our_turn` (line 32).
- Sequence: a person's own turn runs in the screen, our envelope is queued behind it; the person presses Esc. Per facts §c the hooks fire: UserPromptSubmit for our queued envelope, then Interrupt for the person's turn, then (later) Stop for our turn.
- What goes wrong: the hook writes the `interrupt` row whether or not the prompt_id matched (`ended` only controls clearing the busy mark and emitting `eca_stop`). `answer()` sees our receipt and then that `interrupt` row, and returns 1 ("stopped in the eca screen") while our turn is actually running. The agent counts a failed llm call and keeps the words for the next round, which sends them again to a conversation that already has them and is answering them; the CLI's real answer is lost. `our_turn` also says "ended", so a later cancel sends no Escape to our running turn.
- Smallest fix: put `prompt_id` on both the `prompt` and `interrupt` rows; `answer` and `our_turn` treat an interrupt as ours only when its prompt_id equals the prompt_id on our acked prompt row; if either side has no prompt_id, fall back to "a later prompt row with a foreign ack ends ours".

B. nit — eca-llm main, between `MT.pending(cur)` and `E.write_session(keep)`: a switch round killed between those two writes leaves the record naming the new session (with the owed reason) and session.json the old id; the next round finds "no record of this conversation", adopts, and the mismatch is forgotten. Fix: none needed now, or have `plan` also accept a record whose session is not the current one but is pending with an owed reason.

C. **should-fix / decision for the user** — `into_screen` when `R.run` returns 1 after an Esc (a person's or ours): `MT.answered` is not called, given.json stays "pending" with the round's words counted as given; the round fails, the agent keeps its words, the next round matches (no switch) and the screen path puts the round's items in again: the CLI gets the same words a second time, and a person's deliberate Esc is undone by the agent's retry. Choice: an Esc drops the round's words, or resends them as now.

D. nit — `eca-a2a-hook`: the `interrupt` row is written even when nothing is waiting (`A.wanted` may filter it; not checked).

## Not done
Spec pages (only eca-a2a/interrupt.md line 23 was compared: agrees with the code, and like the code does not deal with an `interrupt` line coming from another turn); match.md, events.md, the hook.md table, timeout.md, en against zh; the worker's unit file; no test reproducing finding A.
