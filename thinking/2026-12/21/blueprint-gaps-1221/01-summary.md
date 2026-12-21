Opus's summary for fable (blueprint-gaps-1221): what the blueprint tool does today, what aos offers for teardown and wiring, the fixed constraints, and the design questions; built from collect-code.md and collect-reqs.md.

# 01 summary for the designer

← [README](README.md)｜facts with line refs: [collect-code](collect-code.md), [collect-reqs](collect-reqs.md)

## Goal and what he approved

Fill four gaps in `proto9/tool/blueprint/` (`aos-blueprint show|build|read`): **teardown, task parameters, wiring (mail, timer, goal), tests**. Why (token-cost-1219 tree.md:60-65): a throwaway team must be built from a blueprint, handed a real task, report back, and be torn down; today the blueprint is a fixed file, build never removes, and sending the task and collecting the report is done by hand.

Approved names (12-20, 「按推薦」): `aos-blueprint destroy` and `--var name=value` (Terraform's words). **Any other new user-visible name stops the line** (we must ask him). Reusing an existing aos word with its existing meaning (e.g. the request words `timer`, `goal`, `mail`, the file `timers.json`) is not a new name, but say so explicitly for every name the design adds. Out of scope: read-back showing which kernel a proc is bound to.

House rules: the tool is the AI-facing base layer: explicit parameters, one function one job, no guessing, KISS ("write what it does; a given value is used literally"). Python stdlib only; code files ≤ 900 lines / 24 KB, lines ≤ 200 chars; output English; exit 0 ok / 1 stopped part way / 2 bad use or check failed (as today).

## What the tool does today

- A blueprint is a Python file: `blueprint({id: proc(target, cwd=, env=, env_set=, ext_add=, ext_rm=, procs=)})`, `src(name, base, system=, llm=, tools_*, hooks_*, ext_*)` (own source folder written to `<--src>/<name>`), `ref('a/b')` (another proc's root, only inside `env_set`). Frozen dataclasses; arguments validated at call time.
- `load()` runs the file with `runpy.run_path` (no init_globals, argv untouched): **no way to pass anything in** except the environment. CLI rejects any positional word starting with `-`.
- `show`: prints the plan (src lines, then `aos req <k> kernel exec --name id [--cwd] [--env N=...] target`, then `aos req <x> [level] ext add|rm name`), touches nothing.
- `build`: check everything first (root kernel answers, targets, cwds, env names, --src); any problem → nothing done, exit 2. Then write src folders (temp + rename; existing → compare only), then level by level `kernel ls -j`: missing → exec; running → `there` (+ `differs` lines); stopped/sleeping → stop (exit 1); same id but `kind=add` or other target → "not the blueprint's": report, no ext, nothing under it built. Never changes or removes anything, so it can be re-run. Results per line: `done | there | differs`.
- **No record of what build made**: no file, no mark. Identity of an existing proc = `kernel ls -j` row with `kind=exec` and same target.
- Proc root = `<root>/kernel/procs/<id>/kernel/procs/<id2>`.
- Sizes: biggest files ~14 KB / ~300 lines each; room to grow.
- Tests: only `test/base/blueprint-link.sh` (imports `src()`/`make()`, no kernel). No test runs the CLI, build, show or read. Harness style: `. decl/lib.sh; init; t NAME RC OUT ERR cmd…; finish`; booting a scratch root is done per harness (`aos-boot`, `trap aos-shutdown`). Registered in the `HARNESSES` list of `proto9/test/run` (that file is currently held by another line; one line to add later).

## What aos offers

- **Teardown**: `kernel rm --kill <id>` = stop (TERM, 5 s, KILL; 20 s for one carrying kernel, which first stops its own children), drop from the list, **rmtree the instance folder including everything under it** (conversation, mail, logs, children's roots). The only one-step teardown. `kernel kill <id>` only stops (folder and list entry stay). `kernel rm <id>` alone refuses exec'd procs. A `kind=add` entry under it is only a link: removing deletes the link; the target is sent `ctl stop`.
- **Mail**: `aos req <X> agent mail send --to <R> [--topic T] [-j] [title]` (stdin = title line + body). Sender is always X; a script cannot be a sender. `lib/agent/mail/mail-put <R>` takes a full JSON with any `from`, but is not in `bin/`. Mail to a stopped agent is kept. Replies go to `reply_to` if set, else `from`. Read with `agent mail ls|show`.
- **Timer**: `aos req <X> agent timer add [--name N] (--every D|--after D|--at T) -- <program> [argv]` (a program, not a request; `$AOS_HOME/bin/aos req … agent say …` to poke someone). `timer ls -j`, `timer rm`. **Declarative**: a source folder's `agent/timer/timers.json` (`{name: {run, every|after|at, missed, timeout, stdin}}`) is applied on every start; this is the existing file, written by nobody today.
- **Goal**: an agent-level ext: `agent ext add goal` (already expressible as `ext_add={'agent': ['goal']}`), then `agent goal set <text>`; `goal` prints it. Setting does not start a turn by itself (not run-tested); `agent say` / `agent ask -t S` hand a task in directly.

## Questions for you

1. **destroy, what and how.** Without a record, what may destroy remove, and in what order? Candidates: each proc of the blueprint that is "the blueprint's" (exec + same target), leaves first or top-level `rm --kill`; what if a proc to remove holds children the blueprint does not list (user's own), or a `kind=add` link, or is stopped; what if the blueprint's top proc is shared (blueprint only adds under an existing kernel). Does destroy remove `src()` folders under `--src`? Does it undo `ext_add` on procs it does not remove (build never undoes)? Re-runnable like build (already gone → `there`/`gone`)? Check-first, nothing-done-on-problem like build? `show` for destroy?
2. **--var.** How a blueprint reads a value (an accessor in `aos_blueprint`? its name would be new: say if you think `var()` is covered by the approved `--var`); missing value / default; a `--var` the blueprint never reads; values are strings; can show/destroy take `--var` too (they must see the same tree).
3. **Wiring.** How a blueprint says "mail this", "this timer", "this goal", and how build applies them idempotently (re-run must not send the task twice). Who is the mail sender (a script cannot be one)? Timers: per proc via requests, or via `src()` writing `timers.json`? Where do reports go back to? What `show` prints for them. Minimal set that serves the throwaway team; leave out what is not needed.
4. **Tests.** Which harness(es), what cases (show/build/destroy/--var/wiring/re-run/error paths), with which shipped sources so no real model is called (`src/human`, `src/fsm-text` with the fake llm in `src/llm`).
