This file covers the "as-llm" branch of the llm kernel spec: level X carries one more domain, llm; the one object is then an llm kernel too, beside what else it is; details are at the end.

# kernel: as-llm

← [kernel](readme.md)

agent, its timer and `started`: see aos-spec/agent. `ext`, sibling domains, the meta of the source folder, "Add now: add", "Remove now: rm", "The list in the instance": see aos-spec/base/ext. "Unknown calls": see aos-spec/proc. Below, X is the carrying instance; the L of main is X here.

## How to carry it

llm is a sibling domain at level X (see "Each level manages its own" in aos-spec/base/ext), not an extension of agent. X is one object with both domains: an agent and an llm kernel. An agent can carry it; a one-shot agent cannot (it has no endpoint).

- If the top-level meta of the source folder lists `llm`, it is carried from the start.
- While running, `X ext add llm` adds it immediately (see "Add now: add" in aos-spec/base/ext), without a restart.
- Adding it starts the llm kernel: it reads its model list then (see "Model list" in [impl/main.md](impl/main.md)). If no list can be read, `add` fails, says why, and registers nothing.

## What belongs to X

X answers `X llm …` and `X/llm/.sock` with the same words, files, and exit codes as an llm kernel that is a proc of its own. Its files are under `X/llm/`.

- `X/llm` is X's llm aspect folder: it opens `X/llm/.sock` and has no `X/llm/.exec`; on removal `X/llm/.sock` is taken away (see "Two spellings of one call" in aos-spec/base/ext). `X/llm/door/.sock` comes and goes with it ([door.md](door.md)).
- `X state` and `X ctl stop` belong to X, the object, not to the llm domain or the agent domain. Stopping X stops the llm kernel too.
- `llm status` and `X/llm/status` stay the llm kernel's own (see "llm status" in main). They do not say whether the agent is in a round (`X agent status`).
- X has one log. Lines from the llm kernel start with `llm:` (see "The llm kernel's log" in main), as a carried kernel's lines start with `kernel:` in aos-spec/proc/kernel/log.
- X's own model (`X agent llm`) and X being an llm kernel (`X llm …`) do not affect each other.
- The llm kernel answers while the agent is in a round, including a request that X's own round sends to X.

## Stop and start

X records that it carries llm (see "The list in the instance" in aos-spec/base/ext). After a stop it carries llm again without another `add`.

- When X stops (`ctl stop`, `kill` by a kernel, `sleep`): first stop the timer, then the llm kernel per "When the llm kernel stops" in main, then the agent's own wrap-up.
- When X starts: the llm kernel reads its list and can answer before `started` is sent.
- If the list cannot be read at start, X runs without llm: one warning (in `X agent status` and the log), and llm is not registered.

## Remove

While running, `X ext rm llm` removes it immediately (see "Remove now: rm" in aos-spec/base/ext), without a restart. This acts as "When the llm kernel stops" in main: queued and new calls get `stopping` with exit code 1, and calls being sent finish. Then `X/llm/.sock`, `X/llm/door/.sock`, and `X/llm/status` go.

- Keep `X/llm/` (the list or its link, hooks, ledger, the hold, the folder `door/`); do not delete it.
- The agent keeps running; its conversation and mailbox are not affected.
- `X ext add llm` again starts the llm kernel again: it reads its list again, and the ledger goes on.
- A hold stays across `ext rm llm` and `ext add llm`, as across a restart (see "The hold across a restart" in [queue.md](queue.md)); call numbers start from 1 again.
- To change the list while running, the standard llm kernel has `llm reload` (see [impl/reload.md](impl/reload.md)); otherwise remove llm and add it again.

## X without llm

X runs but does not carry llm: it was never added, or it was removed and its calls being sent are done. Then `X llm …` is an unknown call: exit code 2, nothing done (see "Unknown calls" in aos-spec/proc). stdout says that X does not carry llm and that `X ext add llm` takes it on.

## Telling somebody

When X also has the agent domain, the llm kernel tells X itself when the line goes bad; when it does not, only its log says so. How the standard one tells, and whom else: see "Who is told" in [impl/notify.md](impl/notify.md).

## Its own model is not the line

X's own model (`X agent llm`) must not point at X itself.

## Not stopped to save

An object that carries llm is not stopped or put to sleep to save cost or because its agent is idle: stopping X stops the line for everyone who calls it. Before stopping it, look at `X llm queue`.

## Details

### How to carry it

If `X ext add llm` comes while an earlier `X ext rm llm` still waits for calls being sent, it waits a few seconds. If they are not done by then, `add` fails and says so; `X llm queue` shows them.

### Stop and start

A kernel's `kill` cuts the calls being sent after at most a few seconds, as "When the llm kernel stops" in main says. They still get `stopping` with exit code 1.

### Remove

Until the calls being sent are done, X still answers `X llm …`: `llm call` replies `stopping` with exit code 1, and other words are answered as usual.

### Its own model is not the line

If X's own model went through X, X would ask its own line to think. Stopping the line would then stop X's model too, and nothing in X could start it again.
