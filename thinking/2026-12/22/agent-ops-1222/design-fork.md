Section 5 of the agent-ops-1222 design (agent fork), split from design.md for size; read design.md first for the shared facts.

## 5. `aos-fork K ID NEW [--cwd DIR] [--recap FILE] [--apply] [--start]`

Preview by default; `--apply` creates the child stopped beside the parent; `--start` also starts it. The parent is never written or paused. The agent lib `agentfork` owns every field name; the kernel never opens `save.json`. A NEW over 56 chars is refused: `NEW.forking` must fit the 64-char id cap (`kernexec.py`).

1. `agentfork` reads the parent's `save.json` once (it is replaced whole) and refuses unless `groups` and `inbox` are empty: "wait or sleep it" (D8).
2. `K kernel exec --stopped --like ID [--cwd DIR] --staging --name NEW.forking` registers a stopped instance with ID's exec setup (target, cwd, env, ns, log), runs nothing, and marks the entry `staging`: `start` refuses it until `rename` publishes it (D7). The kernel learns nothing of agents. A null `cwd` stays null; a cwd inside ID's instance is refused.
3. `agentfork` writes the child's files from that one read.
4. `K kernel rename NEW.forking NEW` publishes it and clears `staging` (temp file, then `rename(2)`). A failed run leaves `NEW.forking`, listed but unstartable, for `rm --kill`.

- Copied: `system`, `history` with summaries, `llm`, `llm_timeout`, `tools`, `descs`, `hooks`, `original`, `cwd_set`, `n` (id high-water mark), level metas; media the copied history names, into `<child>/agent/media/` with `media[*].path` rewritten.
- Reset: `goal`, `mail`, `usage`, `groups`, `inbox`, `known`, `answers`, `heard`, log.
- Exported by each ext: timer definitions only (one-shots dropped, `last` and `cannot_call` cleared, each periodic `next` set to the first time after the child's start: `timerclock.py` needs `next`); `eca/claude/` memory, not generated settings; nothing else under `eca/`.
- Notice (D9): save key `forked: {"from","at"}` adds one line after the system text: "You are `<new>`, forked from `<old>` at `<t>`; its mail and open messages are not yours." One helper builds this effective system text for `run_round`, compact and `eca open`, so `system.json` sha checks agree. No history entry; survives compact; leaves the `agent system` item clean for `src merge`.
- `--recap FILE` (D10) drops the copied history and its media. FSM: `agentfork` itself writes one summary entry. eca refuses `history summarize` and `eca-llm` prompts only from the round, so the text is written to `P/eca/fork-recap.txt` (not save.json, which `agent.py` rewrites whole; not the 500-char `recap.json` of `ecaclaudellm.py`); `eca-llm` prepends it on the first fresh turn (no session id yet) and unlinks it once `session.json` is saved. `session.json` is never copied; an eca fork needs `--recap`; a provider without this path refuses.
- `--cwd DIR` also drops `cwd_set`. The preview flags tools and hooks differing from `original` and paths into the parent's instance.
