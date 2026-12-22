Task sheet for step 3 of line agent-ops-1222 (a `round:` line in `agent/status`, `at` on held messages): spec, code and test, one sol each.

# Step 3: what a busy agent is doing now, and since when it holds each message

Read first: `thinking/2026-12/22/agent-ops-1222/design.md` §2 item 2, `plan.md` step 3, `work/facts-agent.md`. Rules: `proto9/spec/impl/` (spec English only; code 900 lines / 24 KB a file, 200 chars a line). **Write only your own files, and change no line you do not need**: no comment rewording, no message changes, no restructuring. Do not touch `~/aos/run`. You run no tests; opus reviews, a sonnet runs them.

## What it means (all parts follow this exactly)

- While a round runs, `agent/status` has one more line after the first: `round: <ids> <phase> since <UTC> step <n> [deadline <UTC>]`.
  - `<ids>`: the round's message ids, comma-joined (no spaces).
  - `<phase>`: `llm` (the model call), `tool <name>` (a tool call; `<name>` as the model gave it, `?` if none), `hook <name>` (a blockable hook run inside the round, e.g. `before_llm`).
  - `since`: when this phase began, UTC `YYYY-MM-DDTHH:MM:SSZ`. `step`: 1 for the round's first phase, +1 at each new phase. `deadline`: since + the phase's own time limit (the llm limit, the tool timeout, the hook's timeout); left out when there is none.
  - The line is rewritten at each phase change and gone when the round ends. It comes before the `compacting:`, `waiting:`, `parked:` and `warning:` lines; compaction keeps its own `compacting:` line as today.
- Every accepted message (inbox entry, and the entries of a round) carries `at`: UTC `YYYY-MM-DDTHH:MM:SSZ` when the agent accepted it; it stays through the save. If entries already carry a time field, use it under the name `at` rather than adding a second one.

## sol A: spec

`proto9/spec/agent/` — find the section that defines the lines of `agent status` (grep `waiting:` and `parked:` under `proto9/spec/agent/`) and add the `round:` line there with the rules above; in the section that describes the inbox / held messages (grep `inbox` there), add `at`. Short, one rule per `###`, the files' own style. Answer with one line: files and sections.

## sol B: code (`proto9/lib/agent/`)

- `agent_state.py`: a method `set_phase(self, phase, limit=None)` that, under `self.cv`, sets `self.phase = {'phase', 'since' (epoch), 'step', 'limit'}` (step = previous step + 1, or 1 when `self.phase` is None) and calls `self.update_state()`; `update_state` adds the `round:` line (built from `self.round['ids']` and `self.phase`) right after the first line when `self.round is not None and self.phase`. Where the round ends (`self.round = None` in `agentround.py` `finish`), also set `self.phase = None`. Initialise `self.phase = None` where `self.round` is initialised.
- `agentround.py` `run_round`: `self.set_phase('llm', limit)` right after `limit = self.llm_limit()`; before `self.run_tool(r, c…)`: `self.set_phase(f'tool {name or "?"}', TOOL_TIMEOUT)` (import the constant from where `agenttools.py` gets it).
- `agenthook.py` `call_hook`: when `rnd` is true, `self.set_phase(f'hook {event}', h['timeout'])` before the run.
- `at`: find where an accepted message becomes an inbox/round entry (`agenttalk.py` `say1`, `agentround.py` `take`), stamp `at` there if no time is kept yet, and make sure `agentsave.py` keeps it (only if it filters keys).
Answer with one line: files changed, and anything you could not do.

## sol C: test `proto9/test/misc/p-round.sh`

Frame of `proto9/test/misc/p-top.sh` (boot a root, exec an fsm agent from `$H/src/fsm-text`, wait for `agent status`). For a model that takes time, write a small llm script into `$W` (read `proto9/lib/llm/fake-llm` for the request/answer format): it sleeps 3 s, then on the first call answers with one tool call to a tool the agent has (see `agent tools` / `fake-llm`), and on the next call answers plain text. Set it with `agent llm set <script>`. Send `agent ask --queue` in the background; then:
1. within 2 s `agent status` has a line matching `^round: \S+ llm since [0-9T:-]+Z step 1( deadline [0-9T:-]+Z)?$`.
2. later a line with `tool <name>` and `step 2`, then `llm` with `step 3`.
3. after the answer, no `round:` line.
4. a message sent while busy (`agent ask --queue` a second one) shows `at` in `agent/save.json`'s `inbox` (read with python3).
Answer with one line: file written, and any check you could not make work from the sheet.
