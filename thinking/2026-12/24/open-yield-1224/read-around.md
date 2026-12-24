Code and spec reading of the parts around the eca screen that a "give way when a person opens" design would use (repo at 626a9bb21; no trial run).

E = proto9/lib/agent/eca, A = proto9/lib/agent, S = proto9/spec/agent/eca. Bare file names are under E or E/eca-a2a, agent*.py also A. Unsourced behaviour is not verified.

## Surprises
- At boot a round that was running at shutdown does NOT run by itself; it waits for the next message (A/agentsave.py:112-118; only screen-blocked ones auto-rerun, E/agentscreen.py:68-82). The unread-mail summary is what starts rounds, and it carries the stopped round along (A/agentround.py:37-41).
- Such a waiting round shows `waiting:`, which aos-watch reports as `stalled` by letter (proc/watch/aos-watch:116, watchact.py:30,421-428), for procs in its policy. A cancelled or Escape-dropped round leaves no line: no alarm (agentround.py:253-259).
- `pause` is not kept over a restart (SAVED, agentsave.py:44; S spec agent/main/restart.md:43). `me afk/back` does not affect rounds (only a status line, agentcalls.py:158). aos-boot has only `--log` (proc/kernel/aos-boot usage).
- `/exit` in a screen during a put-in round = failed call, then automatic rerun off screen (ecaa2arun.py, `not screen_alive()` branch; agentscreen.py:126-149).

## 1. eca-a2a (into an OPEN screen)
- Only Claude Code: socket `CLAUDE_CODE_MESSAGING_SOCKET`, learned by the SessionStart hook; one JSON line per message, wrapped `<cross-session-message>` (S/eca-a2a/impl.md; ecaa2arun.py `deliver`). No typed keys; the only key sent is one Escape (ecascreen.py:146). codex/pi: no inbox (ecaopts.py:8; ecallmscreen.py:31). agy: no screen (agentecaopen.py:41).
- Default: on if the eca's ext list has eca-a2a (eca_ext.py:50-59). Template src/eca-claude/eca/meta.json lists it; `X ext add eca` alone does not (eca_ext.py:11-15).
- Fails when: not carried, `--no-a2a`, own `--settings` (ecaopts.py:74-81), no inbox yet / trust-folder question (ecallmscreen.py:49-51), slash message (:33), not taken in within 30 s of idle (ecaa2arun.py `answer`), screen gone. All block the call; round stops and reruns when the screen is gone.
- A fork recap is prepended (ecallmscreen.py:37-40). No usage record for put-in calls (S/eca-a2a/main.md).
- Answer matching: receipt id per message seen by UserPromptSubmit, its prompt_id; then `stop` lines' text joined until idle 1 s, including a person's turns in between (ecaa2arun.py `answer`). Askers get it as the llm reply.
- Person's Escape on that turn: round dropped like ctl cancel: history removed, askers get `cancelled`, never rerun (ecaa2aesc.stopped; agentround.py:165-168; S/eca-a2a/interrupt.md). Escape while our words are still queued: round goes on.
- Screen closed mid-answer: failed call, messages kept, rerun off screen (CLI may see them twice). `eca close` is refused while busy (agentscreen.py:25-28); `/exit` and killing tmux are not.
- ctl cancel / timeout of a put-in round: one Escape if our turn is running; nothing if still queued (ecaa2aesc.interrupt).

## 2. Starting screen and off-screen turn (ecaargv.py)
- Screen: `claude <flags> --allowedTools Read(media) --resume <sid>` (or `--session-id <sid>` if nothing saved) `--append-system-prompt … --mcp-config …` (:84-102); `codex [resume <sid>]` (:103-107; no id yet = a new thread the llm path does not know); `pi --no-approve --session-dir X/eca/pi-sessions --session-id <sid>` (:108-113). Settings file with hooks added (agentecaopen.py:75-84). tmux 200x50, own server (ecascreen.py:109-111).
- Off screen: `claude -p --input-format stream-json --output-format stream-json --verbose --replay-user-messages` (:10,46) or `--output-format json` (compact, slash, no root; ecallmturn.py:71); `codex exec resume <sid> … --json -o file -`; `pi -p … -- <text>`.
- Same session id/file: X/eca/session.json (ecalib.py:47-60); claude file <config>/projects/<cwd>/<sid>.jsonl (ecalib.py:84-88). /clear or /resume in screen moves the id (eca-a2a-hook:96-104).
- First prompt: screen_argv passes none. The CLIs accept one: `claude [options] [prompt]` (claude 2.1.357 --help), `codex resume [ID] [PROMPT]`, `pi … [messages...]` (their --help). Hooks seeing such a turn: not verified.
- Time to open: not measured.

## 3. Slots
- Off screen: CLI wrapped in `aos-eca-run` which holds `take` on its connection (ecallmslot.py:17-19). Kill = connection gone = slot returned (S/kernel/main.md "How long a slot is held"), or `orphan` until processes are gone.
- Screen: open takes its own slot AFTER the call has ended: `take --how screen --nowait`, or waits in line with --wait (agentecaopen via agentecaslot.py:78-100); pane adopts it (:102-126).
- So yes, a queued caller can get the freed slot first; a --nowait open is then refused (S/kernel/impl/main.md:112). No priorities or reserved slots (:95); limits can count by `how` (:51).
- Hand-over: `adopt <number> <key>` moves a held slot between connections (S/kernel/main.md "adopt"). Only used agent→pane. The turn's key lives in eca-run; X/eca/slot has no key (ecakslotfile.py:3). No turn→screen hand-over exists. `move_to` reorders waiting callers only.

## 4. Relay and who is calling
- `open -a`: sends `eca tty` (probe), `eca open [--wait S]`, then `eca tty rows cols TERM` (eca-attach:80-101). RELAY_ALL: every eca relayed.
- Works: typing, resize, Ctrl-] d, shut in. Not: over .in/.out (agentecatty.py:141-144), without a terminal (eca-attach:56-58), direct tmux attach to a shut-in one.
- `aos req X eca open` is the identical `eca open` request; `eca open -a` as a request gets exit 2 (agenteca.py:107-109). The agent gets no caller identity in the words. Only the peer pid is available (lib/base/req/aos_serve.py:20,177; used by mail/maildoor.py:181), unused for eca. `eca tty` with a terminal shows a terminal only after open, and any sock caller can send it.

## 5. Deadlines and staying CLI
- 10800 s per llm call, counted by the agent (agentround.py:153-160; S/impl/main.md:77); includes slot waiting. In a screen it covers only a put-in round (incl. time behind a person's turns); a person's own turns are unbounded.
- On limit: eca-llm killed, staying CLI ended, one Escape in screen; round kept with `cut`, resent with a reminder (agentround.py:169-174).
- Staying CLI (claude only, stream rounds; AOS_ECA_STAY=0 off): ended when background work is done, by `eca close`, by ctl cancel/timeout of a round that went into it (NOT by cancel with no round), with the agent, or one llm limit after the last reply (S/background.md "What ends it"). Holds its slot. open refuses (agentkept.py:190-208).

The rest: [read-around-2](read-around-2.md).
