Argon's stage-3 cross-reading for aos-c-1223: replies to fable and astra, self-corrections, and final positions A-I.

# reply-argon

## Cross-reading

### On fable

- **Changed my mind (compiler tree, review page, file count):** Fable's reading of `i.` (Q1) -- the grown compiler itself is an aos tree, so D applies there first -- is cleaner than waiting for output trees alone. Fable's Q5 review line ("41 of 41 function bodies identical; 9 lines not moved, shown") is the best way to cut `review_sec`; I adopt it. Fable's 5-row Bin 1 table also convinced me my 7 JSON files were over-split (merged in Position C).
- **Agree:** Counting refusals apart from passes (Q3), `built.jsonl` provenance (Q8), snapshot-with-`at` where a silent kernel is unknown not NULL (Q2), and Q6's warning that Python alone barely proves A/D and may collapse into one tool plus a small cut.
- **Disagree (Q7 pre-prescribed file split & `load` state):** Naming `aos_blueprint_load.py` and `aos_blueprint_path.py` in the source hands away the cut decision (`l.`), and hits the host-checked trap: `aos_blueprint.py` holds module-level state populated by `from aos_blueprint import blueprint` and read by `load()`, so splitting `load` out breaks without explicit shared state. *One interface (Bin 2):* keep file-layout hints optional; default: omitted (interfaces only); chooser: job author; test: same exam passes with and without hints.
- **Disagree (Stage 5 tree output & `null` -> `ask`):** Deferring tree-output to Stage 5 risks drifting into a Python refactoring tool; move a tiny tree job to Stage 2. Also, since `proto9/spec/llm/costs/price.md:23` has no price producer, making `null` trigger `ask` by default stalls every Stage 1 run (fixed under one Bin 2 interface in Position F). And a trial script name in `thinking/` does not belong in Bin 4 (Position I).

### On astra

- **Changed my mind (shared budget, versioned trust, partial/gap rules):** Children sharing the parent's grant envelope rather than getting fresh budgets, pairing trust with `version + balance` (forks at 0, rollback no refund), preserving partial/failed results, never resending an accepted unfinished `agent ask` (exit 3), and reporting `read` gaps even on exit 0 are concrete Bin 1 fixes I adopt.
- **Agree:** Q6's test ("beat scripted moves plus human boundary choice on unseen work, including later repairs") pairs directly with fable's Q6. Putting tree output in Stage 2 and keeping starter templates as the inside of the compiler (`776-778`) match my view.
- **Disagree (Stage 1 job `parse(argv)` alone & `fsm-text` tools):** Per host facts, `parse(argv)` already exists (40 lines inside the 161-line `aos-blueprint`) with no external callers (`blueprint-cli.sh` tests only the CLI; note astra wrote `test/base/blueprint-cli.sh`, whereas host facts name `blueprint-cli.sh` beside `blueprint-link.sh` in `proto9/test/`). Extracting it alone is a trivial move that proves plumbing, not agent judgment; pair it as a warm-up before `aos_blueprint.py` (Position A). Also, `src/fsm-text` has whole-file `write_file` only and no shell, so "one fresh `fsm-text`" cannot run exams or safely edit 21.8 KB files without an outer harness and an edit/`ast`-mover tool.
- **Disagree (Bin 3 names):** Inventing `shape_v1`/`first_tree` adds names early; reuse `aos-blueprint read`'s existing fields in Stage 2 until a second projection exists.

### Self-corrections (host facts)

- `aos_blueprint.py` is 21,826 B = **89%** of 24 KB (24,576 B), not 91%.
- 95% Wilson bounds are `1/1 = 21-100%` and `5/5 = 57-100%`, not `0.05`/`0.55`; `91/91` checks in one run are not independent trials.
- Dropped citing Duet's 69-case numbers (no report exists yet).
- My Stage 1 assumption that `fsm-text` runs `codemap`/`end-check`/tests fails because `src/fsm-text` has no shell and no patch/edit tool; the outer caller must run checks and expose a safe edit/`ast`-mover tool.

## Positions

**A. First job.** Run **two cases in Stage 1**: (1a) astra's `parse(argv)` extraction from 161-line `aos-blueprint` as a fast plumbing smoke test, then (1b) interface-only split of `aos_blueprint.py` (89% cap, shared `blueprint()`/`load()` state, `blueprint-link.sh` imports, `proto9/blueprints/example/`). File-cut hints stay optional (Bin 2, default omitted). **Yes to a control run** beside 1b: a ~200-line `ast` mover plus a human picking the cut, scored on the same 5 readings, and that `ast` mover can also serve as the agent's edit tool since `fsm-text` lacks one.

**B. Python subject vs `761`.** Honest sentence for him: *"Stage 1 tests aos-C's compiler contract, five readings, and text state on real repo-aos Python code, but reshaping `.py` modules is not yet compiling text to an aos interface tree by 761 -- Stage 2 proves that on a real proc tree."* Stage 1's output need not be an aos tree (though the compiler runs as a scratch proc); a tree-output subject must land in **Stage 2** so the plan never drifts into a refactoring tool.

**C. Minimal Bin 1 interface list (4 contracts, 3 data files).**
1. `claim.json` (merges `target.json` + `node.json`; reuses `proto9/spec/claim/function.md` + `proto9/spec/base/decl.md` exits `0/1/2`): `node, takes, returns, specs[], exam[], touches[], never_touch[], budget, trust:{version,balance}`.
2. `calls.jsonl` (merges `compile.json`, `run.json`, `map.jsonl`, `compiled-from.json`/`built.jsonl`; reuses CSV `calls.jsonl` + `stat.md`): `call, parent, provider, inputs[{path,sha}], outputs[{path|node,src_span}], outcome(ok|refused|fail), assumed[], refused[], checks{}, spent{}, at`. `status` is a Bin 2 view rendered from `claim.json` + `calls.jsonl`.
3. `readings.json` + decider wire (reuses `proto9/spec/cost/type/stat.md` + `csv-decider-1223` `trial-1`: `go_on|result|winner` -> `{"answer","why"}`, 10s timeout, fail=`hold`): `review, money, tokens, time, clean, correct:{pass,n,at_least,refused}`.
4. `forward` / `reverse` (reuses `aos-blueprint` `load`/`read`, `decl-check`): forward logs provenance in `calls.jsonl`; reverse returns `text, observed[], omitted_live[], gaps[]` even on exit 0.

**D. Agent/program line.** *Agent -> program:* extract a step into a plain program when over **>= 10** recorded runs a deterministic rule matches or beats the agent on **100%** of non-refused inputs (returning `refused` to the agent on edge cases). *One agent -> child agent:* split off a judgment step when it causes **>= 30%** of failures or tokens across **>= 5** paired runs, fits a testable `claim.json` sub-contract, and paired unseen trials show no worse `correct` with better cost/clean. Defaults (`10 / 100%`, `30% / 5`) are Bin 2 (chooser: node owner; test: replay saved logs). With too few runs, stay put (`hold`, no automatic split).

**E. Tree to text.** Stage 1 proves code-side reverse (`codemap` + AST export/body check) plus `aos-blueprint read` on the compiler's scratch proc; **Stage 2** proves full aos-tree round-trip (`text -> tree -> read -> load()`). *Promise:* reverse emits text that rebuilds a tree of the same declared structure (hierarchy, ids, targets, cwd, env names, ext, claims) passing the same `decl`/exam checks, while listing omitted live state and read gaps. When a tree has drifted since `calls.jsonl`, report unchanged spans, agent-grown subtrees (with call/trust id, "claim unchanged"), and hand-added nodes marked `unknown origin`.

**F. Five readings (Stage 1) and `money = null`.** `review`: page bytes, tick count, seconds to answer; `money`: all ledger tokens (incl. failures/cache) x optional tariff -> USD (`null` if missing); `time`: wall/agent/exam sec; `clean`: `end-check` findings, max % of 24 KB, cycles, AST body-identical ratio, new re-exports, reviewer tick; `correct`: exam pass/total + refusals apart, 95% Wilson across independent runs (`1/1` prints *"1 run: no rate"*). Default decider requires `exam, touches, tokens` and prints `money=null` openly without stalling; caller may add `require:["money"]` (Bin 2, test: toggle `require`). Tariff file is optionally supplied by the caller or kernel owner until `price.md` has a producer.

**G. Final ordered stages** (all commands proposed, run in `scratch`):
1. **S-M (1-2d)** -- Proves **B, C, E** (partial A CLI/`end-check`, code D). *Run:* `thinking/2026-12/23/aos-c-1223/try-s1.sh --cases parse,split --control`. *Sees:* `status`, 1-screen review page with AST body-identical count, `blueprint-cli/link/tree` pass, vs `ast`-mover+human control.
2. **M (2-3d)** -- Proves **A (`decl-check`), full D (tree <-> text)**. *Run:* `thinking/2026-12/23/aos-c-1223/try-s2.sh --tree first.md` (small 2-3 proc tree + `758` snippet). *Sees:* booted scratch tree, `decl-check --test` exit 0, reverse text + `gaps[]`, drift report, `read -> load` match.
3. **M (2-3d)** -- Proves **paired E rate & B/C growth**. *Run:* `thinking/2026-12/23/aos-c-1223/try-s3.sh --cases unseen-5 --grow`. *Sees:* Wilson ranges (old vs grown behind fixed `claim.json`), versioned trust spend, decider `winner`/`hold` reason.
4. **L (later)** -- Proves **chained A+C translators & live E caps**. *Run:* `thinking/2026-12/23/aos-c-1223/try-s4.sh --chain prose,bp`. *Sees:* 2-step `calls.jsonl` provenance, live budget enforcement, starter template extracted from Stages 1-3, review via `me`.

**H. Strongest objection & stop rule.** Combined **fable + astra**: on `repo-aos`, the Python job barely tests A/D, and a growing compiler may lose to a plain `ast` mover + human cut or pass narrow exams while leaking subtler coupling defects. *Stop rule:* stop and build a plain tool instead of a compiler network if (1) in Stage 1b the agent takes more `review_sec + wall_sec` than the `ast`-mover control or silently breaks shared state/exports without refusing, OR (2) in Stage 2 compiling a small tree via the same B/C/E harness needs more task-specific glue than writing the blueprint by hand.

**I. Bin 4 (For him).** **None** for Stages 1-3; every open choice fits Bin 1-3. A trial script name inside `thinking/` does **not** need him (it is temporary scratch tooling, not an installed user-facing command); only promoting an installed command under `proto9/tool/` in Stage 4+ enters Bin 4 because users type installed names and no default can hide them.
