Fact brief for sol (agent state side, feeds the agent-top design) of line agent-ops-1222.

# Facts: what an agent exposes about itself (for a top/ps view)

Read `thinking/2026-12/22/agent-ops-1222/work/facts-brief-common.md` first. Output: `thinking/2026-12/22/agent-ops-1222/work/facts-agent.md`.

Files: `proto9/spec/agent/` (readme.md, index.md, impl.md, tokens.md, timeout.md, park.md, hook.md, and the folders goal/, mail/, attention/, eca/, timer/: their readme.md and main.md), `proto9/lib/agent/agent_state.py`, `proto9/lib/agent/agentusage.py`, `proto9/lib/agent/agentctl.py`, `proto9/lib/agent/agentsave.py` (only to name the save.json fields), `proto9/src/eca-kernel/` (list it, read its readme or main), and `proto9/spec/llm/` (list it; find any usage ledger or cost record).

Questions:
1. `agent status`: every possible first-line value (idle, busy, …) and what the detail lines can say; which files (`agent/state`, `agent/status`) mirror it and when they are written.
2. "How far along": what tells what an agent is doing now: goal (text, status, nudges), the message being answered, round count, queued messages (`ask --queue`, `say`), parked rounds.
3. "Waiting on whom": anything recording that an agent waits on another agent or on a person: pending asks it sent, mail it sent awaiting a reply (does mail have re/thread fields?), parked rounds waiting on llm, attention.
4. "How much spent": `agent tokens` fields; per-agent usage in save.json; eca agents' `eca/usage.jsonl` (fields); eca-kernel limits and usage; any money figure anywhere.
5. Events an observer could follow without polling: the hook events list (names, when fired, what content), the `llm` event after each model call.
6. Cheap reads: what can be learned by reading files under a proc folder without sending a request, vs what needs a request.
7. Differences between kinds: fsm agents (agent ext only) vs eca agents (eca-claude, eca-agy: `eca/` folder, session.json): what each exposes that the other does not.
