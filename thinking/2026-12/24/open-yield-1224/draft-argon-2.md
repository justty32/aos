The second half of the stage 1 draft of argon (Q7 to Q9 and the bins), cut only for its length.

← [draft-argon](draft-argon.md)

## Q7. Accidental 5-second open

- **Cost:** One interrupted off-screen turn (tokens already spent in that partial turn, any killed subagents/shell commands), ~5-10 s wall time, and one `--resume` turn after `/exit` (mostly cached context).
- **Zero cost:** Zero tokens spent inside the open screen (no injected prompt, `eca-a2a` held), zero dropped messages or cancelled askers, and automatic resume ~1 s after `/exit`.

## Q8. Smallest first build and what waits

**First build:** (1) `screen_opening` lock + `yield` stop in `eca` and `eca-run` (soft interrupt 5 s -> kill child only, keep slot); (2) atomic `adopt` handoff to screen `eca-run` and rollback-to-rerun on open failure; (3) distinct `yielded_for_screen` stalled mark, held `eca-a2a` while open, pre-attach banner, interactive-turn-aware rerun prefix, and `eca take`/`drop-yielded`; (4) `--yield`/`--wait`/`--no-yield` (`open -a` defaults to `--yield`) and watchdog exemption.

**Waits (Bin 3):** keeping background shell jobs alive across yield (`KEEP_BG_JOBS = false`), priority slot queue in `K` when no slot was held (`OPEN_SLOT_PRIORITY = normal`), adopting the slot back on `/exit` (`ADOPT_BACK_ON_EXIT = false`), long-open screen warning (`SCREEN_OPEN_WARN_H = 2`).

## Q9. What the host overlooked

1. **Fact 4 + Fact 5 `eca-a2a` flood:** Naive `(e)` stalls `m1` and opens the screen, immediately letting `eca-a2a` dump `m2..m20` (with `m1` riding along) in front of the user, where Escape drops them forever.
2. **Double execution after interactive chat:** Resuming `m1` after `/exit` without noting user turns done inside the screen causes the agent to redo work the user already finished interactively.
3. **Round-start race during yield:** Without holding `screen_opening` *before* stopping the CLI, a queued message or `compact` can start a new round in the gap before open finishes (the exact Fact 2 race).
4. **Finished-during-grace race:** If `claude -p` emits its final answer during the 5 s soft-stop window, deliver that answer normally; do **not** stall `m1` or discard a completed reply.
5. **No-slot-held and `compact` cases:** Waiting-for-slot rounds have no slot to `adopt`; a running `compact` must abort cleanly, not stall as a user round.
6. **Concurrent `eca open --yield`:** A second opener must wait on `screen_opening`, never yield the first opener's screen.
7. **Hard-kill transcript corruption:** If `SIGKILL` truncates the CLI's JSONL transcript and `--resume` fails, surface the failure instead of looping failed reruns.

## Bins

- **Bin 1 (Format/promise):** Never two CLIs on one conversation; `screen_opening` serializes yield and open; atomic `adopt` keeps a held slot; distinct `yielded_for_screen` mark (watchdog-exempt); no prompt injected on open.
- **Bin 2 (Open):**
  - `screen_a2a` on yielded open: default `hold`; chooser caller/user (`eca a2a on|hold`, `eca take`); seen in `eca status` and banner; test open yielded screen with 2 queued msgs under `hold` (0 enter) vs `on` (enters screen).
  - Busy-open mode: default `--yield` on `open -a`, `--no-yield` on bare `eca open` (`on_open_busy`); chooser caller/owner; seen in `eca open` reply and config; test `--yield`, `--no-yield`, `--wait`.
- **Bin 3 (Not yet):** `YIELD_GRACE_S = 5`, `TERM_GRACE_S = 2`, `KEEP_BG_JOBS = false`, `OPEN_SLOT_PRIORITY = normal`, `ADOPT_BACK_ON_EXIT = false`, `SCREEN_OPEN_WARN_H = 2`.
- **Bin 4 (For him):** None -- every open policy fits Bin 2 with a safe default and chooser.
