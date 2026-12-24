Code and spec reading (repo HEAD 626a9bb21, no trial) of `eca open`, `ctl cancel|pause|retry` and one eca round today.

Paths: proto9/lib/agent/; E/ = eca/. Errors print with "error: " in front (agentbase.py:44).

## 1. `eca open`
Order (E/agenteca.py:91-161):
1. declared eca; has a proc; `-a` sent as a request -> rc 2 "open -a attaches only from a terminal: … nothing opened" (:108). llm not eca-llm -> no_cli (rc 1).
2. tmux session exists -> print attach line + name, rc 0 (:138).
3. open_line, under agent cv: CLI has no screen (agy); tmux unusable; CLI not on PATH.
4. kept_claim (E/agentkept.py:190): screen_claim, then "no CLI stays".
5. screen again, llm line again, eca-kernel slot (:155), then screen_make: guard vs own --settings; fork recap; hooks.json; write settings, session.json; tmux new-session; slot handover.

"A round runs outside the screen" = in memory only: `self.llm_call`, set by llm_begin / cleared by llm_end around the model call and compact's (E/agentecacall.py:21-52; agentround.py:155-162). Lock: agent cv + flag `screen_opening`; while set, every llm_begin waits (:28).

Texts (:81-88):
- "eca open: a round is running without the screen (since HH:MM:SS); open it when the round is done, or: eca open --wait [S] (waits for it, at most S s, 600 by default). Nothing opened: …" (or "a compact (its summary) is …").
- "eca open --wait: waited S s and the round is still running without the screen (since …; …); nothing opened. Wait longer: eca open --wait <seconds>"
- stays (E/agentkept.py:199-204): "eca open: a CLI stays since T, running: …; nothing opened. End it: eca close; or: eca open --wait [S] …"
- slot (E/agentecaslot.py:~95): "eca open: no eca slot for the screen (reason; held by …); nothing opened; eca open --wait [S] waits in its line"

--wait: one deadline for call, staying CLI and slot. cv.wait ≤0.5 s, woken at llm_end, so it claims before the next round's call: it waits for one call, not the queue (inference). Staying CLI: claim released, poll 0.2 s.
2nd simultaneous open: waits silently on `screen_opening` (even without --wait), then sees the screen -> rc 0. If the first is in a slot wait, the claim is held: the second blocks, and so do the agent's model calls.
`open -a`: request `eca tty`, then `eca open [--wait S]`, then attach (E/eca-attach:81-108). Ctrl-C on a waiting open: not verified.

## 2. ctl cancel / pause / retry
cancel (agentctl.py:114-121): sets the round's event and returns rc 0 at once, empty stdout; drops all stalled/parked/retry groups. Idle with none: rc 1 "nothing to cancel: the agent is not in a round, and no stopped round has messages waiting".
Kill: run_capture sees the event within ≤30 ms -> killtree(eca-llm) (../base/req/aos_caller.py:110-117; aos_kill.py:115-161): SIGSTOP then SIGKILL to eca-llm's process group and every ppid descendant. **No grace, no SIGINT/TERM** (eca close does HUP→TERM→KILL).
- keeper (own session, E/ecallmstream.py:35), aos-eca-run, CLI: die. CLI subagents are inside the CLI (not verified). Bash children: die while ppid-linked.
- setsid'ed job already re-parented to init: survives (by code; not verified).
- keeper left from an earlier round (not below this eca-llm): ended by llm_after -> kept_end (E/agentscreen.py:118-119).
- aos-mcp tool calls run under the agent; end as the socket closes (spec/agent/tools-call/main.md:57-59; not verified).
- eca kernel slot: returns when eca-run's connection closes.
- the killed turn's usage is not recorded.
- before_llm hook running: not killed by cancel (agenthook.py:73 watches only stopping); takes effect after it.
Round record (agentround.py:253-260): every history entry the round added is removed, its messages too (also ones that joined mid-turn); answers[id]=(1,'cancelled'); event `cancelled`. Not saved anywhere else.
**The inbox is kept** (--queue messages, untaken ones): the loop starts the next round at once (agentround.py:20-48), so open can be refused again.
Conversation id: claude keeps it (session.json written before the turn, E/ecallmturn.py:79-80); the CLI transcript keeps the half turn. Exceptions: codex/agy first turn (id written after, :40,:142) and a forked agent's first round (recap): id lost. History no longer matches the CLI's memory.

pause (agentctl.py:79,129-139): sets a flag; no signal at all. Acts only between steps: before each model call / agent-run tool (agentround.py:97-107); an eca turn is one step. Waits for status `paused`; `-t` -> rc 3 "pause timed out after …: … The pause request stays…". While pending, nothing joins the turn and no new round starts. Lost at restart.
retry (agentctl.py:83-100): stalled+parked -> retryq; runs after the current round, before the inbox. rc 1 "nothing to retry: no round has stopped or been parked". A cancelled round cannot be retried. Touches no CLI.

## 3. States
| state | open | cancel | pause |
|---|---|---|---|
|model thinking / tool in CLI / CLI subagents / background jobs, turn not answered|refused "round running"|kills tree, drops round|waits to end of turn|
|answered, CLI stays for jobs (status idle)|refused "a CLI stays"|rc 1 nothing to cancel; CLI left (spec/agent/eca/background.md)|paused at once; CLI left|
|waiting for eca-kernel slot (inside the call)|refused "round running"|kills waiter, drops round|waits for call|
|between calls: before_llm hook|**opens**; the call then types into the screen (a2a) or is blocked|drops after hook ends|stops after the hook and its call (no check in between, :130-160)|
|between calls: agent-run tool (non-eca llm only)|opens (no screen CLI for non-eca)|kills tool, drops|stops before next step|
|compacting, in summary call|refused "compact (its summary)"|does not stop compact; drops stopped rounds / held round|`paused` at once if no round, compact goes on (agent_state.py:113)|
|compacting, before its call|opens; compact's call then fails|same|same|
|clearing (ms; refused if a round is unfinished)|waits on claim, opens|nothing to cancel|paused|
|paused between steps|opens|drops held round, or nothing|-|
|parked / stalled (idle)|opens; groups stay|drops them|paused|

The rest: [read-round-2](read-round-2.md).
