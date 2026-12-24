This file is the result of the real trial (haiku, scratch tree, HEAD 626a9bb21, claude 2.1.357, 2026-12-24 08:50-09:08) of what happens today when a person opens a busy eca's screen.

Logs: trial/T0..T10.log (command, output, exit, seconds, pane captures); helpers trial/r, trial/rt, trial/lib.sh. "open" = `aos req X eca open`.

## Table

| state | what open did | after cancel + open | lost | askers saw | seconds |
|---|---|---|---|---|---|
| T1 Bash tool running (`sleep 120`) | refused, exit 1 ("a round is running without the screen"); `open -a` same text; `--wait 5` refused | with messages queued: **refused again** (queued round started at once); open worked after they drained. Without queue (T3, T7): screen at once | sleep killed at once, "after" never written; turn not in `agent history` | starter `ask`: `error: cancelled`, exit 1; queued asks ran and got answers | refuse 0.1; wait 5.1; cancel 0.1; open 0.2 |
| T2 model writing, no tool | same refusal | no queue: screen at once, pane shows the prompt with **no reply and no "Interrupted" line**. With `ask --queue` + `say --queue`: refused again; `open --wait 60` got the screen after the first queued round, then the next one failed (below) | all partial text | same | refuse 0.3; open after cancel 0.5; `--wait` 12.1 |
| T3 foreground subagent (its Bash `sleep 100`) | refused | screen at once: `Agent(..) Interrupted` | subagent and its shell killed; its context gone | `cancelled`, exit 1 | cancel 0.16; open 0.22 |
| T4 answer given, CLI stays for a background shell job | refused: "a CLI stays since .. running: ..; End it: eca close"; `--wait 5` refused | `ctl cancel`: "nothing to cancel", exit 1, job lives, open still refused. `eca close` (0.2 s) kills the job; then open works | the job | asker already had `STARTED` | open 0.4 after close |
| T4b new round went into the staying CLI, cancelled | refused | screen at once; CLI says "Background shell command didn't finish before the previous session ended" | the round **and** the earlier background job | `cancelled` | 0.06 / 0.09 |
| T5 round started by a letter, model had read it | (not tried before cancel) | screen at once | letter is `seen`: `mail ls --new` empty, **never announced again** | no asker; sender told nothing | 0.15 |
| T5b cancelled before the model read it | (not tried) | screen at once | letter stays `new`; not announced in the next new-mail notice; announced only at next agent start ("1 unread from before", seen after shutdown+boot) | same | 0.24 |
| T6 `ctl pause` during a round | `pause` **blocks until the round ends** (41 s, 59 s), then status `paused`, open works | - | nothing | `ask` got its answer | = rest of round |

## Notes

1. **Queued messages defeat cancel+open.** A new round starts within 0.2 s of cancel (T1: m3,m5; T2: m10). A plain `ask` sent during the tool had not been taken in; it waited and was answered in one round with the queued one.
2. **Working way today (T6c):** `agent ctl pause &` ; `agent ctl cancel` ; `eca open` ; later `agent ctl resume`. Screen in under 0.5 s with a message queued; on resume it landed in the screen and its asker got the answer. `pause` must be backgrounded (it then returned after 1.3 s).
3. **Race right after open (T2):** a round starting as the screen opens fails: "the CLI in the screen has told no inbox yet" (eca-a2a, no SessionStart yet). It stays waiting and ran only after `/exit` (screen gone -> rerun, within seconds; T2 history 10-11).
4. **Resumed conversation:** shows the cancelled prompt, finished tool calls, then "No result recorded for 1 call / Interrupted - What should Claude do instead?".
5. **"continue what you were doing" (T7):** haiku checked the marker file and reran only the unfinished step; finished steps not redone. T3: same, but it started a new subagent for the remaining half. One run each; not a guarantee.
6. **`/exit`:** after it, nothing of the cancelled round runs (status idle for 30 s, no claude process). Only rounds stopped because the screen blocked them run again. Screen turns and the cancelled round never appear in `agent history`.
7. **`/exit` with a background subagent in the screen (T3):** dialog "Background work is running": 1 Exit and stop tasks / 2 Move to background and exit / 3 Stay. Chose 1; all stopped. Option 2 not tried (not verified what it leaves running outside aos).
8. **Messages while the screen is open (T8).** eca-a2a is on by default (`eca ext ls`): `ask`/`say` land in the screen ("Message from @aos-notify"), answered in about 4 s. During a person's turn the message joined that turn and the asker got the person's answer too (`HUMANDONE\nSC3`). With `eca ext rm eca-a2a`: `ask` exit 3 at once ("the eca screen is open .. eca-a2a is off"), `say` stays waiting; both ran after `/exit`.
9. **Two opens at once (T9),** idle and just after cancel: both exit 0, same screen name, one claude process (0.2-0.3 s each).
10. **Retry (T10):** after `ctl cancel`, `ctl retry` says "nothing to retry". Sending the same text again by hand: haiku saw s1, s2 done and ran only step 3. Protection is only the model's memory of the conversation.
11. `open -a` to a painted prompt: 3.0 s (one measure, idle). `open` alone returns in 0.1-0.5 s.
12. First `open -a` in a never-trusted folder shows Claude's "Trust this folder?" dialog; I answered yes by keys (this added one entry for the scratch folder to ~/.claude.json). While it waits, nothing can be put into the screen.

Not tried: waiting for an eca-kernel slot (no eca kernel in this tree), compacting, a background subagent off screen, codex/pi/agy, a shut-in eca, open while parked or clearing.

## State left

Scratch tree UP and idle: env /home/guanyu/aos/scratch/open-yield-1224/env, eca `$env/r/kernel/procs/eca-claude` (llm: `eca-llm claude --model haiku --dangerously-skip-permissions`, eca-a2a on, screen closed, not paused). Use `trial/r <cmd>`. It was shut down and booted once (T5c). Its conversation and mailbox hold trial leftovers (letters, an unfinished "task #4"): `agent clear` for a fresh one. My tmux server (`oy1224`) is killed. Off-screen model cost $0.31 (usage.jsonl; screen turns not counted). Live tree: only pid 156744 (a live eca-llm) ended between my two pgrep snapshots, on its own; I signalled nothing.
