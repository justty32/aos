This file is fable's plan for line decl-all-1220: how every spec in proto9/spec gets decl files, what stands in the way, and the order of work; verdict: nothing blocks, building starts when decl-v2-1220 has landed.

# decl-all-1220 / fable

← [README](README.md)｜[brief](brief.md)｜[inventory](inventory/README.md)｜format: [decl-require-1220](../decl-require-1220/README.md) rulings 1–8, [decl-v2-1220](../decl-v2-1220/README.md) D1–D7

State 12-20 13:30: decl-v2's uncommitted tree has the format pages, the checker, and four converted folders: `base/req`, `base/ext`, `proc` (1–3 requires each), `agent/timer` (5 + `test/late`). The brief's "proc, ext, req still v1" is out of date.

## 1. What "convert" means

Recommended, and enough to start: **decl beside prose**. Every spec folder that describes an object, a command or a format gets decl files for all it can check (R and F in `decl/`, T in `test/`); prose stays whole and is not cut in this pass. N (31%) stays prose only.

- One decl file per page: `Y/decl/<page>.json` checks `<page>.md`, `Y/test/<page>.json` its T rules (keeps files under the 8 KB of structure.md:37). `_note` names the heading each require checks. Test scripts are programs: 300 lines, 8 KB.
- An exact text a require pins (usage line, column list) is a plain value in the file's `envs`, used as `"$USAGE"`, not buried in a `grep` string (P2).
- Not written as requires: `impl.md`, "should", "suggestion", "up to the implementation" (readme.md:13); the `impl/` code rules (end-check has them). `spec/spec` gets one require: its own checker `.exec` on `AOS_OBJ`.

**要他裁 1 (does not block)**: when requires cover a rule, does its prose go?
- a. Keep all prose (recommended now): ~30% of rules stand in two places; a reader needs only the page.
- b. Shapes only, as timer already is (usage, defaults, columns only in decl): less text, but that rule is read from JSON.
- c. Cut every covered rule: smallest pages, but a page no longer reads whole, and spec-zh has no decl.
Option a is the first step of b and c, so work starts either way.

## 2. Checking the right kind (P3)

1. **Probe first.** The first require is the kind's positive probe: a read-only word of its own domain that exits 0. This is proc/main.md:68 ("send a read-only call of another domain … to ask whether it belongs"), backed by call-help.md:15–19 (a level answers `help` with 0, an unknown word gives 2).
2. **Guard every negative.** Every require runs even after another fails, so one that expects non-zero starts with the probe: `<probe> >/dev/null 2>&1 || exit 1; <call>; [ $? -eq 2 ]` (precedent: timer's require 3). No pipe before the code is read.
3. **Optional items pass empty.** For an optional word (`cwd`, `ctl pause`) or "an object without E": probe the kind, then `exit 0` when the item is absent. The fixture holds one object that has it.
4. **The net: a cross table.** The harness runs every spec against every fixture object, a stopped agent and a plain folder included, and compares with a table of who must fit what. A pass on a wrong object shows as a wrong cell. An agent carrying `kernel` or `llm` rightly fits those specs too (as-kernel.md:16, as-llm.md:19).

| Kind | Probe (the line's sonnet confirms each on the cross table) |
|---|---|
| any proc | `X state` (already in proc/decl.json) |
| kernel; hook; ns | `X kernel ls`; `D hook ls`; `X/ns/list.json` parses |
| agent; timer; mail | `X agent status`; `X agent timer help add`; `X agent mail ls` |
| carried extension E | `X agent ext ls \| grep -qx E` (attention also `U attention status`) |
| eca; eca kernel; llm kernel; webchat | `X eca help`; `K eca-kernel status`; `L llm status`; `W webchat status` |
| executable (llm interface, peer port, `aos`) | run it with `help` |
| format (tooldef, ns list, home, `meta.json`, source S) | the file exists and parses; X is a path |

Sub-checks: only cheap ones (`base/req`). A spec does not sub-check its whole parent kind (2 s a require in shell way); it uses the parent's probe line, and the harness checks the parent spec on the same object anyway.

A require our implementation fails, or a rule the prose leaves open (`eca-kernel` under "words starting with `eca`"): the require is not bent and not committed; it goes on the line's list with the prose line, for the window to dispatch.

## 3. Level-generic specs without `at` (P4)

Settled by precedent (review §5: "include／`at` → … 把字寫進 argv"): **the spec that owns a level writes the words itself.** `base/req` and `base/ext` check X's top; `agent/decl/…` writes `aos req "$AOS_OBJ" agent ext ls`, `agent help`, and so on. Generic R rules are 2–4 short requires a level (help 0, unknown 2, `ext ls` 0, `hook ls` 0), about 12 levels: cheap to repeat.

Generic T suites (ext add/rm round trip, hook add/fire/rm) are longer: one script in the generic folder, `base/ext/test/…sh <level words…>`, called by each level's `test/` with its words as arguments. Nothing new in the format.

Optional later (name in §7): a generic file reads the level from the caller's environment, the lowest layer: `AOS_DECL_AT="agent" "$AOS_DECL_CHECKER" …` and `aos req "$AOS_OBJ" $AOS_DECL_AT ext ls`. Catch: `AOS_DECL_BUSY` keys on (X, Y) only, so one pair at two levels on a chain counts as a cycle.

## 4. `test/` policy

- **Where and how**: ruling 2. A test cleans up after itself (trap), uses names like `decl-test-$$`, and leaves X as it found it. First pass: round trips of every word with side effects, each file under 10 s. Later: stopping or restarting X (the test would need X's kernel), waits over 10 s, limits that need big files.
- **Fakes or real**: a spec test never names a model; the fixture decides. Default fixtures use fakes only (`src/fsm-text`, `fake-llm`, the stub `claude` of `proto9/test/eca/peek-llm.sh`). His standing rule (user.md:68) allows a second, opt-in fixture on the cheapest model (haiku) for eca rounds: never by default, never on the live tree; an expensive model needs his word each time.
- **Standard of proof**: a require is committed only after it passed on our object and failed on a wrong one. What cannot be run here is not written.
- **Who runs, when**: "only when someone asks" (base/decl.md) stays: nothing in aos checks by itself. For us, two harnesses in `proto9/test/run`, which lines already run when they touch code: read-only decl plus the cross table (about 800 requires at 20–40 ms, under 1 min with boot), and `--test` (a few minutes). end-check stays static.
- **Fixture**: one tree under `<work>`: root and nested kernel, plain proc, fsm-text agent (timer, mail), one with each extension added, llm kernel on `fake-llm`, eca agent on the stub CLI, eca kernel, webchat with no page (wave 0 confirms W starts without a browser), a stopped agent, a plain folder; as paths: source S, the home, tooldef and ns-list samples. Each subtree has its own builder script and table file, so lines do not collide.

## 5. Kinds we cannot run here

- **eca, real CLI**: R, F and screen rules run on the stub CLI now; rounds with a model wait for the haiku fixture (wave 3, no new permission needed).
- **webchat**: `status` has `offline` (main-queue.md:84–86), so help, status words, hook ls, limit and files are checked on a W with no page. Nothing behind `send` is written. **wca**: presence and file rules only.
- **peer**: `help`, `ls`, `status`, bad `hold`, hub formats run without a hub; the round trip runs on one machine with two roots and a local bare git (wave 3). Cross-machine and trust rules stay prose.

**要他裁 2 (does not block)**: the send side of webchat and wca.
- a. Prose only (recommended): no cost; 63% of webchat stays unchecked.
- b. He runs `--test` on his logged-in W himself: real conversations on a real site (rate and ban risk, main-queue.md:40–55).
- c. Build a fake chat page: checks our adapter against our own page, not the spec; days of work.

## 6. Order, sizes, lines

Start: when decl-v2-1220 reports DONE and `git status proto9` is clean; until then nothing here touches proto9. Never edited by these lines: `base/decl*.md`, `base/cmd/decl.md`, `lib/base/decl-check`, `declrun.py`, `declref.py`, `aos-inst`, `spec/spec/*.py`, and the existing requires of the four converted decl files (add files beside them); wishes for the checker go to the window.

Each line: one opus lead, one sonnet per spec folder (≤60 turns); the lead checks the cross table. A line owns only its subtree's `decl/`, `test/`, the readme.md row for them (then `wf/tools/spec-zh gen`), and its own fixture builder and table file.

| Wave | Line | Folders | Rules (approx) | Sonnets |
|---|---|---|---|---|
| 0 | fixture + harness | proto9/test; proven on req, ext, proc, timer | — | 2 |
| 1 | cmd | base/cmd, spec/spec | 200 R+F | 2 |
| 1 | base | base, req, ext, home | 245 R+F | 3 |
| 1 | proc | proc, kernel, hook, ns; peer without hub | 140 R+F | 4 |
| 1 | agent | agent main, source, mail, goal | 115 R+F | 4 |
| 1 | llm | llm, llm kernel, tooldef, webchat offline | 160 R+F | 3 |
| 1 | agent-ext | attention, compact, image, tools-call, llm-self, aos-mcp, wca | 140 R+F | 5 |
| 1 | eca | eca, eca-a2a, claude, eca kernel (stub CLI) | 150 R+F | 4 |
| 2 | the same seven | `test/` first pass | ~700 of 1750 T | ~25 |
| 3 | later plan | restart and stop, long waits, peer round trip, eca on haiku | rest of T | |

Wave 0 first, alone. Then wave 1, two or three lines at a time in table order (cmd and base need the least fixture; proc is everyone's parent). A kind's wave 2 follows its wave 1. About half of R+F rules should become requires (several rules share one).

**Without his word**: waves 0, 1, 2 as written (beside prose, words in argv, fakes only). Wave 3 gets its own short plan.

## 7. New names (his approval)

In use from wave 0 by the pattern of `proto9/test` (folder per area, `<area>-<what>`), renamed if he says so:
- `proto9/test/fit/` (the spec's verb, "X fits Y"); harnesses `fit` (read-only + cross table), `fit-test` (`--test`).
- `fit/tree-<subtree>.sh` (fixture builders), `fit/kinds-<subtree>.tsv` (who must fit what).
- `Y/decl/<page>.json`, `Y/test/<page>.json`: named after the page they check.

Wait for his word before use:
- `AOS_DECL_AT` (§3): level words for a generic spec, from the caller's environment; other candidate `AOS_DECL_LEVEL`.
- A guide page for writing requires (§2 rules 1–3, §4) in `proto9/spec/spec/`: `requires.md`; until named, lines read this file.
