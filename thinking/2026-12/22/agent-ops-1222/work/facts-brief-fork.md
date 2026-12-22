Fact brief for sol (agent contents side, feeds the agent-fork design) of line agent-ops-1222.

# Facts: what an agent consists of and what can be copied (for fork)

Read `thinking/2026-12/22/agent-ops-1222/work/facts-brief-common.md` first. Output: `thinking/2026-12/22/agent-ops-1222/work/facts-fork.md`.

Files: `proto9/spec/agent/source.md`, `from.md`, `ext.md`, `index.md`, the folder `proto9/spec/agent/compact/` and `proto9/spec/agent/llm-self/` (readme/main), `proto9/lib/agent/agentsave.py`, `proto9/lib/agent/agentsrc.py`, `proto9/spec/proc/portable/` and `proto9/spec/proc/updatable/` (all), `proto9/spec/proc/kernel/rename.md`, `proto9/spec/proc/kernel/exec.md`, the source folders `~/repo/aos-comp-wsl/fsm-sol/` and `~/repo/aos-comp-wsl/fsm-astra/` (list both, compare file by file), `proto9/src/eca-claude/` (list; read meta and anything about session), `proto9/spec/agent/eca/` (readme/main; anything on session, resume).

Questions:
1. Source vs instance: what an agent source folder holds, what an instance (the proc folder) holds, how an instance is made from a source.
2. Every top-level field of `agent/save.json` (see the key list in live-snapshot.md): meaning, and whether it changes as the agent works (history, system, tools, hooks, goal, original, groups, known, answers, heard, usage, mail, n…).
3. Which of those an agent "learns" while working (changed by itself or by others after start) vs fixed at start. Include compact summaries, `system set`, `tools add`, `hook add`, timers, ext added.
4. eca agents: what the `eca/` folder keeps (session.json, claude/, a2a/), where the CLI's own session lives (path pattern only; do NOT read login or credential files), and whether spec or code mentions resuming or forking a CLI session.
5. What ties an instance to its place: absolute paths, proc id, sock paths stored inside save.json or meta files; what portable and updatable say about moving or copying an instance, and `src diff` / `src merge`.
6. fsm-sol vs fsm-astra: the actual differences (the 12-21 sol was made by copying astra's source folder and changing a few lines).
7. Any existing copy/clone/fork word anywhere in these specs (grep-like: say where, or "not found").
