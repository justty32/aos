This brief records what an aos agent starts with, what it keeps, and what the specs say about copying it.

## 1. Source and instance

Agent spec paths start at `proto9/spec/agent/`; Python paths at `proto9/lib/agent/`. Snapshot means `live-snapshot.md`.

- `source.md` (Folder layout, Which extensions the source carries): S is runnable; `S/agent/` holds read-only llm, timeout, system, tools, hooks and timers. Per-level metas declare extensions. No source cwd. `agentsrc.py` (`load_source`): role JSON can seed system and history; tools and hooks register paths.
- `proto9/spec/proc/kernel/main.md` (exec, Where instances live): exec runs S without argv, with `AOS_PROC_SELF=K/kernel/procs/<id>` and `AOS_KERNEL=K`. `src` points back to S (`source.md`, Starting as an agent). `agent.py` (`run`) applies defaults, then restores saved values over them.
- Snapshot (proc folder shapes, a proc log): sockets, state and metas; `agent/` holds status, save, mail/spool, timers and sometimes media. Some procs have log or `eca/`. Fable's log shows history restored.

## 2. Every observed save.json key

Snapshot (save.json top-level keys and sizes); `agentsave.py` (`SAVED`, `save`, `group_out`, `restore`).

| Key | Meaning and when it changes |
|---|---|
| `n` | Message counter; advances on acceptance (`agenttalk.py`, `say1`). |
| `llm` | Model program and argv; `llm set` (`main/llm.md`, llm). |
| `llm_timeout` | Per-call override, null for default; source or `llm timeout` (`timeout.md`). |
| `system` | Source prompt, replaced by `system set` (`main/ctl.md`, system). |
| `history` | Conversation; rounds, edits, clear, compact (`main/ctl.md`, history and system; `compact/main.md`). |
| `tools`, `descs` | Targets with optional argv and description overrides; add/rm (`main/llm.md`, Tools; `agentsrc.py`, `tool_jsons`). |
| `hooks` | Event/name to target, mode, timeout and optional argv; add/rm (`hook.md`, Registering hooks; `agentsrc.py`, `hook_words`). |
| `goal` | Text, state, limits and counts; set/done/clear/remind (`goal/main.md`). |
| `cwd_set` | Proc cwd override; `cwd set` (`main/restart.md`, Carry on from the instance). |
| `usage` | Last usage and lifetime counters; calls update them; compact/clear reset last (`tokens.md`, agent keeps last and total). |
| `mail` | Next number and incoming/outgoing records with seen flags; send/receive/show/rm (`mail/agentmail.py`, `MailMixin`). |
| `original` | Baseline for llm, timeout, system, tools and hooks; first start or merge (`agentfollow.py`, `base_of`). |
| `groups` | Running, stalled, parked and retry-queued rounds; ids, history indices, order, reason and any timeout mark. Changes as rounds advance. |
| `inbox` | Accepted messages not in a round; changes on accept/take. Restored inbox joins a stopped round. |
| `known` | Known message ids; acceptance (`agenttalk.py`, `say1`). |
| `answers` | Id to exit code and text; answer/cancel (`agentround.py`, `finish`). |
| `heard` | Ids with fetched replies; listen (`agenttalk.py`, `listen`, `listen_next`). |

## 3. Changes after start

Section 2 distinguishes work state from defaults editable via setters, `tools add` and `hook <event> add`. Compact replaces old history with one summary, leaves system and keeps no separate state (`compact/main.md`, Replacing with the summary; snapshot fable log). Timers persist separately (snapshot `agent/timer/list.json`); add/rm and runs change them; `S/agent/timer/timers.json` applies by name each start (`timer/main.md`, Hooking up to agent). Ext add/rm persists in instance metas, not S (`ext.md`; `proto9/spec/base/ext/main.md`, The list in the instance). Exec env overrides stay fixed (`proto9/spec/proc/kernel/exec.md`, exec --env).

## 4. eca files and session

`proto9/src/eca-claude/` metas list agent/eca, llm-self at agent level and eca-a2a at eca level; `agent/llm` uses `eca-llm claude`. No source session. `eca/ecalib.py` (`read_session`, `write_session`): `X/eca/session.json` keeps `{cli, session}` for the matching CLI (snapshot: argon). `eca/as-eca.md` (Where eca's things are): `.exec`, no eca socket, usage/steps/guard. `eca/claude/main.md` (Where claude's things are): generated settings and optional memory in `eca/claude/`. `eca/eca-a2a/{events,impl}.md`: settings, bounded events, lock and waiting state in `a2a/`.

`eca/claude/{session,impl}.md`: transcript at `$CLAUDE_CONFIG_DIR/projects/<project>/<id>.jsonl` (default `~/.claude`, project usually from cwd); aos does not copy it. Continue the session or start a new one with recap if lost. `eca/ecaargv.py` (`turn_argv`, `screen_argv`): Claude `--resume`, Codex `resume`, pi id in `X/eca/pi-sessions`; `eca/ecaagy.py` (`turn`): `session/resume`. CLI session fork not found in these files or `eca/main.md`.

## 5. Place, moves and source updates

`agentsave.py` (`kept_paths`): folds install paths in llm executable, tool/hook targets, cwd override and base to `$AOS_HOME/`. Other paths and content stay literal (e.g. speaker paths, `from.md`). No dedicated proc id/socket in save keys or shown metas. `eca/ecaargv.py` (`mcp_argv`) writes the endpoint into generated config. Sockets open at runtime (`agent.py`, `run`); llm-self supplies current endpoints, saves nothing (`llm-self/readme.md`, Main). Rename changes a stopped/sleeping exec proc's id/folder, not contents or recorded cwd/env (`proto9/spec/proc/kernel/rename.md`, Details).

`proto9/spec/proc/portable/main.md` (What portable promises, Found again): same-machine stopped-tree/install move and rename; no call claims a stopped instance. `proto9/spec/proc/updatable/main.md` (The three-way rule, src diff, src merge): diff previews; merge takes source-only changes, keeps local edits/conflicts, advances base except failed takes. Never automatic; history and mail stay.

## 6. fsm-sol vs fsm-astra

`~/repo/aos-comp-wsl/{fsm-sol,fsm-astra}/` (listings and files): same agent meta (`goal`, `compact`, `tools-call`). Astra root meta maps `.exec`; its `.exec`, `mail_notify` and nine tools are `$AOS_HOME` stubs. Sol has no mapping and uses absolute install symlinks: tools `index_view`, `json_get`, `json_ls`, `list_dir`, `mail_ls`, `mail_send`, `mail_show`, `now`, `read_file`, plus Sol-only `write_file`. Astra alone has `agent/compact_at` (`80000`). Both llm files use openai-text, same URL/timeout; Sol uses absolute path and `chatgpt-gpt-6.1-sol-high`, Astra `$AOS_HOME` and `chatgpt-gpt-6.3-astra-high`. `agent/system.md`: Sol polishes specs and writes to task paths; Astra reviews code, writes only in review scratch and replies in Traditional Chinese.

## 7. Copy/clone/fork terms

`proto9/spec/proc/portable/main.md` (The source folder, What does not move): `cp -r` of a portable source; copying the external CLI store. `proto9/spec/proc/updatable/main.md` (Items and the base): copied defaults. `source.md`: not-yet-running copy. `eca/claude/session.md`: aos does not copy transcripts. Instance copy/clone/fork command not found in specs read or snapshot kernel help.
