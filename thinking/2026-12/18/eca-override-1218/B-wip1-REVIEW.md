Independent review (opus, 12-18 ~15:50) of stage B's first WIP patch (stage/B-wip1.patch, base = HEAD + stage A); verdict FIX-NEEDED.

The match design holds up; normal operation gave no false switch in what was traced (the answer entry is `reply.text` unchanged; the time-limit reminder is stripped from the fingerprint). The bugs are in the Escape/Interrupt path and in the edges around a switch.

## Findings (most serious first)

1. **must-fix — eca-a2a-hook, `Interrupt` branch.** It clears X/eca/busy every time. real-facts §c shows that after an Escape with a message queued, the queued message's `UserPromptSubmit` fires about 1 ms *before* `Interrupt`, then the new turn runs until its Stop. The busy mark is therefore removed while a turn is running (hooks are separate processes; the order is not guaranteed either way). Then: mail_gate (on eca_stop, now emitted too) treats the agent as free during a running turn; a later cancel in `ecaa2aesc.interrupt` sees "not busy" and sends no Escape. Base had the opposite bug (mark left stuck after Esc). Fix: UserPromptSubmit stores `prompt_id` in the busy mark; on Interrupt clear only when the payload's `prompt_id` matches (Interrupt carries `prompt_id` per facts §a; that UserPromptSubmit carries it too is NOT verified).

2. **must-fix — ecaa2aesc.our_turn / the hook: an Escape can land on a person's own turn.** Sequence: our words taken in, our turn runs → the person presses Esc (only Interrupt fires, no event row, the waiting eca-llm sees no stop and keeps waiting) → the person types their own prompt (row has no ack, its stop has not come) → our round hits the time limit or `ctl cancel` → `our_turn` returns 'running', busy is set by the person's turn, one Escape kills the person's turn. Smallest fix: in `our_turn`, a later `prompt` row whose ack is not in `ids` sets the state to 'ended'; also write an `interrupt` row from the hook while waiting and treat it as ended.

3. **should-fix — eca-llm main, `CL.start` raising `C.Blocked` (plus a kill window).** `E.write_session(root, cli, keep)` runs before `MT.pending`. On a switch round, `C.Blocked` returns there without writing the record; a SIGKILL between those two lines does the same. Result: session.json holds the new id, the record names the old session; the next round counts as "no record of this conversation", adopts, pastes nothing — the mismatch is forgotten. Reproduced (b-review/u2.py case C: `why='' paste=False`). Fix: call `MT.pending` right after `turn_argv`, before `write_session`.

4. **should-fix — ecamatch.pending (switch case): a failed switch can lose the paste.** `pending` clears `why` and `owed` and records the new session with the whole history as given. If the CLI never saved that conversation, the retry matches (u2 case B), hits NOT_FOUND, `CL.lost` sees SAID differs from the new id and returns the same id with no recap and no paste: the new conversation starts with no history. Fix: keep `owed=why` in the pending record, clear it only in `answered`; in `plan`, treat an owed reason on `rec.session == sid` as a paste.

5. **should-fix — ecaa2a/`into_screen`: hand-appended user entries are dropped in the screen.** `plan(screen=True)` computes `mt['extra']`, but only the round items go into the screen; the record still counts those entries as given, so the CLI never sees them, and match.md's "they go with this round" is false there (b-review/u.py). Fix: put the extras in as a first message, rendered with `EXTRA`.

6. **should-fix — ecamatch.plan: `owed` carries over to a new session.** `p['owed']` is taken from the record whenever `cli` matches, even when the record is for another session. So a person's /clear in the screen (new session) still ends with a switch and paste at the first round off screen (u2 case A). match.md says a person switching the conversation in the screen is left alone. Fix: `owed` only if `rec.session == sid`. (Whether a /clear should erase an owed switch is the user's decision; code and spec disagree today.)

7. **should-fix — agentcompact (`rebase(..., h, ...)`).** It records the summary plus `h[end:]`. With CLI compact there is no `-k`, so `h[end:]` holds only entries added while compact ran, which the CLI never got; they are recorded as given and never sent. Fix: `rebase(..., h[:1], ...)`; anything after then goes along as user entries, or switches if it is an assistant entry.

8. **should-fix — the "pending" state is written but never read.** A round whose call failed before the CLI took the words (claude exits non-0 at start, a rate limit), then is `ctl cancel`ed, gives a false switch (u2 case D). At minimum call `MT.restore` on exits where the CLI clearly took no turn (no JSON, or `num_turns` 0), or say in the spec that a cancel after a failed call may switch.

9. **should-fix (decision for the user) — eca_stop on Interrupt.** When a person presses Esc on their own turn, mail_gate is now told the agent is free; the held mail summary goes into the pane right away and starts a turn just as the person is about to type. Base held it. The claude/hook.md eca_stop table ("hook" is Stop or StopFailure only) is not updated.

10. nit — CL.lost off screen with the record on: the new conversation gets a 6-entry recap, but `answered` records the whole history as given (a `MT.paste` there would make the record true). When a recap is owed and there are extras, `CL.owed` and `MT.prompt` both prepend history (duplication).
11. nit — screen path with `sid==''`: `paste=True` is ignored by `into_screen`, yet the record says the whole history was given.
12. nit — `ext rm image`: `media_strip` rewrites every entry with pictures, so the next round switches; may be intended, match.md does not list it.
13. nit — `screen_interrupt` logs through agentbase.log, not X/log. A waiting mark left behind at agent stop makes a later off-screen cancel log the misleading "queued … not interrupted" line.
14. Spec: match.md en/zh pass `--same-as`. Not in match.md: the compact summary call (no "round") is compared on the common prefix and can itself switch. Missing pages: agentscreen cites "Interrupt the screen's turn" in eca-a2a, which does not exist in the patch; the hook.md table is not updated.

## Unchanged paths (read only, not run)
codex and pi look unchanged (`MT.on` false → `mt` None; the text expression is the same as base whenever `cl` is false; `R.run`'s `put` defaults to None). The agy branch returns before the new code. For an agy or codex eca, `screen_interrupt` finds no waiting mark and does nothing.

## Not done by the reviewer
t1-offscreen.sh and fake-CLI end-to-end runs; a fake-CLI run of codex/pi; whether UserPromptSubmit carries `prompt_id`; the multi-sentence screen round (when an Escape stops our first sentence's turn, our remaining queued envelopes of the cancelled round start a new turn and get answered anyway, per facts §c — the code does not address it).

Reviewer's scripts: ~/aos/scratch/eca-override-1218/b-review/ (u.py, u2.py, run-u1.sh, tree/).
