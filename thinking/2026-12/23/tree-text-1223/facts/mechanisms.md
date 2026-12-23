Facts from repo code and spec (nothing was run, no live tree read) on what could turn a live aos tree into text, for design line tree-text-1223.

Paths are under `proto9/` unless they start with `wf/` or `thinking/`. X = a node's folder. "(inferred)" = untested.

## 1. `aos-blueprint read` (`tool/blueprint/aos_blueprint_read.py`)
- Request: only `kernel ls -j`, root and running sub-kernels (:45, :61-64): id, kind, status, target, cwd, env names.
- Disk: `X/meta.json`, `X/<level>/meta.json` (`ext`, `ext-added`, `ext-deleted`) (:100-138); `X/agent/save.json`, only to compare `llm` with `original.llm` (:74-83); `<target>/agent/llm*` (:141-163); `isdir(X/kernel)` (:59).
- Prints Python `blueprint({...})` of nested `proc(target, cwd=, env=[names], ext_add=, ext_rm=, procs={})`; install paths as `$AOS_HOME/...` (:29-35, :65-94).
- Comments only: `kernel add` procs (:50-52); changed llm line, value withheld (:55-57); stopped/sleeping **kernel** (:58-60); unreadable level (:41-43). The last two also: stderr, exit 1 (`aos-blueprint`:119-125).
- Silently absent: status of a non-kernel proc (a stopped agent reads like a running one, :58-71); post-start tools, goals, timers (:8-9); system text, history, mail; env values; `--log`; the root's own line (:34-35).

## 2. Other views (none calls a model, by my reading)
| view | tells about a node | source |
|---|---|---|
| `kernel ls -j` | id, kind, status, target, cwd, log, env names, srv role, since, pid, exit (`-l`: id, status, target) | spec/proc/kernel/ls.md:29-55 |
| `aos-top` (`-j`) | ID, STATUS, AGENT, WAITS, GOAL, HELD, IN, OUT, optional WATCH. Reads state, meta, agent status, save.json (goal line 1, usage, inbox ids/from), eca session/busy/usage files | lib/proc/top/aos-top:29, 223; lib/proc/procview.py:121-190 |
| `agent status` | line 1 idle/busy/paused/stopping; further lines unspecified: round ids and phase, stalled, parked, warnings | spec/agent/main/ctl.md:64; lib/agent/agent_state.py:118-141 |
| `X src` | path of the source it started from, not what the source says | spec/proc/main.md:42 |
| `X src diff` | agent's llm, system, tools, hooks, ext against source and base (running only) | lib/agent/agentfollow.py:12, 66-107 |
| `S agent llm/system/tools/hook` | the **source's** defaults, read-only | spec/agent/source.md:20-28 |
| `aos-mount` | serves only child folders, `@state` and `meta.json` (≤64 KB) copies. `.sock`, `.exec`, facets, `.decl`, `@real` are links to the real node; history, mail, save.json only behind `@real` | tool/p9ft/README.md「看到的是什麼」 |

## 3. On disk, by kind
P = describes purpose? S = secrets or others' work? (my judgment)

| item | path | kind | P | S |
|---|---|---|---|---|
| run state | `X/state` | any | no | no |
| ext lists | `X[/agent,/eca]/meta.json` | any | kind | no |
| registry: targets, env **values** (0600) | `X/kernel/registry.json` | kernel | partly | **yes** (lib/proc/kernel/kernreg.py:2) |
| role link | `K/kernel/srv/<role>` | service | yes | no (aos-top:112) |
| log | `X/log*` | any | partly | maybe |
| llm, system, **history**, tools, descs, hooks, cwd_set, goal, usage, inbox, answers, original | `X/agent/save.json` | fsm, eca, human | **yes** | **yes** (lib/agent/agentsave.py:44, 63-83; goal/agentgoal.py:154) |
| defaults | `S/agent/{llm,system,tools/,hooks/,timer/}`, S = target | source | **yes** | may name key file |
| timers | `X/agent/timer/list.json` | agent | partly | argv |
| mail | `X/agent/mail/` (mailbox layout unchecked) | agent | partly | **yes** |
| attention | `X/attention/` | user | no | **yes** |
| CLI session id (transcript is outside X) | `X/eca/session.json` | eca | no | pointer |
| CLI usage, 0600 | `X/eca/usage.jsonl[.1]` | eca | no | tool inputs |
| claude memory, settings | `X/eca/claude/` | eca | maybe | **yes** (spec/agent/fork.md) |
| conf, models, presets, hooks, ledger | `L/llm/` | llm kernel | partly | key file names; never keys (spec/llm/kernel/key.md:18) |
| conf, state, hold, log, repo | `N/peer/` | peer | yes | **yes** (spec/other/peer/impl.md) |

Eca-kernel files unchecked; no dedicated purpose/description field for a node.

## 4. Cost
- `L/llm/ledger/<UTC date>`, one JSON line per `llm call`: `t, from, preset, model, in, out, sec, rc`, optional `cache_read`, `cache_write`, `sent:false`; no content (spec/llm/kernel/tokens.md:15-28; lib/llm/kernel/llmkledger.py:12-39).
- `from` = `--from`, else stdin `"agent"`, else `-`; not checked (llmkbase.py:58-67; spec/llm/kernel/main.md:116). An agent sends its endpoint path (lib/agent/agentround.py:148-149). One caller: filter rows on `from`.
- `llm tokens [--day]`: totals per model and caller for one day. `llm readings llm.tokens/v1`: all days (:33-60).
- No message or round id in a row, so one `ask` cannot be priced exactly (inferred: diff totals or a time window).
- Unknown = `in`/`out` null; `llm tokens` adds them as 0 (llmkledger.py:67-72); readings count them in `unknown`.
- eca: CLI usage goes to `X/eca/usage.jsonl` `{at,sec,kind,cli}` (spec/agent/eca/ledger.md:11-21), not the llm kernel (inferred), so ledger-only sums miss it. FSM agents keep last and total only (spec/agent/tokens.md:32, 62).
- Price: only an input format `llm.price/v1`; **no producer, no default** (spec/llm/costs/price.md:23). Conversion refuses unknowns.

## 5. `agent ask`
- `X agent ask [--queue] [-t S] [-k] [--from N] [--image P]` (lib/agent/agentcalls.py:96-101). Default `-t` 600 (agentbaseconst.py:21). stdout = answer.
- Busy: added before the next model call of the running round, **sharing its answer**; `--queue` waits for the round to finish and gets its own (spec/agent/main/main.md:57-59).
- Paused: accepted, sits in the inbox (inferred from lib/agent/agentround.py:25, 98-111); timeout withdraws it, or exit 3 if already taken.
- Waiting for the user: no state of its own; `user_ask` returns 0 and the answer comes later as a letter (spec/agent/attention/as-attention.md:58-60). A parked round (llm exit 3, e.g. human park) ends `ask` with 3 (spec/agent/park.md:19-33).
- Exit: 0 answered; 1 refused/cancelled; 2 bad use; 124 timed out, withdrawn; 3 taken, not done (last line = id), also failed llm call or agent stop (lib/agent/agentask.py:28-70).
- **It does enter history**: the question and the answer become part of the conversation. No flag avoids it.
- Without adding to X's context:
  - `L llm call --model M` with context you assemble (e.g. from save.json) (spec/llm/kernel/main.md:88-91).
  - `S agent ask`: a fresh throwaway agent from the **source**, knowing nothing X learned (spec/agent/source.md:49-53; lib/agent/agent.py:145-167). Its ledger `from` is probably `-` (inferred).
  - `aos-fork K ID NEW --apply --start`, then ask NEW: parent not written; creates a proc; eca needs `--recap` (spec/agent/fork.md:12-23).

## 6. `wf/tools/aos-refs`
- Lists places naming one proc's **absolute path** only.
- Scans tree files and links, registry sources, outside places (crontab, `~/aos/watch`, `~/aos/peer`, repos; `aos_refs_scan.py`:26), git places, own-uid `/proc` cmdline/environ (:252-291, :522-550).
- Output: classes llm, link, hand, restart, via, content, unknown (:24), `-j` adds a summary; mail/history/logs only counted (:32, :289). `--to NEW --do` **rewrites** llm lines and links. Exit 0/1/2 (`aos-refs`:12-17).
- Skips files >20 MB (:25) and `.git` (:230).

## 7. `thinking/2026-12/23/aos-c2-1223/` (UNFINISHED; being written during this read, stamps 12:39-12:46; not run)
- Works only on the scratch tree of the last `tree build` (`show.py` `current_env`), not any live tree. `.py` blueprints only; prose translator "not there yet (step 2)" (`build.py`:100).
- `tree show`: per node path, status, source lines of the input text, calls and tokens (llm ledger) or "kernel"/"no model", then drift since build. No purpose, mail, history, prices. eca usage is not in that ledger (inferred under-count).
- `tree back`: `aos-blueprint read` text plus a gap list: built text's letters and goals, `kernel add`, llm changes, stopped kernels, unread levels, a fixed "history, mail, goals in progress, running state, readings, env values, trust", and tools/timers/system "not looked at" (`back.py`:16-33).
