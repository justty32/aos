opus's list of fixes to design.md after the round 3 checks by astra and argon (all accepted; one decided by precedent), for fable to apply.

# Round 3 fixes (all accepted)

Sources: astra's check (in its answer, saved in `drafts/astra-check.md`), argon's `drafts/argon-check.md`. Line refs are to design.md as fable wrote it.

1. **Accepted dissent into the verdict** (fable dissent, astra 5). `unresponsive` restarts only when no `round:` step is inside its deadline; re-read `agent/status` right before the kill. Delete the dissent line; the rule is now in §4.
2. **`left` only for non-running entries** (astra 4). Running entries are judged by health (`unresponsive`, `overdue`, `stalled`, `parked`, `ok`).
3. **Kill that outlasts the request** (astra 2, argon 1). `kill --if-since` gets 30 s (kernel waits 5 s, 20 s for a nested kernel, plus cleanup). Before the kill, watch writes `pending: {"do":"restart","since":<old since>,"at"}` into its state; a later pass that finds the entry stopped with `by: kill` and the same old `since` in `pending` runs the start (or counts toward `gave_up`), then clears `pending`.
4. **Conditional start** (astra 3). `kernel start --if-since <since> <id>`, symmetric with kill: starts only if the entry is still stopped with that `since` (so a proc someone put to sleep or restarted meanwhile is left alone). Watch always uses it.
5. **`gave_up` latch** (astra 6, decided by precedent). Like systemd `StartLimitBurst` (stays failed until `reset-failed`/manual start) and supervisord `FATAL`: latched until anyone starts the proc (its `since` changes) or the state entry is removed. Say so; no auto-resume when the window rolls.
6. **Notify that stays open** (astra 7). Attention `notify` ends when shown. Use the attention item that waits for an answer (an `ask`-style item; name it from facts-agent §3 / attention spec) with a fixed key `watch:<id>`; watch withdraws it on recovery; his answer marks the incident `acknowledged` and nothing more is sent for it.
7. **Fork staging** (astra 1, argon 5). `NEW.forking` is visible and startable. Fix: `exec --stopped` writes a marker file (e.g. `P/agent/forking`) that `agent.py` refuses to start with ("fork not finished"); `aos-fork` removes it just before `rename`. Staging id must fit the 64-char id cap (`kernexec.py`): refuse a NEW longer than 56.
8. **`--cwd` on the kernel call** (argon 4). `exec --stopped --like ID [--cwd DIR]`; keep `cwd` null when the parent's is null; refuse a cwd inside ID's instance.
9. **Media** (argon 3). Copy media referenced by copied history into `<child>/agent/media/` and rewrite `media[*].path`; with `--recap`, drop them.
10. **Recap that actually reaches the model** (astra 8, argon 2). eca refuses `history summarize`, and eca-llm prompts only from the round. FSM `--recap FILE`: `agentfork` writes history as one summary entry itself. eca: save `forked.recap` (the file's text); `eca-llm` prepends it on the first fresh turn (no session id yet) and clears it once a session id is saved. Mind the 500-char `recap.json` cap (`ecaclaudellm.py`): this is a separate field, not that file. Providers without this path refuse.
11. **Notice through one helper** (argon 6). The effective system text (system + fork notice) comes from one helper used by `run_round`, compact and `eca open`, so `system.json` sha checks stay consistent.
12. **`round:` phases** (argon 7). Phases only `llm`, `tool <name>`, `hook <name>`. Compaction keeps the existing `compacting: … gives up at <t>` line; `overdue` also reads that time.
13. **Timers in the child** (argon 8). Copy definitions only: drop one-shots, clear `last`/`cannot_call`, set each periodic `next` to the first time after the child's start (`timerclock.py` needs `next`).

Keep design.md at most about 9 KB: tighten wording elsewhere rather than grow. Same section structure. Update §6 build order only if a fix changes it.
