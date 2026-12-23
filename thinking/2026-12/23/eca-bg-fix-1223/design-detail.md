Details of the part 2 design of line eca-bg-fix-1223: the files of `X/eca/interject/`, part 1 afterwards, the spec sentences page by page, the code steps and their tests.

# eca-bg-fix-1223: design details

← [design.md](design.md). X is the eca's root; paths are in `proto9/`.

## The folder

`X/eca/interject/`, every file renamed into place. The keeper makes the folder and removes it at its end; the agent removes only its own offers and marks (today it empties the folder).

| File | Writer | Meaning |
|---|---|---|
| `cli` | keeper | the record: keeper, CLI and agent as (pid, start time); the conversation id; `start`, a hash of how the CLI was started (argv without the conversation flags, the settings file's bytes, the env added) |
| `call` | eca-llm | `{"id", "text"}`, a call's prompt; renamed `call.in` by the keeper just before it writes the prompt to the CLI |
| `<id>.json`, `<id>.taken` | agent, keeper | as today; read only while a call is open |
| `closed` | keeper | as today, now per call: no more sentences for it; one more look, then the reply. Removed when the next call is picked up |
| `reply` | keeper | `{"id", "rc", "results", "other", "err"}`: what `ecallmstream.run` returns today; `rc` 0 from a CLI still alive |
| `background` | keeper | as in part 1 |
| `shut` | keeper | stdin is being closed: written, one more look for `call`, then the close |

`ecallmstream.run(cmd, env, root, text)` keeps its signature and result:

- Record alive, no `shut`, same `start` and conversation: write `call`, wait for `reply`.
- Record alive otherwise: end it (keeper, CLI, all below: `stop_kill`; with `shut`, wait 10 s first), a log line, then start.
- No live record: end a CLI still alive, remove the folder, start the keeper: a child in a session of its own, given `cmd`, `env` and the first call.
- The keeper ends before the reply: `call` untouched, start; `call.in`, the call fails ("the CLI ended before it answered").

The keeper ends the CLI and itself when its agent's process is gone. A cancel or time limit reaches it in the first call as today (`killtree` goes below eca-llm), later by the agent's `llm_after`.

## Part 1 afterwards

- The live set is the keeper's reason to stay. `background`: the same file, now mostly there between rounds, so the agent reads it outside calls too. `background:` in status: the same line, now under `idle`; none in state O.
- aos-watch's letter after 5 minutes: its reason (answer held, words waiting) is gone. Give the verdict only when status's first line is `busy` (a round really held: a tripwire); rewrite `ADVICE`.

## Spec pages

A new page is needed: `main.md` has 224 bytes left, `impl/main.md` 75, `kernel/main.md` 17.

- **new `spec/agent/eca/background.md`**, "background work after the answer":
  - "A CLI that stays": after its reply a CLI may stay while background work it started runs. The round is answered, the agent idle; status says so from its second line on. Which CLIs stay is up to the implementation.
  - "The next round goes into it": no other CLI starts; the round's messages are passed to it, and its answer to them is the reply. "Joining a running turn" holds within that call.
  - "What cannot go in ends it": the list in design.md section 2; ended first, one line in `X/log`, then the call runs as without it.
  - "Its own turns": a turn it takes with no call running is not a round; status's first line, history and events do not reflect it; its usage goes to the ledger.
  - "Ending it": when its work is done; by `eca close`; with a cancelled or timed-out call that ran in it; with the agent ("When eca is stopped"); one llm time limit after its last reply.
  - "Refused while it stays": `eca open` (`--wait` waits for it too), `agent clear`; each names `eca close`.
- `main.md`, "CLI adapter": "replies only when the CLI is done" becomes "replies when the CLI has answered every message passed to it and runs no turn; the CLI may stay after that (see the branch background)".
- One bullet or sentence each: `main-screen.md` ("No open while running outside the screen": a CLI that stays counts; "close": it ends one too), `timeout.md` (the limit ends with the reply), `ledger.md` (`kind` `own`: a result that came while no call ran), `clear.md`, `as-eca.md` ("When eca is stopped"), `readme.md` and `index.md` (the page).
- `claude/keep.md`: subagents' usage "counts toward this round" until its reply, then is `own`; a turn after a job ended is the CLI's.
- Implementation, apart: `impl/background.md` rewritten (the keeper, the table above, the 10 s, the status line); in `impl/main.md`, "stdin closes once every message written is answered" and "empties the folder before and after each call" become pointers to it.
- Unchanged: aos-spec/agent, `kernel/*` ("working or idle" covers it), `eca-a2a/*`.

## Code steps

Each can be committed and tested alone. Files are in `lib/agent/eca/` unless a path is given.

**1. The keeper; behaviour unchanged.** It still replies when the CLI has ended, and closes stdin once all is answered.
- new `ecallmkeep.py`: the keeper (`Turn` and the loop out of `ecallmstream.py`; record, `call`, `reply`), started by `eca-llm` under an internal first word, so nothing new is installed.
- `ecallmstream.py`: `run()` as above. `ecainterject.py`: the new files, `record()`, `end()`. `agentinterject.py`: removes its own files only.
- Proof: every test unchanged (`test/misc/p-eca.sh`, `p-eca-bg.sh`, `p-agy-join.sh`, `test/eca/*`, `test/base/compact-hold.sh`). New `p-eca-keep.sh`: a cancel and a time limit leave no stub; keeper killed -9 in a turn, the call fails with the reason; agent killed -9, the stub is gone within 3 s.

**2. The agent sees and ends a CLI on record.** Nothing stays yet: tested with a hand-made record of a `sleep`.
- new `agentkept.py`, a mixin: `kept()`, `kept_end(why)`, called at `stopping`, at start (beside `screen_after_start`) and at `llm_after` when cancelled or timed out; a thread alive only while a record lives (1 s: status, the limit); the keeper counted in `round_procs` during a call (compact's `inside_round`).
- `agentscreen.py` `eca_close`; `agentecacall.py` `screen_claim` (refuse, `--wait`); `agenteca.py` (the plug; clear's refusal where the screen's is).
- Proof: close ends it; open refused, `--wait` opens once it is gone; clear refused; stop and the limit (`agent llm timeout 3`) end it, with a log line; a record of a dead pid is removed.

**3. The switch**, with the spec pages.
- `ecallmkeep.py`: reply when all is answered and no turn runs; stay while the set is not empty; `shut`; a result outside a call: `keep_usage` with `own`, a log line.
- `ecallmstream.py`: go in, or end first. `ecallmrun.py` `spawn` and `ecaagy.py`: end a CLI on record before starting one. `ecallmclaude.py`: `rc` of a CLI still alive. `ecallmusage.py`: `own`.
- Proof: the cases below; `p-eca-bg.sh` rewritten (the line is under `idle`).

**4. Texts.** `lib/proc/watch/aos-watch`, `watchact.py`; `install/eca-claude-system.md` ("keeps your round open" becomes the sentence of design.md section 3); the READMEs.

## Fake-CLI cases for step 3

The stub `claude` of `p-eca-bg.sh`; it also writes its pid at start and exits 99 if another stub of that X is alive.

1. A result, then a live task: `ask` returns within 1 s; status `idle` with `background:`; the stub alive.
2. A second `ask`: answered by the same pid, one start.
3. The set empties, a turn with no uuid, a result: no history entry, a `usage.jsonl` line of `kind` `own`; the stub ends, the folder is gone.
4. An `ask` during that turn (its result delayed): one answer, once.
5. `ctl cancel` of a round that went in: the stub gone, the round dropped.
6. An image, a `/` prompt, `llm set` to another model, `system set`, `compact`: the old pid gone, a new one, a log line.
7. `eca open`, `open --wait`, `eca close`, `agent clear`; agent stop and kill -9; the limit.
8. 50 asks in a row, the stub's task ending 0 to 50 ms after each result: each answered once, no exit 99.
9. `p-agy-join.sh` unchanged. codex and pi have no stub test; only the check in `spawn` touches their path.

Last, one real haiku run in a scratch tree, as `haiku1.py` did.
