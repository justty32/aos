Brief for fable (design of compact-fix-1221): what is verified about "agent compact sometimes hangs", the current mechanism, the six asks, and the constraints; English because an agent reads it.

# 02 Brief for fable: compact-fix-1221

## What the user approved (12-21: 「派，照正規流程修 compact」)

1. An overall compact deadline. Today waiting for the pause, `before_llm` hooks, the screen gate in `llm_begin`, and serialization are outside the llm time limit. When the bound runs out, say clearly where it was; history untouched; the prior paused state restored.
2. Synchronous self-compact deadlock: a tool or a blocking hook inside a round asks its own agent to compact and waits. Either refuse clearly, or schedule it between steps with an accepted reply.
3. `ctl resume` during compact breaks exclusivity. Compact's hold must not be released by resume. No second model call may start during the summary.
4. Caller timeout is not cancellation (already spec). Make it visible in status and messages so it is not taken for a hang.
5. The wca forced-compact warning always says "was compacted". Split: succeeded / failed / nothing to compact.
6. Status while compacting: phase (waiting for pause, hooks, screen gate, model, commit) and elapsed time.
- Optional: `wcllmtext.cut` quadratic sum -> linear (pure implementation, no design needed).

## Verified facts (sonnet read the code; table in 01-核對.md)

- Flow, `agentcompact.py` `compact()`: under `cv` refuse if `compacting` ("one is running already") or stopping; set `compacting`, `compact_ev`, `was_paused = self.paused`; then `self.ctl('pause')` with no timeout: it sets `paused=True` and loops until `state == 'paused'`, failing only on stopping or "resumed (by someone else) before it came to a stop". Then `compact1`: pick range, deepcopy; `gate('before_llm', …, compact=True)` (each blocking hook has its own `-t`, default 60 s; hooks run one after another); `llm_begin('compact')` waits with no deadline while `screen_opening` (eca opening its screen); `run_capture(..., timeout=llm_limit)` — the only bounded step (300 s; a declared eca 10800 s; wca adapter 240 s inside); then under `cv` compare and replace history; emit. `finally`: `compacting=False`; if not `was_paused` and not stopping, `paused=False`; update status; save.
- `ctl stop` sets `compact_ev`, which cancels the model call (run_capture `cancel=`). There is no other cancel of compact; a caller that disconnects does not cancel it (spec: "finish anyway").
- Rounds: `agentround.py` loop waits `while paused or nothing queued`; `step()` (called at round start and before each tool) waits `while paused`. Neither looks at `compacting`. `ctl resume` just sets `paused=False`. So a resume after compact's pause succeeded lets a round start and call the model beside the summary. Spec main.md even says: "A ctl pause from someone else during compact cannot be distinguished … so still resume."
- Self-compact: a tool (300 s limit; for an eca the CLI runs its tools, so the bound is the llm limit, up to 10800 s) or blocking hook (default 60 s) that calls `aos req <own root> agent compact` and waits: compact waits for a stop between steps, the step waits for the tool. It breaks only when the tool/hook is killed by its limit; then compact goes on. Not permanent, but long.
- Who is calling: a request is argv + stdin over an AF_UNIX socket (`aosserve.py`, a thread per connection). No identity: no SO_PEERCRED read today, `--from` is not checked. Tools get `AOS_AGENT_SELF` in env; hooks do not. A caller's pid could be read with SO_PEERCRED for a direct unix-socket caller (not through a relay or a peer machine); the agent tracks its running children (`self.children`, pids of tools, hooks, the llm call) — a caller descending from one of them is inside this agent's round. (An eca's CLI tools and its MCP server descend from the llm child.)
- Callers today: the `agent compact` request; `agentwca.wca_compact_retry` (daemon thread, on webchat-llm exit 6, calls `compact(0, FORCED_NOTE)` then `ctl retry`); shipped hooks `compact_auto` (notify hook on `llm`; hook default `-t 60`; notify hooks share one worker, so a long compact delays other notifications) and `compact_idle` (sets a timer `-t 600`).
- Status: `agent_state.update_state`: line 1 idle|busy|paused|stopping (paused while compacting, since it is a ctl pause); then a bare `compacting` line. Spec: agent main says what follows line 1 is not specified; `spec/agent/impl.md` "agent status" lists the lines (`compacting`, `waiting:`, `parked:`, `warning:`). A `status` event fires only when line 1 changes.
- Related limits/precedents: `ctl pause -t S` returns 3 when S runs out and the request stays; `ask` waits at most 600 s without `-t`; `X agent llm timeout [<s>|default]` (also `S/agent/llm-timeout`) sets the per-call model limit, which compact's call shares.
- wca warning: `agentwca.py` warns `wca: a turn was over the page limit and was compacted (forced)` regardless of rc or "nothing to compact"; rc/text only reach the log.

Dropped from the peer's report: "compact_auto waits 600 s" (that is compact_idle); run_capture reap without timeout (hypothetical, D-state only; out of scope).

## Constraints

- KISS; each layer reports only its own result. Program output English. Interfaces designed for AI callers first: explicit, small, orthogonal, no hidden magic.
- Spec English is the source of truth (`proto9/spec/agent/compact/{main,main-detail,impl}.md`, `spec/agent/impl.md`, `spec/agent/main/ctl.md`, `spec/agent/wca/*`). Implementation numbers belong in impl.md.
- **Any new user-visible name** (new flag, request word, conf key, file under S/ or X/) must go to the user with options and a recommendation; we do not name it ourselves. Prefer a design that needs none; if one is unavoidable, give 2–3 options and your pick, and design the rest so the work can go on either way.
- Changing the meaning of an existing word follows the Unix/C precedent and needs no question (but say what changed).
- Tests must be deterministic (barriers, not sleeps); a fake llm exists.

## What I need from you (keep it to about 2 pages)

1. Deadline: what is bounded, default value and where it lives, whether it derives from existing limits (e.g. the llm limit) or needs a name; what the reply and exit code say when it runs out in each phase; how the pause it asked for is withdrawn (a pause someone else asked for stays), and history/paused restored.
2. Self-compact: refuse or schedule; how it is recognized (or why it need not be); the reply text and exit code; what an eca CLI tool sees.
3. Resume vs compact: compact's own hold separate from `paused`; what `ctl resume` (and `ctl pause`, `retry`, new messages) do during compact and what they reply; what changes in the sentence of main.md quoted above.
4. Caller timeout: what status and the "one is running already" reply show.
5. Status line format for the phases and elapsed time (exact text).
6. wca warning: the three texts.
7. Spec diffs in outline (which file, which section, one line each) and the test cases you expect.
