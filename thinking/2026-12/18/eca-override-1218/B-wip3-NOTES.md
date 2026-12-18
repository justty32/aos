Stage B (eca-override-1218), worker b: work in progress, saved 2026-12-18 ~16:00 for the commander who resumes it.
Rebased at 15:41 onto base2 (HEAD 25acec573 + stage A + stage D + stage C).

# Where things are, and how to apply

- `b/base2/` = `git archive HEAD` (25acec573) + stage/A + stage/D + stage/C files laid over in that order. Pristine
  (the pycache a byte-for-byte run left in it was removed; that check now sets PYTHONDONTWRITEBYTECODE).
- `b/work/` = base2 + stage B. The old pre-rebase copy is `b/work1/` (on `b/base/`, with `b/WIP.patch`): superseded.
- **Apply (latest):** on a tree that equals base2, from the repo root: `patch -p1 < b/WIP3.patch` (37 files,
  `b/WIP3.files`, made by `b/mkpatch3.sh`, checked to give exactly b/work). WIP2.* are left as the commander froze
  them. Older text below: `patch -p1 < b/WIP2.patch`. `b/mkpatch.sh` regenerates
  `WIP2.patch` (`diff -ruN -x __pycache__`, a/ b/ prefixes) and `WIP2.files` (`M|A|D path`, 36 files) and checks that
  the patch applied to a copy of base2 gives exactly b/work. **The repo tree was never edited by b.**
- Rebase: 1 conflict (eca-llm, two hunks next to D's guard code: header comment and the sid/plan block), merged by
  hand keeping all of D's guard lines; every other file applied clean (ecaa2a.py, index.md, main.md with offsets).
- Tests: `b/run-all.sh` (u1, py_compile, fresh build from b/work into b/home, own root b/root, t1..t5, down, then
  `b/cmp/cmp-others.sh`). D's suite copy: `b/dcopy/run-all.sh` (build installs b/work; `dcopy/repo` -> `../work`;
  t0 checks b/work). Real pass: `b/r1-haiku.sh` (`b/r1-haiku.out`). Results under "Tests".

# The design as built

## Switch when it does not match (eca's version of wca's rule)

- Module `proto9/lib/agent/eca/ecamatch.py` (new, 225 lines), CLI-independent. One table `CLIS = {'claude':
  {'system': False}}` says which CLIs use it; stage C adds `'agy': {'system': True}` and calls it from the agy branch
  of eca-llm. The CLI-specific part ("start a new conversation") stays in eca-llm: `sid = ''`.
- Record `X/eca/given.json`: `{"cli", "session", "state": "pending"|"answered", "fp": [one per history entry given],
  "sys", "owed": null|why, "at"}`. Written whole (tmp + rename).
  - pending: just before the CLI runs (off screen), or right after the words went into the inbox (screen; the new
    `put` callback of `ecaa2arun.run`). fp = the request's whole history (the round's own sentences included).
  - answered: after the answer, fp + the fingerprint of `{"role": "assistant", "text": <reply text>}`, which is
    exactly what agentround writes (it adds `ids`, which is not fingerprinted). Off screen it is written after the
    picture-denied check, so a call that fails never records an answer the agent does not keep.
  - restore: the CLI could not be started (OSError): the old record is put back.
- Fingerprint (`norm`): role, text, a user's from, pictures as [path, name], an assistant's calls [name, args], a
  tool result's id. The time-limit reminder (`agenttimeout.CUT_NOTE`, put in front of the first sentence in what is
  SENT only) is stripped by a regex, otherwise every cut-off round would switch the next round.
- Match (a round): the record is of this cli and this session (else: adopted, no switch: no record yet = every live
  agent at the first run, or a /clear in the screen changed the session), its fp is a prefix of the history's, and
  what follows is user entries only. Those that are not this round's own sentences (`own_index`, matched from the end by
  text+from) are sent along before the round's words under one line `(aos: entries added to this agent's history that
  you have not seen yet:)` = the user's `history append` case: I chose "send along", not "switch".
- Mismatch: the prefix breaks (history rm, set, summarize = generic compact, ctl cancel of words that reached the CLI:
  the pending fp still holds them) or a non-user entry follows (an assistant entry appended by hand), or `owed` is set,
  or (only where `CLIS[cli]['system']`) the system fp changed. Not a mismatch: a failed / timed-out call whose round
  runs again (the pending fp is still a prefix; the CLI may see the words twice), flags, model, tool list, what a
  person did in the screen, the CLI's own compaction.
- Why no false switch: every entry the agent keeps after a normal round is byte-for-byte what was fingerprinted (the
  sentences as taken, the reply text as returned); the only place aos sends something other than what it keeps is the
  cut note, which is stripped; adopt-on-no-record covers the first run of the new code.
- Switch (off screen): eca-llm sets `sid = ''` (turn_argv then gives `--session-id <new>`, session.json written before
  the turn as today), the prompt = paste + the round's words, one line in X/log: `the conversation <old> no longer
  matches this agent's history (<why>): a new one, <new>, replaced it, with the history pasted`. claude's recap
  (`CL.owed`) is not added when a paste is (the paste supersedes it); `CL.lost/recap` otherwise unchanged.
- No session yet (first conversation) and the history has entries beyond the round: the paste too (no log line).
  A fresh agent's first round has nothing to paste: unchanged.
- Paste layout: `(aos: this is a new conversation for this agent (the previous one no longer matched its history:
  <why>). Below is the agent's whole history, oldest first, then this round's words. Take it as what was said
  before.)`, then one block per entry `[user from X]` / `[user]` / `[assistant]` / `[tool result <id> <name>]`, a line of
  picture marks `[image png a.png] /path`, the text; then `(aos: end of the history; this round follows)`, then the
  round's words exactly as today (ecamedia.prompt_of, picture lines included). Bound `PASTE_MAX = 200000` characters:
  whole oldest entries cut first with a line `(aos: the N oldest entries were left out ...)`; one entry alone over it
  keeps its tail. **Decision for the user: the number.**
- Not a round (the generic compact's summary call: history = seg + ask): compared on the part both have; matching →
  as today on the conversation, record not moved (the next round mismatches because the summary replaced the front →
  one switch, seeded with the summary + kept entries). Mismatching → switched like a round (record = seg).
- claude's compact item (`/compact`): eca-llm does not touch the record; after the agent replaced its history
  (agentcompact.compact1, only when `cli`), `ecamatch.rebase` writes the record = the new history on the current
  session, owed cleared. If a mismatch exists when `/compact` is asked, eca-llm instead switches and asks for the summary
  in the new conversation (comp turned off for that call; the reply text is the summary either way).
- Screen open: no new conversation can start there: a mismatch sets `owed` (one log line, once) and the round goes in
  as today; owed survives rounds in the screen and adopts; the first start off screen switches. `eca open` while owed
  opens the conversation as it is (nothing changed there).

## Escape (interrupt the screen's turn)

- run_capture ends eca-llm with SIGKILL (aoskill.killtree → stop_kill on the process group): eca-llm cannot act. So the
  AGENT does it: agentround, right after run_capture, on `ctl cancel` (not when stopping: the screen closes at stop) and
  on the time limit, calls `screen_interrupt` (agentscreen.py) → `ecaa2aesc.interrupt(X)` (new, 61 lines).
- eca-llm's waiting mark `X/eca/a2a/waiting` now holds `{"ids": [receipt ids]}` (ecaa2arun). interrupt(): no mark →
  nothing. Our receipt (prompt line with our ack) seen and no stop line after it, the busy mark there and the screen
  open → exactly one `tmux -L <name> send-keys -t <name> Escape`. Receipt not seen (queued behind another turn) → no
  Escape, a log line "the CLI may still answer them" (the switch is owed anyway: pending fp). The waiting mark is
  removed in every case.
- `Interrupt` added to eca-a2a's HOOK_EVENTS; eca-a2a-hook on Interrupt (after review finding 1: only when the busy mark's prompt_id is the Interrupt's) takes the busy mark off and emits `eca_stop`
  with `"hook": "Interrupt"` (a turn ended: mail_gate needs it). **Decision for the user: eca_stop on Interrupt**
  (alternative: only the busy mark).
- Known: the log lines of screen_interrupt go through agentbase.log (the agent's process log); the test root keeps none,
  so t2 does not check them.

# Tests

- **b suite, `b/run-all.out` (final code, run 16:01-16:04): 91 PASS, 0 FAIL.** u1-match 33 (26 + review F3,
  F4 x3, F6 x2, F7), py_compile 9, t1-offscreen 15 (incl. F8 x2), t2-screen 11 (incl. F5), t3-compact-auto 5,
  t4-screen2 14 (incl. F1 x3, A), t5-decl 2, cmp-others 2.
  - `u1-match.py`: rounds with from, pictures, failed call + going along, cut note, history through JSON, system change
    on claude, adopt (no record / another session), user append sent along, summary call, rebase; rm, set, summarize,
    assistant append, cancel, owed with the screen, owed switch, paste bound.
  - `t1-offscreen.sh`: same session across rounds/from/append/timed-out round; switch + paste + log line after rm, set,
    assistant append, ctl cancel of a running round; claude /compact then a round keeps the session.
  - `t2-screen.sh`: fake screen claude (inbox socket + key log): ctl cancel of a running screen turn = exactly one ESC;
    marks gone; owed; no 2nd Escape; close → first round off screen switches, cancelled words not pasted.
  - `t3-compact-auto.sh`: compact item off, compact_auto: 14 rounds → 3 summary calls; a switch after each compact.
  - `t4-screen2.sh` (new): a person's Escape on our turn ends the round at once (rc≠0, reason, < 20 s; marks gone);
    words queued behind a person's turn (fake key "p" = a person's 10 s turn) time out with NO Escape; a timed-out
    round whose turn runs gets exactly one Escape, sent during the turn; busy mark gone.
  - `t5-decl.sh` (new): `aos decl --check` on m1 (eca) and s1: nothing mismatches.
  - `cmp/cmp-others.sh` (new): codex and pi byte-for-byte against base2's eca-llm (fake CLIs, AOS_AGENT_SELF set, three
    requests incl. one after a history rm): argv, stdin, stdout, exit code and files in the root identical
    (normalized: tmp dir, install path, random uuid).
- **Copy of D's suite, `b/dcopy/run-all.out` (final code, run 16:01-16:04): 277 PASS, 0 FAIL** (D's own was 275 PASS: the difference is t0-static's size
  check, which there walked every `.md` the repo's `git diff` showed and here only b/work's changed ones).
- **Real pass, `b/r1-haiku.out` (15:57, on the WIP2 code; NOT rerun after the 16:00 fixes 5, 8, A): 4 PASS, 0 FAIL** (Claude Code `--model haiku`, CLAUDE_CONFIG_DIR unset, off screen,
  own root b/rroot, shut down): 3 plain rounds same session id (no false switch); taught PELICAN-73, `history rm 7-`,
  asked → "NONE", session id changed, log line. Screen/Escape real check NOT done.

# Checklist

- [x] Rebase onto base2 (above).
- [x] Gap: a person's Escape on our turn. eca-a2a-hook on Interrupt writes an `interrupt` line (only while a round
  waits: ecaa2a.wanted) and emits eca_stop; ecaa2arun's wait ends on it with rc 1 "the turn that took the words in was
  stopped in the eca screen (Escape) before it finished; no answer (what it did before stays done)" — only if our words
  were not yet answered; if they were (a later person's turn stopped), the round keeps its answer. ecaa2aesc.our_turn
  counts an interrupt line as an end. **Decision for the user** below.
- [x] Tests: Escape withheld when queued; timed-out screen round; codex/pi byte-for-byte; `aos decl --check`.
- [ ] Tests not written: agent stop + start between rounds end to end (unit only); a picture round end to end;
  `--fresh` end to end (u1 covers `on()`); a2a round then ctl retry.
- [x] Specs (en + zh, `--same-as` ok both ways, all ≤ 8 KB): eca/match.md (new); eca/impl.md ("The record of what
  was given", "The stop key"); claude/compact.md ("Without the compact item": the next round switches; the compact
  item: the record re-based, and a mismatch before compacting = summary in a new conversation); claude/session.md
  (paste instead of recap, never both); eca-a2a/interrupt.md (new branch page: "A cancelled round stops its turn",
  "A person stops the turn"), events.md (fourth line `interrupt`), readme.md (row, file list); claude/hook.md
  (eca_stop hook can be Interrupt); eca/timeout.md (one sentence + link).
- [x] Handbook eca.md: new section "history follows" (name is mine: decision). Handbook agent.md: no line was
  false; one "Mind:" line added under `## history` (on an eca on Claude Code the next round starts a new conversation
  with the history pasted; link to match.md). 7.9 KB.
- [x] READMEs: lib/agent/eca (ecamatch.py), eca-a2a (hook Interrupt, ecaa2arun put, ecaa2aesc.py, waiting ids).
  [ ] claude/README not touched (agentcompact's rebase call is in compact; nothing claude-side changed).
- [ ] Re-read the whole WIP2.patch once more (not done after the rebase).
- [ ] Real screen/Escape pass with haiku (pane shows Interrupted; close → paste).

# Open review findings (stage/B-wip1-REVIEW.md)

Fixed (each with its test):
- **1 (must-fix) fixed**: UserPromptSubmit keeps its `prompt_id` in X/eca/busy (`{"at", "prompt"}`, ecaa2a.mark_busy,
  busy_prompt); Interrupt takes the mark off, and emits eca_stop, only when its `prompt_id` equals the mark's; without a
  prompt_id on either side the mark is left alone. real-facts/facts.md shows `prompt_id` in UserPromptSubmit (line 67,
  -p mode) and in Interrupt (§a). **Open:** that the two ids are EQUAL for the same turn is not checked on the real CLI
  (the fake does it). Test: t4-screen2 "F1: ..." (the fake now starts a queued message's turn, UserPromptSubmit,
  just before Interrupt, as in facts §c): the mark kept for that turn, taken off by the Escape that ends it.
- **2 (must-fix) fixed**: the hook writes an `interrupt` row while a round waits; ecaa2aesc.our_turn counts it, and a
  later prompt row with another ack, as the end of our turn; the waiting round ends on the interrupt row. Note: a
  person's own prompt writes no row (no ack), so a person typing after our turn ended by an Escape is covered only
  through the interrupt row. Tests: t4-screen2 "a person's Escape ...", "F1: Escape with a message queued ...".
- **3 fixed**: MT.pending now right after turn_argv, before write_session (u1 "F3", a source-order check).
- **4 fixed**: pending keeps `owed = why` on a switch; answered clears it; a retry on that id switches again with the
  paste (u1 "F4: ..." x3). Side effect: a switch round that times out after the CLI answered switches once more.
- **6 fixed**: owed is read only when the record is for the same session (u1 "F6: ..." x2): a /clear in the screen
  drops an owed switch (the spec's "a person switching is left alone"; the user may decide otherwise).
- **7 fixed**: agentcompact rebases with `h[:1]` (u1 "F7").
- **9 partly**: eca_stop on Interrupt only for the marked turn (with 1); hook.md table updated. Still a decision:
  a person's Esc on their own turn now tells mail_gate the agent is free (base held the mail).
- **14 fixed** (16:00): hook.md updated, eca-a2a/interrupt.md exists, agentscreen cites it; match.md (en + zh) now
  says the compact summary call is compared too and can itself switch, and that a call the CLI took no turn on gave
  it nothing. `--same-as` ok both ways.
- **8 fixed** (16:00): eca-llm, claude off screen: on a failure with no result JSON or `num_turns` 0, and not a switch
  round, MT.restore puts the record back (a switch round keeps its pending record with the reason owed, finding 4).
  Test: t1-offscreen "F8: ..." x2 (fake mode `startfail`: exit 1, no JSON; then ctl cancel; then a round: same
  session, only its words).
- **5 fixed** (16:00), the first option: into_screen puts the hand-appended user entries in first, as one message
  (`MT.EXTRA` + the rendered entries), before the round's words; the record counts them as given, now truly. Test:
  t2-screen "F5: ..." (fake logs every inbox message to fake-inbox.log; the entry's message comes before the
  round's).

Second review (stage/B-wip2-REVIEW.md, letters):
- **A (must-fix) fixed** (16:01): the hook puts `prompt_id` on `prompt` and `interrupt` rows; ecaa2arun.answer fails
  the round on an interrupt only when its prompt_id is one of the prompt_ids of our acked prompt rows (an interrupt
  without one is ignored there: the round then waits for the limit, as before); ecaa2aesc.our_turn ends ours on an
  interrupt only with our prompt_id, and on any later prompt row. Test: t4-screen2 "A: ..." (person's turn via key
  "p", our round queued behind it, Escape: the fake runs our UserPromptSubmit, then the person's Interrupt: our round
  answered). Spec: interrupt.md (en + zh) says which stopped turn counts.
- **B (nit) open**: a switch round killed between MT.pending and write_session forgets the mismatch (plan could accept
  a pending record of another session with an owed reason).
- **C (should-fix / decision) open**: into_screen after an Escape fails the round with the record left "pending" and
  the words counted as given; the agent's retry puts the same words in again. Choice for the user: an Escape drops the
  round's words, or resends them (as now).
- **D (nit) not an issue**: ecaa2a.wanted writes the `interrupt` row only while a round waits (same rule as `stop`).

Open (not fixed, first review):
- **10, 11, 12, 13** (nits): recap + record (CL.lost), screen path with sid '' and paste, `ext rm image` switches,
  screen_interrupt logs to the process log / a stale waiting mark at agent stop.
- The multi-sentence screen round (remaining queued envelopes of a cancelled round still answered, facts §c).

# Decisions for the user

- PASTE_MAX 200000 characters (cut whole oldest entries first).
- Hand-appended user entries: sent along (not a switch).
- Owed switch while the screen is open (built). Alternatives: type /clear into the pane and paste (loses what a person
  is doing there, races their typing); refuse the round until the screen is closed; start the screen on a new
  conversation at `eca open` while owed.
- eca_stop also on Interrupt.
- A person's Escape on our turn: the waiting round ends at once as a FAILED llm call (its words stay in history and go
  again with the next message, like any failed call). Alternative: treat it as `ctl cancel` (drop the round's words).
  The test drops them with `ctl cancel` before going on.
- Names: record file `X/eca/given.json`; spec pages `eca/match.md`, `eca/eca-a2a/interrupt.md`; event-file line
  `interrupt`; handbook section "history follows".
- Claude Code NOT carrying claude: a changed system has no effect on a resumed conversation today (not switched,
  CLIS['claude']['system'] False). Options: pass the snapshot flag also without claude, or switch on a system change.

# Learned about the code (for the next worker)

- The agent adds the round's sentences to history BEFORE the call (take); the request's history = all of it; the
  answer entry is `{"role":"assistant","text":reply.text,"ids":[...]}` (agentround.run_round). eca replies have no calls.
- ctl cancel of a running round removes everything the round added (finish, `r['added']`); of a stalled one,
  drop_group / drop_one (agentctl). Stalled sentences go along with the next round (`self.stalled`).
- agenttimeout.cut_note changes only the SENT copy of the first sentence (history and round) — strip it when comparing.
- run_capture: cancel/timeout → killtree (SIGKILL to the group and below); nothing in eca-llm's finally runs, so its
  marks (waiting) stay: the agent must clean up.
- compact1 sends only `seg` (h[:end]) + the ask, without "round"; ecamedia.round_items then takes the trailing user
  entries + the ask as "this round".
- agentbase.log goes to the agent's process log, not X/log; eca-llm's lines go to X/log via aoslog.append_log only when
  X/log exists (tests touch it).
- All mixins are always in Agent (agent.py CORE + PLUGGED), so agentround may call eca methods guarded by ext_here('eca').

# Notes for stage C (agy) and D

- C: add `'agy': {'system': True}` to ecamatch.CLIS; in eca-llm's agy branch call MT.plan / MT.prompt / MT.pending /
  MT.answered around `ecaagy.turn` (new conversation = sid ''; session/new). Check first that agy's system text is
  stable between rounds (else every round switches).
- D (guard hooks off screen): nothing here depends on it.

# End check (16:04)

All roots down (b/root, b/dcopy/root, b/rroot via aos-shutdown), no tmux socket left in b/tmux, b/dcopy/tmux,
b/acopy/tmux; `b/sock/` holds only stale socket files of ended fake CLIs. `pgrep -u $USER -af $HOME/aos/`
(`b/pgrep-end.txt`): no process of b's; against the start, every live-tree kernel/.exec/timerproc/p9ft line is still
there; the only differences are the live llm-proxy's own transient eca-llm/claude/aos-mcp turns and one live
`aos req agent ask` that ended meanwhile.
Note: the spec/README lines for finding A (interrupt.md en + zh, eca-a2a README) were written while the 16:01 runs were
going; the D copy's `--same-as` check may have read them half-way, so it was run again by hand after: ok both ways.
