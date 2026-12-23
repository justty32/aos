Argon's revised stage-2 draft for aos-C (interface-first): contracts (a)-(e), Q1-Q9, Python subject, stages, and reverse.

# draft-argon

**Changed my mind (`l.`):** I dropped internal split steps from the Stage 1 Python source; source now states only preserved interfaces and invariants, and `(a)-(e)` form one contract set for both Python and aos-tree targets.

**Window's reading:** Putting `(a)-(e)` first matches `761` and `user.md` (AI-first explicit interfaces). Two pushbacks: (1) `wf/ws/impl/map.md` (`codemap`) lists only sizes, first lines, and top-level `def`/`class` names (no signatures, imports, or tests); treating it as a preserved interface would freeze internal helpers. Preserve CLI/public-export contracts + tests, then regenerate `map.md`. (2) `proto9/tool/blueprint` has no `decl/` today; Stage 1 proves CLI/`end-check` fit while `decl-check` is proved on aos procs in Stage 2 (and the compiler's own scratch agent in Stage 1).

Bins: **1** Format/promise (only Bin 1 uses "must"); **2** Open (`default / chooser / seen / test`); **3** Not yet; **4** For him (1-line why 1-3 fail).

## (a) Target interfaces and mechanical fit [Q1, Q2]

**Q1 model:** aos-C is layer 5 over Unix/base (`req`/`exec`/`decl`), classes (`proc`/`kernel`/`agent`/`user`), effects/limits/trust, and wrappers/starters (`768-777`). Core (`761`): compile UTF-8 text (syntax or prose `k`) via 1+ chained translators to an executable fitting a specified aos interface set (`aos exec`: executable file or folder with `.exec`/`meta.json`, `proto9/spec/base/cmd/main.md:105`; min proc = `P/state` + `P/.sock` or `.in/.out`). Honesty: refactoring an internal `.py` module alone emits no aos tree (`i/j`); Stage 1 targets `tool/blueprint`'s CLI while running the compiler itself as a scratch aos agent; Stage 2 compiles a real proc tree. Starter templates (`776`) are pre-tested aos-C sources fed into the same compiler (`direction-1223` ruling 7).

**Smallest form of (a)** (`target.json`, checked mechanically):
```json
{"target": "/abs/out", "kind": "py-cli|aos-tree",
 "specs": ["proto9/spec/agent/main"],
 "checks": ["decl-check $OUT --spec $SPEC --test", "end-check", "blueprint-cli.sh"],
 "bounds": {"max_lines": 900, "max_bytes": 24576}}
```
Mechanical fit today (`facts/machinery.md` A): `proto9/test/decl/checker/decl-check X --spec Y [--test] [-v]` runs `decl/` or `decl.json` with `AOS_OBJ`/`AOS_SPEC`, 2 s default, exit codes only (`proto9/spec/base/decl.md:11-16,133`), plus `wf/tools/end-check` and untouched test scripts. `aos_blueprint_run.py:145-193` checks targets/cwd/env/ext/mail, not `decl`.

**Bins for (a):** **Bin 1** -- exit codes (`0` pass, `1` fail, `2` bad use), `decl` env vars, `aos exec`/proc layout, `target.json` keys. **Bin 2** -- `758`'s 5 optional structures (`761`: no lint), extra checks, line/byte caps (`default`: `end-check` + named `decl`; `chooser`: source author; `seen`: `target.json`; `test`: pass alternate check list).

**Q2 making `758` pseudo-code real:** Five gaps (`facts/machinery.md` F): `agent-bob-def` (no def lookup), `.instance()` (no reverse search; scan `kernel ls -j` by target), `.cost<be_money>()` (unread `cost.json`, no def rollup, no price producer `proto9/spec/llm/costs/price.md:23`), `kernel-local-llm.req.exec` (llm kernel cannot exec agents; proc kernel does), `system="quickly do something"` (not a `kernel exec` flag; task belongs in `agent ask`/`goal set`/mail). Smallest fix: 3 read helpers (`def-find`, `def-instances`, `def-cost` returning `stat.md` snapshot with `at` and `null` when unknown) + proc-kernel `exec` + `agent ask`; keep the 5 structures optional (Bin 2).

## (b) Growing-node contract [Q1, Q3]

A compiler starts as **one agent** (`d`) and grows into a multi-agent tree only as sub-tasks split cleanly (`774`), keeping its outward contract fixed while internals change. Extends `proto9/spec/claim/function.md` (`takes`/`returns`/`touches`/`spent`) into an enforced envelope.

**Smallest form of (b)** (`node.json`):
```json
{"node": "compiler/root", "takes": "source.md+target.json",
 "returns": "out+compile.json", "touches": ["proto9/tool/blueprint/"],
 "never_touch": ["proto9/test/", "proto9/spec/"],
 "budget": {"wall_sec": 300, "tokens": 200000},
 "exam": ["blueprint-cli.sh", "blueprint-tree.sh", "end-check"],
 "trust": {"balance": 0, "cost_per_split": 1}}
```
**Bins for (b):** **Bin 1** -- contract fields, outward stability across growth, read-only `exam`/`never_touch` (optimiser never weakens its test), mandatory per-call record. **Bin 2** -- split trigger, program-vs-agent boundary, models/prompts, trust pricing and gating (`default`: 1 agent until wall/token/clean reading degrades; deterministic mechanics in plain scripts, judgment in agents per `user.md`; trust starts `0`, a split asks user; `chooser`: kernel/caller via decider; `seen`: `node.json` + `trust.json`; `test`: replace child tree behind same `node.json` and pass `exam`).

## (c) Compiler-network interfaces and Python subject [Q3, Q7]

Every internal boundary -- agent-to-tool (CLI/JSON), agent-to-agent (`req`/mail), or chained translator (`761`) -- uses one explicit report envelope so assumptions and refusals stay visible (preventing Duet's silent-wrong failures, `facts/trials.md`).

**Smallest form of (c)** (`translate --in req.json` -> `compile.json`):
```json
{"step": "py-reshape", "inputs": ["source.md"], "outputs": ["proto9/tool/blueprint/"],
 "span_map": [{"src": "source.md:2-4", "out": "aos_blueprint_emit.py:1-120"}],
 "assumptions": ["kept aos_blueprint.py as thin CLI entry"],
 "refused": [], "checks": {"end_check": "pass", "tests": "91/91"},
 "spent": {"tokens_in": 48000, "tokens_out": 2100, "wall_sec": 29}}
```
Refusal promise (Bin 1): if `never_touch` would be hit or prose is ambiguous, report `refused` with reason and exit non-zero without writing outputs.

**Bins for (c):** **Bin 1** -- `compile.json` fields, atomic refusal on ambiguity, JSON stdin/stdout for tools, chaining contract (step N output = step N+1 input). **Bin 2** -- sub-agent split (1 agent vs planner/editor/reviewer), models, prompts, retries (`default`: 1 agent calling `codemap`, `end-check`, test runner; `chooser`: node owner; `seen`: `compile.json`, `map.jsonl`; `test`: chain 2 translators and inspect merged `span_map`).

**Q7 Python subject on `repo-aos`:** Choose **`proto9/tool/blueprint`** (6 files, 1,577 lines; `aos_blueprint.py` 21.8 KB = 91% of 24 KB cap; 91 fast deterministic checks in `blueprint-cli.sh` [28 exact-output], `blueprint-tree.sh` [63], `blueprint-link.sh`; zero live-tree risk; directly improves reverse `aos-blueprint read`). `proto9/lib/webchat` (7 files, 1,338 lines, real proc + `fit` tests) bridges to Stage 2. Plain scripts run `codemap`, AST export checks, `end-check`, tests, and diff; agents do interface-preserving design and prose translation. Hazards (`python-structure-2`): `__file__`/realpath (106 repo files), flat `sys.path` (`aos_path.py` DIRS/PROGS), `src/*/.exec`, mode bits/shebang, `SourceFileLoader` monkeypatching in tests, import order (`aos_path` first).

**Interface-first Stage 1 source sample** (declares interfaces/invariants, not split steps):
```text
target: proto9/tool/blueprint (py-cli)
preserve cli: aos-blueprint show|build|destroy|read (exact stdout/stderr/exit)
preserve exports: public symbols imported by proto9/test/blueprint-*.sh
preserve runtime: flat sys.path via aos_path.py; +x and shebang on entry
invariants:
  - each .py <= 18 KB and <= 650 lines (margin under end-check 24 KB / 900 L)
  - 0 import cycles; every new file starts with a 1-sentence line
  - regenerate README.md file table and wf/ws/impl/map.md to match
never_touch: proto9/test/, proto9/spec/, proto9/install/
exam: blueprint-cli.sh, blueprint-tree.sh, blueprint-link.sh, end-check
refuse_if: any test relies on an unlisted private symbol
```
*Emits:* reshaped `.py` + `README.md` + `compile.json`. *Proves:* interface-preserving Python meta-programming under untouched tests. *Never touches:* tests, specs, install, `~/aos/run`.

## (d) Two directions: text to tree and tree to text [Q1, Q8, Q9]

Forward (`compile`) and reverse (`decompile`) share one contract whether source is syntax or prose (`h/i/j/k`).

**Smallest form of (d)**:
```json
// forward: compile <src> --out <root|dir> -> compile.json + compiled-from.json
{"from": "source.md", "sha256": "a1b2..", "at": "2026-12-23T12:00:00Z",
 "nodes": {"K/kernel/procs/p1": "source.md:2-5"}}
// reverse: decompile <root|dir> --format blueprint|prose -> view.txt + decompile.json
{"root": "K", "format": "prose", "text": "Kernel K runs 2 procs: ...",
 "provenance": "compiled-from.json",
 "omitted_live": ["pids", "sockets", "history", "timer_ticks"]}
```
**Bins for (d):** **Bin 1** -- (1) 4 minimum determinable items any source must yield (else refuse): target/kind, wiring/bindings, `never_touch`, acceptance checks; (2) `compiled-from.json` provenance; (3) round-trip promise = **semantic tree equivalence** (same procs, targets, cwd, env names, ext, wiring, passing identical `decl`+exam), not byte-identical text; (4) `omitted_live` excludes transient state (pids, `.sock`, chat history, timer ticks, caches). **Bin 2** -- syntax vs prose style, reverse format (`blueprint` exact code vs agent prose), round-trip cadence (`default`: prose-plus-keys forward, deterministic `blueprint` + optional prose summary reverse; `chooser`: caller; `seen`: `compiled-from.json`, `decompile.json`; `test`: `compile -> decompile -> compile` passes same `decl`+exam).

**Q9 Reverse gaps and proof:** `aos-blueprint read` (~170 lines, plain Python, `facts/machinery.md` C) emits hierarchy, target, cwd, env names, and ext changes, but **misses** `ref()`, `src()` diffs, `goal`, `mail`, `timers`, `var()`, runtime `llm`/`tools`/`hooks` edits, `kernel add`, stopped kernels, and provenance. Stage 1 proves reverse via `codemap` + interface summary of `blueprint/` and `aos-blueprint read` on the compiler's scratch kernel. Stage 2 closes top `read` gaps (`src()` diffs, timers, `compiled-from.json`) in plain Python (zero tokens); agent prose narration layers on top (Bin 2).

## (e) Five readings and text state [Q5, Q8]

The five readings (`e/f/g`) stay separate typed effects (`proto9/spec/cost/type/stat.md`: `{"format","value"}`, unknown=`null`, never `0`), never collapsed into one fixed score (`unfix-1223`). A pluggable decider (`csv-decider-1223`) reads them.

**Smallest form of (e)**:
```json
// readings.json
{"review_sec": {"format": "cost.time/v1", "value": 90},
 "money_usd": {"format": "cost.money/v1", "value": null},
 "tokens": {"format": "llm.tokens/v1", "value": {"in": 48000, "out": 2100}},
 "wall_sec": {"format": "cost.time/v1", "value": 29},
 "clean": {"mech_ok": true, "max_kb": 15.2, "cycles": 0, "review": null},
 "correctness": {"pass": 5, "n": 5, "at_least": 0.55}}
// decider stdin -> stdout (--decider-timeout 10s, failure => "hold")
{"ask": "winner", "a": "r1/readings.json", "b": "r2/readings.json"}
-> {"answer": "hold", "why": "money unknown; clean.review null"}
```
Machine state lives in `run.json`, `map.jsonl`, `compiled-from.json`; readable text state (`Q8`) is `C/compile/<run>/status`.

**Bins for (e):** **Bin 1** -- `readings.json` schema, `null` for unknown, Wilson lower bound `at_least` (5/5 -> >=0.55, `facts/trials.md`), decider wire format (`go_on`/`result`/`winner`, fail=`hold`), `run.json`/`map.jsonl`. **Bin 2** -- decider rules/weights, trust pricing, `status` layout/language (`default`: English, `hold` on missing reading, `money_usd=null` until price/hourly producers exist [`price.md:23`, `proto9/spec/cost/hourly.md:19`]; Chinese/gloss via `attention/standard.json`; `chooser`: user/kernel; `seen`: `readings.json`, `status`; `test`: swap decider executable without touching compiler).

**Q8 Literal Stage 1 `status` samples** (`cat C/compile/r1/status`, human- and agent-readable):
```text
[before] run=r1 node=compiler/root(1 agent) target=proto9/tool/blueprint trust=0
  src=source.md(sha a1b2) exam=91 tests+end-check state=ready spent=0tok/0s
[during] run=r1 node=compiler/root state=running step=py-reshape elapsed=14s
  spent=26k/900tok money=null changed=2 files last=blueprint-cli.sh(28/28)
[after]  run=r1 node=compiler/root state=done(hold:trust=0) elapsed=29s
  tree: 1 proc(compiler/root) out: 3 files(max 15.2KB, 0 cycles, end-check ok)
  correct: 1/1(at_least 0.05; 5/5=0.55) spent=48k/2.1ktok money=null review=?
  assumptions=1 refused=0 reverse=r1/view.txt next=user review or run 4x more
```

## Path, objection, and bins 3-4 [Q4, Q6]

**Q4 Ordered path** (all in `scratch`, runnable by him):
- **Stage 1 (S, 1-2d):** 1 compiler agent in `scratch` compiles interface-first `source.md` for `proto9/tool/blueprint`, runs untouched `blueprint-*.sh` + `end-check`, writes `compile.json`/`readings.json`/`status`, reverses via `codemap` + `aos-blueprint read` on its scratch kernel. Reuses `scratch`, `end-check`, `codemap`, `csv-decider-1223`, `aos-blueprint`. **Proves:** `(b)` single-node contract, `(c)` report/refusal + tool split, `(d)` prose -> Python + reverse view, `(e)` 5 readings + text `status`, partial `(a)` CLI/`end-check`.
- **Stage 2 (M, 2-4d):** Compile prose/blueprint into a 2-3 proc tree (`proto9/lib/webchat` or `blueprint` tree), gate with `decl-check --test`, close top `aos-blueprint read` gaps (`src()` diffs, timers, `compiled-from.json`), and do the first 1->2 split (editor + verifier) under fixed `(b)` spending `trust`. **Proves:** `(a)` full `decl-check` fit, `(b)` growth behind fixed contract + trust, `(c)` agent-to-agent handoff, `(d)` text <-> aos tree round-trip.
- **Stage 3 (M, 3-5d):** Chain 2 translators (`761`), add the 3 `758` read helpers (`def-find`/`def-instances`/`def-cost`), extract a starter template (`776`, ruling 7), run on a second repo task (CLI boilerplate or `decl`/README sync). **Proves:** `(a)+(c)` chaining & subject portability, `(b)+(e)` multi-candidate `winner` selection.
- **Stage 4 (L, later):** Open prose-to-tree network with live `limits.json` caps, money/hourly producers, and `user` as callable review function (`me`). **Proves:** full `(a)-(e)` closed loop under live caps.

**Bin 3 (Not yet):** GDB-style debugger (`778`), live cost panel (`778`), FX/price/hourly producers (`price.md:23`, `hourly.md:19`), global reverse search across all trees, OS-enforced trust across shared Linux UID.

**Q6 Strongest objection:** Wrapping `repo-aos` work in an aos-C compiler with 5 readings, multi-run confidence, and reverse views may cost more review time and tokens than a direct coding agent while still leaking silent prose misreadings (like Duet's silent-wrong cases). **Falsified in Stage 1 if:** (1) his `review_sec` with `status` + `view.txt` + `span_map` beats raw diff review; (2) zero silent breaks (`refused` catches ambiguity; 91/91 + `end-check` pass); (3) 5x repeat runs achieve real `at_least >= 0.55` stability.

**Bin 4 (For him):** **None blocking Stage 1.** Syntax vs prose, reading weights, split trigger, trust pricing, and display language fit Bin 2 (defaults + chooser). Only new user-visible names outside `scratch` (e.g. a top-level `aos-c` command in Stage 2+) enter Bin 4, because users type them and defaults cannot hide a public name.

*Unverified: Duet 69-case numbers (alt's mail only); whether `proto9/tool/blueprint` has callers outside `proto9/test/blueprint-*.sh`; exact `decl/` coverage on `proto9/lib/webchat` vs its `fit` tests.*
