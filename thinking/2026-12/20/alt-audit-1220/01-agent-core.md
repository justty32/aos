This file holds the alt-audit-1220 item 1 part A findings, comparing the agent core code with the English spec (core, compact, goal); attention and the leads are in 01-agent-core-2.md.

# 01 agent core: code vs spec (part 1 of 2)

Scope: `proto9/spec/agent/{readme,index,main/*,from,hook,hook-tool,park,source,timeout,tokens,impl}.md`, `tools-call/`, `llm-self/`, `compact/`, `goal/`, `attention/`, checked against `proto9/lib/agent/*.py`, `agent-src`, `compact/`, `goal/`, `attention/`, and `proto9/src/fsm-text`.

Findings across both files: 0 HIGH, 6 MED, 13 LOW. Findings are ranked by severity. Attention findings are in file 2.

## MED

### M1. A message accepted while a round runs is lost if the agent is cut off; `listen` on it then waits forever
- **Spec:**
  - `proto9/spec/agent/main/restart.md:37`: "Being cut off … follows the same rules. Treat it as stopping at the moment of the last save to the instance."
  - `restart.md:27`: messages "not yet taken into the round at stop (… including those queued with `--queue`)" are sent "with the next message" after starting again.
- **Code:**
  - `proto9/lib/agent/agentsave.py:16`: `SAVED` has no inbox.
  - `agentsave.py:42-48`: the saved data holds the groups, `known` and `answers`, but not `self.inbox`.
  - `agentcalls.py:24-26`: every call, including `say`, runs `save()` before it replies. So the id goes into `known` on disk, but the message itself is not saved.
- **What happens:**
  1. A round is inside a 2-minute tool.
  2. `X agent say --queue later` replies `m7` with exit 0. save.json now has `m7` in `known` and nowhere else.
  3. `kill -9`, then the kernel starts the agent again.
  4. The text of `m7` is gone. It is not in the history and not in any stopped group, so no round ever answers it.
  5. `X agent listen m7` passes the `known` check (`agenttalk.py:54`) and then blocks until the next stop.
  - A normal `ctl stop` does keep these messages (`agentround.py:52-58`). Only a cut-off loses them.
- **Confidence:** verified by reading.

### M2. compact accepts a summary reply that carries `"media"`
- **Spec:** `proto9/spec/agent/compact/main.md:61`: "A reply carrying `"media"` … counts as "compact fails", and the images are not taken in."
- **Code:** `proto9/lib/agent/compact/agentcompact.py:178-182` checks only `calls` and empty text.
- **What happens:**
  - An llm returns `{"text":"…","media":[…]}` with exit 0.
  - compact replaces the history and sends `compacted`, with exit 0.
  - Per the spec it should exit 1 and send `compact_failed`, with the history unchanged.
- **Confidence:** verified by reading.

### M3. compact does not wait for a halt when a pause was already requested but the agent has not halted yet
- **Spec:** `compact/main.md:40`: "First `ctl pause`, halting between steps: … if a round is in progress, wait until the next point between steps".
- **Code:**
  - `agentcompact.py:54-62`: when `self.paused` is already True, compact skips `self.ctl('pause')`.
  - That call is the only thing that waits for `state == 'paused'` (`agentctl.py:130-141`).
  - `self.paused` becomes True the moment a pause is requested (`agentctl.py:81-82`). This includes after `agent ctl pause -t 1` returned 3.
- **What happens:**
  1. A round is inside an llm call.
  2. `agent ctl pause -t 1` returns 3.
  3. `agent compact` starts its own llm call at once, alongside the round's call on the same conversation. For an eca, that means two CLI calls at once.
  - The compare-then-replace step keeps the history consistent.
- **Confidence:** verified by reading.

## LOW

### L1. Blockable hooks are not stopped by `ctl stop` or `ctl cancel`, so "reply immediately" can wait up to the hook's timeout
- **Spec:**
  - `main/restart.md:56`: "When the agent is stopped, reply immediately to an ask still waiting for an answer, with exit code 3."
  - `restart.md:52`: the same for `listen`.
- **Code:**
  - `agentctl.py:13-31`: `stop()` sets the round's cancel event but kills no children.
  - `agenthook.py:67`: `call_hook` runs `run_capture` with no `cancel`.
  - `agentround.py:124`: the `gate('before_llm')` call.
  - `agenttools.py:114`: the `gate_tool` call.
  - `ask` and `listen` reply only once `self.down` is set, at the end of `loop()` (`agentround.py:62`; `agentask.py:41,48`; `agenttalk.py:57`).
- **What happens:**
  1. A `-b -t 600` hook on `before_llm` is running.
  2. `X ctl stop` is sent. Every waiting `ask` and `listen` gets no reply until the hook ends.
  3. Under a kernel `kill`, SIGKILL comes after 5 s, so those callers never get exit 3.
  - The same gap after `ctl cancel`: `run_capture` (`proto9/lib/base/req/aoscaller.py:67-104`) checks `cancel` only after `Popen`. A cancel that lands during a `before_tool` hook still starts the tool, for up to about 30 ms.
- **Confidence:** verified by reading.

### L2. `tools call` sends no `tool` event when the tool cannot be called
- **Spec:**
  - `proto9/spec/agent/tools-call/main.md:35`: "Follow the same path as a model call … → run → `tool` event. Skip or add no steps."
  - `hook-tool.md:56`: "When the tool cannot be called … `tool` has `"ok"` false and `"exit"` null".
- **Code:**
  - `agenttools.py:194-195` returns exit 1 before the `fire('tool', …)` at `:198`.
  - The model path does fire the event in this case (`agenttools.py:131-138`).
- **What happens:** a tool whose target was deleted is called through `X agent tools call t`. It exits 1, and hooks on `tool` never hear of it.
- **Confidence:** verified by reading.

### L3. `history set` keeps `calls`, `ids`, `from` and the tool keys, so the new entry is not plain text
- **Spec:** `main/ctl.md:81`: "`set <line>`: replace that entry; … The new entry is plain text."
- **Code:** `agenthist.py:115-116` replaces only `text` and drops `media`.
- **What happens:**
  - `history set 4` on `{"role":"assistant","text":"","calls":[…]}` keeps the calls.
  - The next llm call still sees a tool-call entry.
  - The same applies to `"ids"` and `"from"`.
- **Confidence:** verified by reading.

### L4. A quoted one-argument message that starts with a known flag is parsed as that flag
- **Spec:** `main/detail.md:16`: "Quote the whole message as one argument … The `-t` inside one argument is not a flag."
- **Code:** `proto9/lib/base/aosargs.py:28-37` (`parse_words` uses argparse `parse_intermixed_args`), called from `agentcalls.py:117` and `agent-src` ask.
- **What happens:** argparse matches the prefix `-k` or `-t` of one argv word even when the word contains spaces. Tested with Python 3.14 argparse and the same flags:
  - `X agent ask "-k is it done?"` gives exit 2, "unrecognized arguments".
  - `X agent ask "-t2 bug: fix it"` gives exit 2, "invalid float value".
  - Related: `allow_abbrev` is left on, so `--q` and `--fro /x` are taken as `--queue` and `--from`. A bare `-5` is taken as a word, not refused as an unknown `-` word (`main.md:23`).
- **Confidence:** verified by running a snippet with plain argparse. `L.AP` changes only error handling.

### L5. A save can be overwritten by an older snapshot, so "the last save" may not be the last state
- **Spec:** `main/restart.md:37`: being cut off counts as stopping "at the moment of the last save".
- **Code:** `agentsave.py:37-51`. The snapshot is built under `self.cv`, but written later under a separate `save_lock`, with nothing ordering the writes. `save()` is called from the socket threads (`agentcalls.py:26`) and from the loop thread (`agentround.py:42,115,203,214`; `finish`).
- **What happens:**
  1. The loop takes its snapshot (A) after a tool result.
  2. A `say` thread takes a newer snapshot (B) and writes it.
  3. A is written last.
  - A kill -9 now restores a state without the `say`'s id. That id is then "unknown" to `listen`.
- **Confidence:** verified by reading. The race window is small.

### L6. compact's `compacting` status line comes straight after line 1
- **Spec:** `compact/main.md:43`: "…paused, with an extra `compacting` line after the second line".
- **Code:** `agent_state.py:93-94` appends it right after line 1.
- **Note:** `impl.md:21` lists `compacting` first among the lines after line 1, so the spec pages disagree. Fix one of them.
- **Confidence:** verified by reading.

### L7. `goal set` quietly skips its hook or tool when the name is already taken
- **Spec:** `goal/main.md:44`: "Also register one notify hook and one tool".
- **Code:** `proto9/lib/agent/goal/agentgoal.py:38-43`, with `if name not in hs` and `if 'goal_done' not in self.tools`.
- **What happens:** a user tool named `goal_done` already exists. `goal set` exits 0 and sends `goal_set`, but the model's `goal_done` goes to the other program.
- **Confidence:** verified by reading.

### L8. `compact_auto` breaks on an agent path that contains a blank
- **Spec:** `compact/impl.md:15`: it calls `X agent compact`. This is an impl page.
- **Code:** `proto9/lib/agent/compact/compact_auto:14,28-29`: `set -- $(python3 …)` splits the path into words.
- **What happens:** for X = `/home/u/my agents/a1`, `aos req /home/u/my …` fails.
- **Confidence:** verified by reading.
