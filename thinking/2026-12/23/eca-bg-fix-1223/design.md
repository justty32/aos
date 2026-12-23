Design of line eca-bg-fix-1223, part 2: an eca's Claude Code CLI off screen hands its answer out at once, stays for its background work, and takes the next round.

# eca-bg-fix-1223: design of part 2

← [README](README.md). The folder's files, part 1 afterwards, the spec sentences, the code steps and the tests: [design-detail.md](design-detail.md). Scope: 題一 甲 of [eca-bg-1223](../eca-bg-1223/README.md). X is the eca's root.

## The design

1. Each stream turn's CLI is held by a process of eca-llm's own, the **keeper**: one per CLI, alive exactly as long as it (today's `ecallmstream` loop, moved out of the call). In every state, also between two rounds, it alone owns the process, its pipes and its events (its own parent: the first call's eca-llm, then init). Everyone else reaches it through `X/eca/interject/`.
2. When every message of the call is answered and no turn runs, the keeper writes the reply and eca-llm returns: the round is answered, the agent idle. Live background set empty: the keeper closes stdin and the CLI ends, as today. Not empty: the CLI **stays**.
3. The next round is an ordinary round. Its eca-llm finds the staying CLI and hands it the round's messages instead of starting a CLI; the reply is that CLI's answer to them. Every message still has a round and one answer, so the agent's rules do not change.
4. A call that cannot go into the staying CLI ends it first, then runs as today. No message waits for background work.
5. The agent ends a staying CLI where it would close a screen, and refuses where it refuses for a screen.

Why a keeper: one code path for first and later calls, and no daemon: like the screen's tmux server it lives only as long as its CLI. Not chosen: eca-llm forking at the hand-over (two paths), the agent holding the pipes (the llm is a program called once).

Of the two spec lines the ruling named, only "replies only when the CLI is done" changes; a call still replies once.

## 1. States of one off-screen CLI

| State | Round | Agent status | History |
|---|---|---|---|
| T, a turn for a call | running, in its model call | `busy`, `round:` | the messages; the answer when the call returns |
| B, only background work left | none: answered | `idle`, `background:` | nothing more |
| O, a turn of its own (a job ended, a watch spoke) | none | `idle` | nothing |
| gone (the folder is removed) | | `idle` | |

start→T. T→B or gone: the reply (set not empty, or empty). B→T, O→T: a call goes in. B→O: the CLI starts a turn. O→B or gone: its result. Any→gone: the endings below. A call going in during O: the CLI queues the message and takes it into that turn or the next; the reply is every result from then until the call's messages are answered (by uuid, as today).

## 2. Open points

- **`ctl cancel`, a round running (T)**: as today, the round is dropped and the CLI killed with all it started, earlier rounds' background work too. Stopping only the turn needs the CLI's interrupt request, untested: out.
- **`ctl cancel`, no round (B, O)**: the CLI is left alone; cancel acts on rounds, and this one is answered.
- **`eca close`**: with no screen, it ends a staying CLI with everything in it and keeps the conversation: the same word and meaning. Refused while the agent is busy, as now.
- **`eca open`**: refused while a CLI stays, naming what runs and `eca close` or `--wait`; `--wait` has one deadline for the model call, the staying CLI and the slot. Never two CLIs on one conversation; open must not kill work silently.
- **Slot**: held until the CLI ends. The eca kernel's rule already says "working or idle": K changes nothing and is told nothing. Others wait in line as behind an idle screen; `queue` names the holder, `X eca close` frees it.
- **Deadlines**: the round's covers a call from its start to its reply, so it now ends with the answer. A staying CLI: Claude Code's 10-minute cap runs only once stdin is closed (headless, "Background tasks at exit"), so aos must: the agent ends it one llm time limit (10800 s, `agent llm timeout`) after the reply of the last call that used it. Its own turns do not extend that. That number bounded the same work before.
- **Agent stop, sleep, kernel kill**: ended with the agent, as the screen is ("When eca is stopped"). **kill -9**: the keeper watches its agent's process and ends the CLI within a second; an agent that starts ends one it still finds. **Restart**: the next round starts a CLI with `--resume`.
- **Calls that cannot go in end the staying CLI first** (a log line says what ran): compact's call (both kinds), a prompt starting with `/`, a round with images (their folder is allowed only when a CLI starts), every round under `--fresh`, and a changed llm line, system text, guard or settings. The test: would a CLI started now be started the same way, on the same conversation. Each of those rules promises "from the next model call".
- **`agent clear`**: refused while a CLI stays, as for an open screen (`eca close`, then clear).
- **`ctl retry`**: the rerun goes in like any round, taking no new messages, as today.
- **The CLI dies in B or O**: the keeper removes the folder and logs it; the next round starts a CLI. In T: a failed llm call, as today.
- **Usage**: a result outside a call is one `usage.jsonl` line, `kind` `own`; it is in no reply, so not in `agent tokens` (like a turn on the screen).
- **`agent fork`**: copies no CLI and no `eca/interject/`: nothing to do.

## 3. A finishing background job

Decided by the ruling and existing rules: **the CLI's own turn**, as on the screen. Not a round, not a letter, no history entry.

- The ruling hands the answer out, so the round is over, and "No message is answered twice" (main.md).
- keep.md: "A scheduled turn belongs to the CLI, not the agent, just like a person's turn in the screen." A turn the CLI starts with no message is that case.
- eca-a2a main.md joins answers only "until the CLI goes idle": on the screen such a turn is nobody's round already.

One consequence the user should know: what the model says in that turn reaches nobody (before, it came late with the answer). To tell someone, the model sends a letter; part 1's system text gets that sentence. Nothing else depends on this: each such result passes one place in the keeper, where a note or a letter could be added.

## 4. codex, pi, agy

Unchanged. codex and pi are one process run to its end (`ecallmrun.run`): no events read, nothing put in, the reply when the CLI ends; whether they leave background work was not checked. agy: the adapter ends `agy acp` once every prompt is answered (`ecaagy.turn`), so nothing stays. In the spec, which CLIs stay is up to the implementation, as for joining.

## 5. Out

Stopping a turn without ending the CLI. Rounds with images, `/` commands and `/compact` going in. Own turns' usage in `agent tokens`; their text anywhere in aos. K counting staying CLIs apart.

## 6. Risks

- **A message as the CLI ends**: before closing stdin the keeper looks once more for a call. One written later is never picked up: its eca-llm sees the keeper end, the call untouched, and starts a CLI. One picked up and not answered when the CLI dies is a failed llm call, never a second run.
- **A job's turn as a message is written**: one writer and reader, the keeper; the CLI queues; answers go by uuid.
- **Two CLIs on one conversation**: before eca-llm starts a CLI (`ecallmrun.spawn`, agy's own start) it ends any CLI on record and waits for it. `eca open` checks the record under the claim that already holds model calls back. The record has the CLI's (pid, start time), so this holds with the keeper killed -9.
- **Slots**: a staying CLI holds one for up to three hours; with few slots, others' turns wait.
- **Requests from inside**: compact knows a request from inside the round by its parents; a staying CLI's is init, so the agent counts the keeper as the model call while one runs.
- **Unproven**: one real run, 45 s (findings 5); that an open stdin keeps Claude Code's caps off is from the docs. Without `background_tasks_changed` (an older Claude Code) nothing stays: the answer comes at once, the next call ends leftover work.
