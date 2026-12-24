Stage 1 of the design line open-yield-1224: the independent draft of argon (written without seeing the others).

# draft-argon

## Q1. Pick and strongest objection

Pick **refined `(e)` (YIELD)**: stop the off-screen CLI cleanly, keep the round as `stalled` under a distinct yield mark, hand the slot over by `adopt`, **hold `eca-a2a` off the screen by default**, and rerun off screen after `/exit`.

Why not the others: `(a)` drops rounds and fails askers; `(b)` injects a turn into the screen on every open (breaking accidental open and making the user wait); `(c)` breaks `claude -p` structured output and cannot work on `codex`, `pi`, or `agy`; `(d)` only helps at boot, not mid-day.

**Strongest argument against `(e)`:** cutting a live CLI kills in-memory subagents and half-run shell commands, and resuming later can still repeat non-idempotent side effects if the model ignores the check-first prefix. Only `(c)` avoids cutting, at a cost the current CLIs cannot pay.

## Q2. After the cut: cut round, queue, and incoming work

Under naive `(e)`, `eca-a2a` immediately dumps 20 queued messages (plus the stalled round riding along) into the screen in front of the user, and pressing Escape drops a round for good (Facts 4, 5). That breaks "the agent gives way".

Default on a yielded open (**Bin 2 `screen_a2a`**): **hold all three** -- (i) the cut round, (ii) queued messages behind it, and (iii) new letters and asks -- off the screen while the person talks.

- **What he sees:** Before attaching, `eca-attach` prints 2-3 plain lines (not injected into the CLI prompt): the yielded round id and first line, whether the stop was clean or forced, how many messages are held, and how to pull work in. Inside the resumed CLI he sees the half turn in scrollback and an idle prompt ready for him.
- **Continuing the cut work in front of him:** He runs `aos req X eca take` (or `eca a2a on`) from another pane or hook to feed the held round into the open screen; its answer then goes to the original askers and clears `stalled`, so `/exit` will not run it again.
- **Avoiding double work if he just types directly:** When `/exit` closes the screen, if the CLI transcript grew by interactive turns during the screen, the off-screen rerun prefix says: *"(Yielded for user screen; user had N turns since. Check the conversation and workspace; if already done, report the result and do not redo it.)"* He may also run `aos req X eca drop-yielded` if he handled it himself.
- **Long open screen:** Askers stay waiting with clear status; `aos-top` shows `screen(2h, 20 held)`.

## Q3. Stopping the CLI and what may be lost

- **Active `claude -p` (stream-json):** Send stream-json soft interrupt on stdin, wait up to `YIELD_GRACE_S = 5` s so it flushes its transcript and exits cleanly; if still alive, `SIGTERM` to process group (2 s), then `SIGSTOP+SIGKILL` to the tree. For `codex`/`pi`: `SIGINT` (5 s) -> `SIGTERM` (2 s) -> tree kill.
- **CLI subagents and half-done shell commands:** Soft interrupt unwinds them when possible; a forced kill terminates them mid-flight. In-memory subagent state and unsaved command output are lost; partial workspace files remain on disk.
- **Background jobs and staying CLI:** A staying CLI has no round to stall; close stdin (2 s), kill remaining background jobs, and list their names in the pre-attach banner.
- **Background `compact`:** Abort cleanly (soft stop -> kill), clear `compacting`, leave history untouched, and do **not** create a stalled round.
- **Call waiting for a slot:** Cancel the wait at once (0 s, 0 tokens lost) and mark the round yielded.
- **Visibility:** The pre-attach banner states `clean` vs `forced (after 5s; shell work may be half-done)` plus any stopped background jobs or aborted compact.

## Q4. Who may make an agent give way

`eca open` takes `--yield`, `--wait [S]` (wait up to `S` s without cutting, default `600`), or `--no-yield` (refuse immediately if busy).

- **Default (Bin 2):** `open -a` from a terminal passes `--yield` so the person's normal command yields at once; bare `aos req X eca open` defaults to `--no-yield` (refuse if busy) so scripts do not cut work by surprise. The agent's bare-open default is settable (`on_open_busy: refuse|yield|wait`).
- **Open without cutting:** Run `aos call X eca open -a --wait` or `--no-yield`.
- **Trust note:** Any agent may already call `agent ctl cancel`; `--yield` is strictly safer than `cancel`. Record caller `--from` when given.

## Q5. Keeping the slot across a cut

Never kill `eca-run` during a yield while it holds a slot. Instead:

1. Under the agent's lock, set `screen_opening` first so no queued round can start.
2. Tell the off-screen `eca-run` (via control pipe/signal) to stop **only its child CLI** while `eca-run` stays connected to `K` holding the slot and passes `(slot_num, key)` to the agent (`0600` lease or pipe).
3. Wait until the child CLI exits (guaranteeing one CLI per conversation).
4. Screen-side `eca-run` calls `K adopt <slot_num> <key>`, moving the live slot atomically without touching `K`'s queue; the off-screen `eca-run` then exits.
5. If screen open fails after `adopt`, release the slot and rerun the yielded round at once.

If the off-screen call held **no** slot yet (still queued at `K`), yielding creates no slot: pre-check or try `K` before stalling, and if `K` refuses `"no slot"`, fail `open` and restart the round immediately.

## Q6. What askers, letter senders, and the watchdog see

- **Askers:** `ask -k` and `listen` keep waiting seamlessly until the round finishes after `/exit` (or via `eca take`). Plain `ask` waits up to `-t`, then returns exit `3` with the message id (never `error: cancelled`). Status shows `screen(yielded m1, +N held)`.
- **Letter senders:** Already-delivered letters stay inside `m1`; new letters queue normally and run after `/exit`. Nothing bounces.
- **Watchdog:** A yielded/screen-held round carries a distinct `yielded_for_screen` state; the watchdog suppresses stalled-round alerts while the screen is open (Bin 1 state distinction).

The rest: [draft-argon-2](draft-argon-2.md).
