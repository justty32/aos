The step plan of line eca-bg-fix-1223, part 2: what the lead changed in Fable's design, the steps with their tests, Argon's review, and the ruling on a finished job's words.

# eca-bg-fix-1223: plan of part 2

← [README](README.md). Read first: [design.md](design.md), [design-detail.md](design-detail.md). They hold except where this page says otherwise.

## Changes to the design

1. **What the CLI says after a job ends** was left open by the first ruling (design section 3 calls it decided; it is not). The user ruled A on 12-23 (last section): each result of a turn of the CLI's own that has words becomes one history entry (role `assistant`) and one event `background_done` (`"at"`, `"text"`); also one line in `X/log`, cut to 2000 characters, and the usage line. No round, no letter, status's first line unchanged. A failed own turn, or one without words: the log and usage lines only. The keeper writes `X/eca/own/<n>.json` (outside the folder it removes); the agent takes each in once: append, save, then delete the file. One left by a stopped agent is taken in at its next start.
2. **Status always says that a CLI stays.** In state O too: `background: a turn of the CLI's own since <UTC>`, plus the live jobs if any. The agent is `idle` while that CLI may edit files; `eca open` and `agent clear` refuse then, so status must show why. The `background` file gets `"turn": true|false`; `tasks` may be empty when it is true.
3. **The hash "started the same way"** leaves out what differs between a first start and a resume: `--session-id`, `--resume`, `--allow-account-switch`, `--system-prompt-snapshot off`. The system text stays in. An unexpected difference must be visible: the log line names what differed (llm line, system, settings, env), not only that it did.
4. **The agent's process** in the record is not `getppid()` (the llm line may be a wrapper): the agent writes its own (pid, start time) where eca-llm reads it, before the call.
5. **The keeper's stdio** is `/dev/null` (stderr too); one inherited pipe would keep the agent's read of eca-llm's stdout open and hold the round, the bug we are fixing.
6. **Off switch**: `AOS_ECA_STAY=0` in the agent's env: the keeper closes stdin when all is answered and replies at the CLI's end, as before step 3. One place in the keeper; it is what step 1 does anyway. A way back without a version swap.

7. **From Argon's review** (table below): compact refuses while a CLI stays; the keeper, not the agent, keeps the time limit; a lock for the hand-over; the working folder in the hash; an own turn's result never enters a call's reply.

## Argon's review: what was done with each point

One pass, asked through the live argon by alt; the text is not kept here. Argon calls the core sound.

| Point | Done | Why |
|---|---|---|
| 1 Slot: released early, or call 2 waits for its own CLI | Tests added, design kept | Already so: `R.spawn` puts `aos-eca-run` in front of the CLI, inside the keeper, and it holds the slot until the CLI ends; call 2 looks at the record before anything asks for a slot. Tested with a limit of 1 |
| 2 Automatic compacting would kill a fresh job | Taken | `agent compact` refuses while a CLI stays, as with the screen open: exit 1, nothing started, no `compact_failed`. Removes "compact's call" from the list of calls that end it |
| 3 Reading stderr to its end hangs the reply | Taken in part | The join would hang. The pipe would not fill (it is read all the time). The keeper reads in chunks, keeps the last 64 KB, and gives each call its own part |
| 4 A keeper in its own session escapes `killtree`; an orphan if cancelled before the record is there | First half refused, second taken otherwise | `killtree` goes by parent pid, whatever the session (`aos_kill.py`). In a call the keeper watches the calling eca-llm (pid, start time) and ends the CLI when it is gone without having its reply. That covers every call and needs no record, so `llm_after` is only a second look |
| 5 Races on the folder; the limit hits as call 2 goes in | Taken | One `flock` around: write `call`, write `shut`, remove the folder. `reply` counts only with the call's id; `closed` goes when a call is picked up. The limit is kept by the keeper, in the loop that picks calls up, so the two cannot cross; each call brings the limit's value |
| 6 The own turn's result gets into call 2's reply | Taken | A result whose `user_message_uuids` names none of the call's messages is an own turn's. Reply only when messages were written, all are answered, and no turn runs |
| 7 `cwd` not in the hash; first call has `--session-id`, the next `--resume` | Taken | The second was change 3 above; the conversation id is read from either flag |
| 8 Missing tests | Taken | All five are in step 3 |
| B1 One socket in place of the files | Refused | The agent's side already speaks this folder; the lock closes the races; a socket brings a path limit (107 bytes) and a server to keep |
| B2 One timer in place of a thread | Changed | The keeper has the limit. The agent keeps a 1 s look only while a CLI stays, since `X/agent/status` is a file others read |
| B3 New work ends the CLI, upkeep refuses | Taken | The rule behind point 2 |

## Steps

One commit each; the tree works as before until step 3. Sonnet writes, the lead reads every diff. Tests in one scratch tree, only the parts named.

| Step | What | Tests that must pass |
|---|---|---|
| 1 | The keeper, behaviour unchanged (design-detail, step 1) | `p-eca-keep` (new), `p-eca-bg`, `p-eca`, `p-agy-join`, `eca/clear`, `eca/peek-llm`, `compact-hold`, the eca kernel's parts that start a CLI by `eca-llm` |
| 2 | The agent sees and ends a CLI on record; compact refuses | `p-eca-kept` (new, hand-made record), `eca/clear`, `p-eca`, `p-a2a-busy` |
| 3 | The switch and the spec pages | `p-eca-stay` (new: cases 1 to 9 of design-detail, but compact refuses; the off switch; change 1 (entry, event, log line, taken in once, also after a restart); Argon's five: slot limit 1, compact while it stays, `cwd set`, a call during an own turn, 64 KB of stderr), all of steps 1 and 2 |
| 4 | aos-watch only while `busy`, the system text, READMEs | `p-watch-bg`, `p-watch` |
| 5 | Real haiku, at most 3 short runs in a scratch tree | job of 45 s: the answer at once; a second message answered while it runs; the job's own turn in the log; CLI and slot gone after |

In every step a test is also run once against the code without the change and must fail there (steps 1 and 2: the new cases only).

## Known, not handled

- A message that goes in while the CLI's own turn sits in a foreground `sleep` waits for that step (up to 600 s): eca's `sleep` ends early on `pending:`, and this message is already in a round.
- `ctl cancel` of a short round also ends an older long job (design section 2).

## Ruled: what a finished job's words become

The user chose A (12-23, alt's screen, option box: 「甲 記進歷史＋發事件」). The options were:

- **A: they become an entry in the agent's history and an event; nobody is interrupted.** The one who asked is not told by itself.
- B: a letter to whoever asked last, one for each job.
- C: only the log line; the model must send a letter itself.
