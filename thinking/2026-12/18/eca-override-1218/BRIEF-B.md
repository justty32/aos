Task brief for worker "b" (stage B of eca-override-1218): keep an eca's CLI conversation aligned with aos history after history edits and cancels.

# Stage B — history and cancel stay aligned with the CLI (items 2+5), Claude Code only

Repo /home/guanyu/repo/aos, branch main. FIRST read ~/aos/scratch/eca-override-1218/RULES.md and obey all of it. Your worker
name / scratch folder: `b` (~/aos/scratch/eca-override-1218/b/). Stage A (the claude extension is on by default for an eca
on Claude Code; one shared predicate; the adapter is told its mode by hidden flags) is already in the working tree,
UNCOMMITTED: `git diff` shows it; build on it, do not undo it. Its summary is in the section "What stage A left" at the
end of this file. Other lines edit unrelated files in the same working tree (proto9/lib/llm/**, proto9/lib/proc/hook/,
proto9/spec*/llm/kernel/): never touch or list those; your test copy = `git archive HEAD` + ONLY the files of stages A
and B copied over (the list is at the end).

## The user's principle (his words)
「你知道golang的interface吧，我們用了某個函數，他的實現是不一定的。子類的實現會覆蓋掉父類」 — a request is an interface;
a more specific kind of proc (an eca on a given CLI) implements it its own way by default. Here: `agent history rm|set|
summarize` and `agent ctl cancel` mean the same on every agent ("takes effect from its next model call", "as if this
round never happened"), so on an eca they must also hold for what the CLI remembers.

## Scope
ONLY ecas whose CLI is Claude Code (`eca-llm claude`), carrying claude or not. codex and pi: untouched, their paths must
behave exactly as at HEAD (the user: 「codex, pi先別動」). agy: a later stage (C) will switch the same mechanism on for
agy — so build the mechanism CLI-independent (a module of its own, the CLI-specific part = "how to start a new
conversation") and enable it for claude only, by one table/constant stage C can extend.

## The problem today
eca-llm hands the CLI only this round's sentences on a resumed conversation (the CLI remembers the rest). When the agent's
history is changed behind it — `agent history rm`, `set`, `summarize` (also the generic compact, which is a summarize),
an appended assistant entry, `agent ctl cancel` dropping a round whose words had already reached the CLI — the CLI still
remembers the old content: the change has no effect on an eca. The spec contradicts itself: proto9/spec/agent/eca/
readme.md ("Every agent rule applies to eca without any change in meaning") vs eca/main.md ("Same conversation": "how
the adapter matches history are up to the implementation"; nothing says the CLI must follow a history change).
And: when a round was put into the OPEN screen through eca-a2a (eca-a2a/ecaa2arun.py run/answer) and is then cancelled
(`ctl cancel`) or its llm call hits the time limit, eca-llm is killed but the CLI in the pane keeps working on it.

## What to build

### 1. Switch when it does not match (follow wca)
wca has exactly this rule: proto9/spec/agent/wca/main-session.md "Switch when it does not match", "Four reasons to
switch", "Paste everything"; code proto9/lib/agent/wca/wcllmsession.py (a record of fingerprints of what was sent and
answered; `fits()`; state pending/answered). Give eca the same rule, in eca's words, reusing wca's heading titles where the
rule is the same (do not invent new terms when wca has one):
- The adapter keeps a record in the instance (a file under X/eca/; you name it — list the name) of the aos history as the
  CLI conversation was given it: once before sending, once after the answer.
- On each round off screen it compares the request's history with the record. Match → as today: only the new sentences go
  to the resumed conversation. No match → a NEW conversation (new session id recorded in X/eca/session.json), the whole
  history pasted once before this round's own words, one English line in X/log saying why (what did not match) and which
  conversation replaced which, and the new conversation is the one used from then on (the screen included).
- What counts as "does not match" on an eca (write these as the eca rule; they differ from wca where the CLI differs):
  * the history the CLI was given is no longer the front of the agent's history: `history rm`, `set`, `summarize`
    (the generic compact included), an assistant entry appended by hand;
  * `ctl cancel` dropped a round (or one sentence of it) whose words had reached the CLI;
  * NOT a mismatch: a call that failed, timed out or was parked and whose round is run again with the same sentences
    (as today the same conversation goes on; "the CLI may see them twice" is already in the spec) — a new conversation
    costs the CLI everything it knows beyond the aos history (its tool results, files read), so it must happen only when
    aos history really changed. Say this cost in the spec as the reason;
  * NOT a mismatch: what a person did in the screen, the CLI's own compaction, a person switching the conversation in
    the screen ("Three things left alone" in eca/main.md; "A person switches the conversation in the screen" in
    claude/session.md): the record is about aos history, not about what the CLI holds;
  * NOT a mismatch: a changed tool list; a changed system on Claude Code carrying claude (it already gets
    `--system-prompt-snapshot off`). For an eca on Claude Code NOT carrying claude a changed system today silently has no
    effect on a resumed conversation: say in your report what you found, do not build a switch for it unless it is
    trivially the same code path (stage C needs "system changed → switch" for agy; leave the hook for it: a per-CLI
    flag "a changed system needs a new conversation").
  * user entries added to the history by hand (`history append`) that the CLI never got: decide between "they go along
    as new sentences before this round's" (wca sends everything after the recorded part) and "switch"; prefer sending
    them along; say which you built.
- The claude compact item (`agent compact` = the CLI's own /compact; claude/compact.md): after it the agent replaces its
  history by the CLI's summary — this must NOT cause a switch (the CLI compacted the same conversation): the record is
  re-based. Test it.
- The generic compact on an eca on Claude Code (compact item taken off with `X eca claude ext rm compact`, or claude taken
  off): it is a summarize, so the next round starts a new conversation seeded with the summary and the kept entries.
  claude/compact.md "Without the compact item" says "This does not shorten the CLI's conversation": no longer true —
  fix the text. Check compact_auto (proto9/lib/agent/compact/compact_auto) on such an eca: after the compact the next
  round's usage ctx is small, so it does not call compact every round (test with a fake claude that reports usage with
  iterations growing with the resumed conversation's size and small on a new one).
- `eca-llm claude --fresh`: every round is a new conversation already; nothing to match, no record needed; unchanged.
- HARD REQUIREMENT — no false switch: in normal operation (many rounds; a round of several sentences; sentences with
  "from"; pictures; a failed call then `ctl retry`; a stalled round going along with the next; a round answered through
  the open screen by eca-a2a then rounds off screen; an agent stop + start from the instance between rounds; the claude
  /compact then rounds; an llm line change of flags only) the session id must stay the same. Look at exactly what the
  agent writes into its history for an answer (agentround.py) before choosing what to fingerprint; "when unsure, switch"
  from wca applies only to real doubt, not to every round. An existing live agent has no record when the new code first
  runs: no record + an existing conversation = it matches (adopt the current history as given), not a switch.
- The paste: system still goes by flag, tools by aos-mcp; the paste is the history (every entry: role, from, text;
  pictures as their marks; tool entries if any) then this round's own words as today (pictures of this round as today).
  Layout is yours (look at wcllmtext.paste and ecaclaudellm.recap; one clear English header line saying this is a new
  conversation and the entries are the agent's history). An upper bound on the paste is the implementation's: choose one,
  cut from the FRONT with a line saying how much was cut, and list the number in "Decisions for the user".
- claude's "lost conversation" recap (claude/session.md "A new conversation when it cannot be continued";
  ecaclaudellm.lost/recap/owed) stays as it is unless sharing the new paste code makes it simpler without changing
  what the spec says; say what you did.
- While the SCREEN IS OPEN no new conversation can be started in it (the CLI in the pane is on its conversation; a
  round's words go into its inbox by eca-a2a): build the conservative rule — the round goes in as today, the switch is
  OWED and happens at the first CLI start off screen after the screen is closed (the record keeps "owed" through rounds
  answered in the screen); `eca open` while a switch is owed opens the conversation as it is. Put the alternatives
  (type /clear into the pane and paste; refuse the round until the screen is closed; start the screen on a new
  conversation at `eca open`) under "Decisions for the user" with their consequences.

### 2. Interrupt the screen's CLI when its round is cancelled or timed out
When a round whose words were put into the open screen (eca-a2a) ends by `ctl cancel`, by the llm time limit
(proto9/spec/agent/eca/timeout.md, agenttimeout.py) or by the agent stopping mid-call?(no: at stop the screen is closed
anyway — check as-eca.md "When eca is stopped"), the CLI in the pane must stop working on it: interrupt it (one Escape
sent to the pane with tmux send-keys, ONLY while a turn of ours is running there). Real-CLI facts on what Escape does,
which hooks fire on an interrupt (the busy mark X/eca/busy is cleared only by Stop/StopFailure/SessionStart hooks —
ecaa2a.mark_busy says "A turn ended by an Esc runs no hook: the mark stays"), and why never two Escapes / never Ctrl-C:
~/aos/scratch/eca-override-1218/real-facts/facts.md (Part 1 item 6) and ~/aos/scratch/eca-override-1218/research-c/facts.md
(question 6). Established on the real Claude Code 2.1.352 (facts.md Part 1 item 6): one Escape while a turn runs stops the turn
("Interrupted", its Bash child is killed) and fires ONLY a hook event named `Interrupt` (source user, reason stop) — no
Stop, no StopFailure, so today the busy mark stays (add `Interrupt` to the events eca-a2a-hook handles so the mark is
taken off; check the hook input keys in the facts file); one Escape at an idle prompt does nothing visible and keeps a
typed draft; an inbox envelope delivered while ANOTHER turn runs waits in the queue and, after an Escape, starts a new
turn right away — so an Escape must be sent only when OUR words were taken in (the receipt from UserPromptSubmit was
seen) and that turn is still running; when our words are still queued behind a person's turn do not send it (it would
stop the person's turn and start ours): leave them, say so in the spec ("the CLI may still answer them"), the switch is
owed. `kill -INT` makes the CLI exit: never use a signal. `/clear` gives SessionStart with a new session_id, source
"clear". Hooks from --settings are ADDED to the user's/project's hooks. A first start in a new folder shows a
trust-folder dialog (cursor on "No, exit").
Decide who sends it (the agent, which knows the call was cancelled/timed out and has agentscreen.tmux; or
eca-llm on the signal that ends it — look at how aoslib.run_capture ends the child and its process group) so that it is
sent exactly once, only when the words were really put in and not yet answered (the mark X/eca/a2a/waiting, the
receipts), never when a person's own turn is running without ours, and so that the busy mark and the waiting mark do not
stay behind wrongly. A cancelled round that had reached the CLI then counts as a mismatch (owed switch, rule above).
Spec it in eca-a2a (main.md is 7.7 KB: put it in a branch page or details and keep every page ≤ 8 KB).

### 3. Spec, docs
- Resolve the conflict: eca/main.md "Same conversation" gets the matching rule (or a new branch page cited from main and
  index.md — eca/main.md is 4.5 KB, there is room; branch page names are yours, list them); eca/readme.md stays true
  because of it. Cross-cite wca rather than repeating it where the rule is identical. Update claude/compact.md,
  claude/session.md, eca-a2a pages, eca/impl.md (the implementation's choices: the record file, the fingerprint, the
  paste layout and bound), eca/index.md. Mirror everything in proto9/spec-zh; `--same-as` must print ok.
- proto9/install/handbook/eca.md and agent.md (what happens to an eca after history rm/set/summarize/cancel),
  lib READMEs (eca/README.md, eca-a2a/README.md, claude/README.md), file-head comments.
- Code limits: every program file ≤ 300 lines (eca-llm is near it: new logic goes in a module of its own).

## Verification
Fake-CLI regression scripts in your scratch (kept for the reviewer; PASS/FAIL per check): every bullet of "does not
match", every bullet of "NOT a mismatch", the no-false-switch list, the paste content (the fake claude records stdin:
after `history rm 2` the removed entry is not in the paste and the session id changed; after `ctl cancel` of a running
round the cancelled words are not in the paste), the owed switch across an open screen (fake claude in a tmux pane of
your own server; you may need a fake that implements the inbox socket + hooks as ecaa2arun expects — look at how
stage A's tests and ~/aos/scratch/review-ecacompact-1218 did the screen), the Escape (the fake pane program logs the
keys it receives: exactly one ESC, and none when no turn of ours runs), compact_auto not looping, `aos decl --check`
still clean, py_compile of every touched Python file.
Then ONE real pass (rule 5: real Claude Code, `--model haiku`, tiny prompts, scratch tree): rounds 1-2 teach it a word,
`agent history rm` of that entry (or `history set`), round 3 asks for the word → it must not know it, and the session
id changed; a real `ctl cancel` mid-round off screen then a round; a real screen (tmux) round put in by eca-a2a,
cancelled → the pane shows the interrupt, then close the screen and run a round → new conversation with the paste.
Report those under "Real-CLI findings".

## Report (final message; the commander reads only that)
Verdict line; `M|A|D <repo-relative path>` for every file YOU changed in this stage (mark files also changed by stage A);
the rule as built (what is fingerprinted, the record file and its states, when a switch happens, the paste layout and
bound, who sends Escape and when); each check with PASS/FAIL and the script path; real-CLI findings; what the window
must do on the live tree after reinstall (e.g. first run adopts the current history; open screens); "Decisions for the
user" with alternatives; names introduced; notes for stage C (agy: what it has to add to switch the mechanism on, and
"system changed → switch") and stage D (guard hooks for rounds off screen).

## What stage A left
Stage A files (uncommitted in the tree; exact list in ~/aos/scratch/eca-override-1218/stage/A.files — your test copy
overlays these plus your own): see that file. Stage A's regression scripts (fake CLIs; rerun a COPY of them at the end:
they must still pass): ~/aos/scratch/eca-override-1218/a/ (run-all.sh, t0..t5, lib.sh, env.sh, setup.sh, bin/claude ...).
- The predicate "this eca carries claude" is `claude_on()` (proto9/lib/agent/eca/agentclaude.py, ClaudeLineMixin, which
  agentext.ExtMixin inherits): declared eca AND claude in the eca-level list, where the list = what is listed + a
  computed default (the llm as run now is eca-llm claude and claude is not in "ext-deleted"). `llm_seen()` there is
  THE way to ask which llm line the agent runs now (`$AOS_…` words replaced; as set when they cannot be); eca_cli /
  eca_a2a use it. Never read the registers or the raw line yourself to decide.
- The agent tells eca-llm its mode by eca-llm's own hidden flags right after the CLI's name
  (agentclaude.llm_run_argv, under self.cv; parsed by ecalib.AGENT_FLAGS / own_opts; ecalib.agent_free drops any such
  word a person wrote into the llm line by hand): `--claude-carried`, `--cli-compact` (only for `agent compact`'s call
  when the CLI's own /compact is to be used), and the older `--a2a-unlisted`. eca-llm reads no register to decide and
  ignores the flags without AOS_AGENT_SELF. If the adapter must learn something new from the agent, use the same way
  (and agent_free) and list the flag.
- The "compact without claude" path of 92821ca4f is gone; `agent compact --who` (hidden, only as the sole word; prints
  cli | none | agent) is what compact_auto asks.
- Usage code moved out of eca-llm into proto9/lib/agent/eca/ecallmusage.py. Line counts now: eca-llm ~230,
  agentext.py 262, ecaa2a.py 273, ecaclaude.py ~264, agenteca.py ~271, agentcalls.py ~254: new logic goes into new
  modules (see how agentclaude.py / ecallmusage.py were added and found; proto9/lib/base/aospath.py; how the install
  copies lib/).
- proto9/tool/blueprint (aos-blueprint read/build) replays ext add/rm including the default claude: if you add state
  under X/eca/ that a rebuilt instance needs, say so in your report (do not extend the blueprint tool unless trivial).
- A frozen copy of stage A's files is in ~/aos/scratch/eca-override-1218/stage/A/ (read-only for you). Stage A is
  reviewed; a last recheck of its review fixes runs while you work and may bring a few small edits into its files: if
  the commander tells you so, re-read those files before you go on.
