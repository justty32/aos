What aos has today (2026-12-23 working tree) that an "aos-C" translator could target or lean on.

Paths are under `proto9/` (`sp/` = `spec/`, `bp/` = `tool/blueprint/`). [S] spec, [C] code, [P] only a plan.

# A. Declarations and checking

- [S] A spec folder has `decl/`, `decl.json` (or dot forms); X fits Y when all required requires and checks pass; only exit codes are read (`sp/base/decl.md:11-16,133`).
- [S] A require is a shell command or JSON inst (`argv, envs, cwd, timeout_ms, optional`), env `AOS_OBJ`, `AOS_SPEC`, 2 s default (`decl.md:76-132`): anything a program can test. No types or schema; "should" rules stay prose (`sp/spec/writing-decl.md:13-17`).
- [S] "Aos ships no command that runs decl files" (`decl.md:149`). [C] Only judge: internal test tool `test/decl/checker/decl-check X --spec Y [--test] [-v]`: TAB lines `ok|fail|optional`, then `summary fits|does not fit … P passed, F failed…`; exit 0/1/2 (`sp/base/impl.md:15-17`).
- [C] `sp/spec/.exec <dir> [--same-as D]` checks page layout only: `ok`/0, reasons/1, `error:`/2 (`sp/spec/structure-run.md:20-28`).
- Requiring another spec [S]: sub-check `"$AOS_DECL_CHECKER" "$AOS_OBJ" --spec "$AOS_SPEC/../req"` (`decl.md:126`; cycles pass, `:140`); inherit = require parent whole, then add (`sp/base/main.md:38-40`); `$ref` `file#/pointer` in decl files; prose "see aos-spec/<path>"; version in folder name (`main.md:46-52`).
- Reverse (all instances fitting a def): **missing**. Domain records are unreliable by design (`sp/base/main.md:30`). Nearest: `kernel ls -j` + decl-check per proc; `lib/base/spec/aos_spec.py` finds a *definition* by name.

# B. Exec targets

- [S] `aos exec X [argv…]`: folder with exec metatable (`.exec`), or executable file; 127 none, 126 not runnable; meta `mapping` may redirect (`sp/base/cmd/main.md:105-112`, `sp/base/main-metatable.md:33-39`).
- [S] `kernel exec [--cwd D] [--name N] [--env K=V]… [--log F] [--ns …] <target>`: absolute path, no argv; adds `AOS_PROC_SELF`; last stdout line = proc id (`sp/proc/kernel/main.md:36-59`, `exec.md:11-33`). `exec --stopped` only registers (`exec.md:39`).
- Minimum proc [S]: `P/state` first line `running|stopping`; to take requests, `P/.sock` or `.in/.out` (`sp/proc/main.md:34-40`).
- Source folder [C]: `.exec` sh wrapper and/or `meta.json`, e.g. `{"ext":["agent","eca"],"mapping":{".exec":"$AOS_HOME/lib/agent/agent-src"}}`. Agent fields [S] (`sp/agent/source.md:30-62`): `agent/{llm,system,llm-timeout,tools/,hooks/,timer/timers.json,meta.json}`.
- **No TOML in source folders**; `worker.toml` (`source, model, tools, task`) is trial-only.
- Shipped `src/`: kernel, llm (lists only the `fake` model), fsm-text, fsm-image(-gen), eca-{claude,butler,kernel,translator}, human, meweb.

# C. Blueprint (`bp/`, not installed)

- [C] Input: a **Python** file calling `blueprint({id: proc(…)})` once: `proc(target, cwd, env, env_set, ext_add, ext_rm, procs, mail, goal)`, `src(name, base, system, llm, tools_*, hooks_*, ext_*, timers)` (a new definition from a base), `ref('a/b')`, `var('x')` (`bp/aos_blueprint.py:144-309`).
- `aos-blueprint show|build|destroy <file> <root> [--src D] [--var k=v]…`, `read <root>`; needs `AOS_HOME`.
- `show` only prints calls. `build` checks all, then adds only what is missing; reports `differs`, never changes; goal/mail only to procs it just started. `destroy` removes only matching empty procs and unchanged `src()` folders. `read` dumps the live tree as a blueprint (lossy: no `ref`, later llm/tool/goal changes).
- Check refuses (`bp/aos_blueprint_run.py:145-193`): no `bin/aos`, root kernel silent, bad `--src`, missing target/cwd, broken links, unset or bad `env`, `goal` without goal extension, goal/mail to a non-agent, silent sender. Load refuses bad args, unused/missing `var`, bad `ref`, conflicting `src`. No spec/decl check.
- Exit 0 done; 1 partial or kept something; 2 bad use/blueprint/check (`bp/aos-blueprint:25`).

# D. Quantities

- [S] Stat `{"format","value":{…}}`; snapshot adds `series, epoch, at` (UTC); unknown = `null`, never zero (`sp/cost/type/stat.md:7-27`). Ops answer `missing` (1) or `invalid` (2).
- Types: `cost.money/v1` (amount, currency; FX by caller's rate), `cost.time/v1` (to money by `cost.hourly/v1`), `llm.tokens/v1` (to money by `llm.price/v1`; refuses if any call's usage unknown). Concept `be-money` exists.
- **Conversion exists, data does not**: price and hourly rate have no producer (`sp/llm/costs/price.md:23`, `sp/cost/hourly.md:19`); no FX rates.
- [C] `lib/base/aos_stat.py` + `.scalar`/`.convert` programs in type folders; I found no installed command for them.
- llm ledger: `t, from, preset, model, in, out, sec, rc`; `llm tokens [--day]`; `llm readings llm.tokens/v1` (cumulative per caller+model, with `at`) (`sp/llm/kernel/tokens.md:16-64`). No money.
- `agent tokens`: last and total, unknown `-`; no per-call record (`sp/agent/tokens.md:38-62`). `attention ask` prints `cost {…}` per item.
- Limits (standard impl): `limits.json` rows `{cost, who, per, max, then}`, blocked = exit 5; only measured readings (llm: `running, calls, in, out, sec, stdin`; no money); forecast blocking not built (`sp/impl/std/limit/main.md:26-102`).

# E. Calls

- Target is a path: `aos req <X> <words>`; `aos call` picks request or exec (`sp/base/cmd/req.md:9-60`).
- `X agent ask [words|stdin] [-t S] [-k] [--queue] [--from R] [--image P]` (`sp/agent/main/main.md:25-37`, `lib/agent/agentcalls.py:96-125`): stdout = answer text, **no usage**; 0 ok, 1 failed, 2 usage, 3 accepted not done (last line = id), 124 withdrawn; default 600 s. Record: history, `agent tokens`, ledger.
- `S agent ask` (one-shot; `sp/agent/source.md:49-53`): text only, temporary; ledger `from` is `-` (duet report).
- `kernel exec` record: `kernel ls -j` (`id, kind, status, target, cwd, env names, since, pid, exit, ran`).
- `X agent goal set [-n N] [-m M]` (text in argv/stdin): asynchronous, no result; kept under `X/agent/`; adds a `done` hook and `goal_done` tool (`sp/agent/goal/main.md:37-75`).
- `llm call [preset] [--model M] [--from N]`: JSON on stdin, reply may carry `usage`; one ledger line.

# F. The pseudo-code

`if agent-bob-def.instance() == NULL then if agent-alice-def.cost<be_money>() > 100 USD then kernel-local-llm.req.exec(agent-cathy-def, system="quickly do something")`

| Token | Nearest today |
|---|---|
| `agent-bob-def` | a source folder path; no name lookup for sources |
| `.instance()` | **missing**; hand-match `target` in one kernel's `ls -j` |
| `== NULL` | **missing** as expression; blueprint does "not listed → exec" |
| `.cost<be_money>()` | **missing** for a definition; readings are per caller+model; a declared `cost.json` is read by nothing |
| `> 100 USD` | money `compare`/`.scalar` in code; no literal syntax, no price data |
| `if … then` | shell/Python only |
| `kernel-local-llm` | **missing** as a name; a kernel path (llm kernel does not exec agents) |
| `.req.exec(x)` | exists: `aos req <K> kernel exec <S>` |
| `agent-cathy-def` | none; `src('cathy', base, system=…)` could make it |
| `system="…"` | `agent/system`, `src(system=)`, `agent system set` (`sp/agent/main/ctl.md:114`); **not** a `kernel exec` option |

"quickly do something" reads like a task; tasks go by `agent ask`, `goal set` or mail, not `system`.

[P] aos-C = an agent network turning loose text/pseudo-code into an aos program, no fixed syntax (`thinking/2026-12/23/aos-direction-1223.md`; `direction-1223/agreed.md` Order 3).

## Not read / unsure

- Nothing run (read-only job); the tree has many uncommitted changes.
- Not read: `sp/proc/ns`, `sp/base/req`, `sp/cost/time`, most of attention, blueprint read/destroy bodies, and `sp/claim` (has `takes`/`returns` with `fits`/`schema`, `claim/function.md:13`: relevant to "functions").
