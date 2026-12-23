Findings of line eca-bg-1223: why the eca guanyu/ops was unreachable on 2026-12-23, with file:line, evidence, what was reproduced, and what stays unproven.

# eca-bg-1223: findings

Times are Taipei (UTC+8). Code paths are under `proto9/`. The installed `lib/agent/eca` is identical to the repo's (`diff -rq`). Claude Code 2.1.356. X = the root of ops.

## 1. First failure: the round outlives the model's turn

The round ran OFF screen. `X/eca/slot` said `how: turn`, held by pid 397695 since 08:46:29; `peek status` said `screen: closed` (smr's own check at 09:53, in its transcript). The Stop hook is not what ends such a round.

Path, `lib/agent/eca/ecallmstream.py`, `run()`:

- Line 132-138: when every message written has its `result`, it writes `X/eca/interject/closed` (`I.close`, 134), looks once more, and closes stdin (`t.shut`, 138).
- Line 120: the loop ends only at EOF of the CLI's stdout. Line 140: `p.wait()`. Only then does the call return.
- The reply is built after that (`ecallmclaude.py`, `turn()` -> `reply()`), so the answer text is held too.
- The agent stays busy in the call. Its deadline is the 10800 s eca default: 11:46:28.
- `agentinterject.py:82` offers a message only while `I.listening()`, which is false once `closed` exists. Nothing reopens it, also when the CLI starts another turn by itself.

Why the CLI does not exit: documented behaviour of `claude -p` (https://code.claude.com/docs/en/headless, "Background tasks at exit"). After the final result and stdin's close, it waits for a background command of the main conversation until the command exits or reaches its time limit, then takes one more turn. The 10-minute idle cap does not end that wait. The time limit is 30 min by default, at most 2 h (tools-reference, "Time limit for background commands"); ops passed `timeout: 7200000`, so 2 h. For subagents the 10-minute cap does apply.

So: the CLI fired its stop hook and gave its result; aos had the result and waited for process exit.

With the screen open the same case does not hold a round: `ecaa2arun.py`, `answer()`, ends 1 s (`IDLE_S`) after the Stop hook's line, whatever runs in the background.

## 2. Timeline evidence

Sources: X's `agent/save.json`, `agent/status`, `eca/a2a/events.jsonl`; the eca-kernel's log and ledger; the Claude Code transcripts of ops, smr and comp-wsl.

- 08:46:25 ledger: ops's screen slot ends (version swap). 08:46:29: new prompt, entrypoint `sdk-cli`.
- 08:47:41 background Bash `by3jajpbx`. 08:49:07: #207 joined the running turn, so interject was open then. 08:49:35 `end_turn` and stop hook summary.
- 09:53:23 (smr's `ps`): the CLI 398123 alive, its child shell 399050 running `watch_held.sh`.
- 09:56:47 status: `round: m101,m102 ... deadline 2026-12-23T03:46:28Z`.
- 09:57:50 a new round m103..m116. `save.json` answers: m101 and m102 are `[1, "cancelled"]`. The CLI's notice for the job says "didn't finish before the previous session ended". So a cancel ended round 1. The first pkill is at 09:58:58 in smr's transcript and hits the second watcher.
- 09:58:24, 09:59:03: watcher started again, each with a 2 h timeout. 09:58:59, 10:02:12: exit 144 notices (the two pkills), each starting a new CLI turn in the same call. smr's `ls` at 10:03:54 shows `closed` dated 09:58, with m115 and m116 taken before it.
- 10:04:45 m103..m116 cancelled; the screen opens (slot 17).

Interject was therefore not closed for the whole round: it was open until the first `end_turn` of each call.

The user's words: there was no ops screen from 08:46 to 10:04, so nothing was typed on one. The message 「嘿」 came through the agent and is the last part of the prompt of 09:57:53. It had waited in the inbox behind `closed`.

Queued behind `closed` in round 1: 12 messages (letters #211..#221 and 「嘿」). m115 (#223) and m116 (#224) joined round 2 live, 09:58:28 to 09:58:41.

Without the cancel, round 1 would have lasted to the job's limit (10:47, plus one more turn) or aos's deadline (11:46). The watcher could not succeed anyway: `| db </dev/null` threw its query away, so it printed `held=none`; ops fixed that at 10:02:31.

Cost of the cancels: the CLI's answers of 08:49:35, 09:58:59 and 10:00:48 were never returned as aos answers. History goes from m100 to m117.

## 3. Second failure: a late receipt, not a lost message

- 10:05:06 a person types on the new screen; a tool step ends 10:05:14; the CLI then compacts (transcript `compact_boundary` 10:06:25: `trigger: auto`, `durationMs: 64335`).
- 10:05:28 both messages are put in the inbox (transcript: queue `enqueue`). `ecaa2arun.py:130` gives up after `wait` = 30 s, busy or not.
- 10:06:30.854 and .898 `events.jsonl` has both receipts (`ack` 29abcd6a24dd, bc2ff322bf59). The transcript removes both from its queue at 10:06:30.908. The CLI read letters #221, #224, #225 (10:06:30) and #226 (10:06:42), answered smr at 10:07:05, and ended its turn at 10:07:15.
- alt's letters 521 and 531 are among those (#221, #224 in ops's box); both ids are in the output of that `mail show`. They are read.

Nothing consumes the late receipts: `run()` has returned and removed `waiting`. A receipt line is still written (`wanted()`, `ecaa2aevents.py:29`), with no reader.

Retry: none by itself while the screen stays open (spec main/llm.md "No automatic retry"). `agentscreen.py`, `screen_watch()`, reruns the round once the screen is gone. The next message takes the stopped ids along (`agentround.py:37`).

What cleared it: at 10:13:09 the next message (m119) took m117 and m118 along, all three were taken in at once, and status was plain `idle` at 10:15. The other ways, read from code and spec, not run: `agent ctl cancel` with no id while no round runs drops the stopped ones (`cancel m117` drops only m117); `agent ctl retry` puts them in again.

Consuming late receipts instead (not recommended): a new message before the receipt still takes the ids along, and the answer is lost, since `stop` lines are written only while `waiting` exists (`ecaa2aevents.py:31`).

T is a setting: `eca-llm --a2a-wait S` (`eca-a2a/impl.md:24`).

### A third stall, of another kind

10:09:42 to 10:13:05, screen open: ops ran the listener as a FOREGROUND Bash step (timeout 500000 ms). The user's words wait for the step to end; the user interrupted it. No aos round was involved. It speaks against forcing work into the foreground.

The status line loses the advice at the end of the reason: `agentround.py:269` keeps 300 characters.

## 4. Against the spec

- `spec/agent/eca/main.md:11`: the adapter "replies only when the CLI is done"; :15 the slot is held until the CLI ends; :48 it "still replies once" a call. So holding the answer is what the spec says. Option 甲 of question 1 changes these.
- `spec/agent/eca/main.md` "Joining a running turn": a message "may join". `impl/main.md:61`: "stdin closes once every message written is answered". The code does this. No violation.
- `spec/agent/eca/claude/keep.md:49`: "The CLI ends when the round is answered". False with background work; same assumption in the header of `ecallmstream.py`. A text fix.
- `eca-a2a/main.md:48`: T counts "whether the CLI is busy or not". The code does this. It conflicts in practice with "Put in even while the CLI answers": any compaction or tool step over 30 s fails delivery.
- Answering early, reopening interject, a shorter deadline, and not counting T while the CLI is busy are rule changes.

## 5. Reproduced

- Fake CLI on the real `ecallmstream.run` (no tree): a result at once, then 6 s of life. `closed` at 0.02 s; an agent-side check says not listening; the call returned at 6.02 s with both results; a sentence written after `closed` was never taken.
- One real haiku run with the adapter's stream-json flags. Background `sleep 45`; first result at 2.7 s. stdin left open, a second message written at 7.7 s was answered at 8.5 s with the job still alive. stdin closed at 8.5 s; the process stayed until the job ended at 47.0 s, then took one more turn.
- That run's stream carried `system/background_tasks_changed` with the full live list. So the adapter can know that only background work is left. The Stop hook's input also has `background_tasks` (SDK docs).

Scripts: `/home/guanyu/aos/scratch/eca-bg-1223/` (`fakecli.py`, `repro.py`, `haiku1.py`).

## 6. Other agents (read-only, 10:09-10:15)

- `repo-aos/comp-wsl`: in this state. Off screen, round m108, `closed` since 10:06:06, last `end_turn` 10:08:11, a background subagent with live shells.
- Its two calls before ended about 10 minutes after their last `end_turn` (09:45:16 -> 09:55:17; 09:55:34 -> 10:05:34), each followed by a notice that the subagent was `stopped`. This matches the CLI's 10-minute cap on subagents.
- It cannot be moved to a screen now: `eca open` refuses while a call runs off screen (`main-screen.md`, "No open while running outside the screen"). `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` raises the 10-minute cap for later runs, but makes the unreachable time longer too.
- `ops` at 10:15: background work live, screen open, status idle, answering: the case that does not hold a round.
- `alt`, `model-entry-se`: busy with the screen open; not this case. All others idle. Any eca used without a screen can get into it.

## 7. Not proven

A fresh opus read this cold against code and files and could not refute the two causes or "no violation". Its corrections (comp-wsl advice, question 3, counts, the third stall) were checked and are in. It did not check the haiku run, smr's transcript or the ledger.

- Who cancelled round 1 at 09:57:50, and how.
- That the 10-minute cap ended comp-wsl's two calls: timing and docs agree; its stderr was not seen.
- Option 甲's effect on cancel, `eca open`, slots and usage: not designed. The haiku run shows only that the CLI allows it.
- codex, pi and agy with background work: not checked.
