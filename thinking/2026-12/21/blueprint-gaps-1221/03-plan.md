Opus's implementation plan for blueprint-gaps-1221 (fable agreed after 2 rounds), refined from fable's 02-design: what changes from the design, the build steps, and how it is checked.

# 03 plan

← [README](README.md)｜design: [02-design](02-design.md)

Takes 02-design as the base: every rule there holds unless changed below.

## Changes to the design

1. **No wait after exec, on evidence.** Drop "wait until `agent status` answers (≤ 30 s)" (since `721dd45ee` build sends ext requests right after `kernel exec`). Evidence required (fable r1): `blueprint-tree` has (a) a new proc whose only request is a letter (no ext line before it) and (b) a source that already carries goal (ext line `there`, nothing sent) then `goal set`; S5 runs `blueprint-tree` 5 times in a row, all green. One failure → add the wait back, and the report quotes which case (a or b), which request failed, and its stdout (fable r2).
2. **destroy descends only into running holders.** A stopped or sleeping holder's kernel does not answer `kernel ls -j`, so its children cannot be removed one by one. Rule: holder stopped/sleeping → do not descend; `<x>/kernel/procs/` empty or absent → `done <rm line>`; else `differs <x>: stopped with procs under it` (kept, exit 1). A running holder: walk its listed children first (reverse order), then the empty check, then rm.
3. **Empty check, for every proc.** `os.listdir(<x>/kernel/procs)` right before the rm of `<x>`, for every proc (a leaf may have done `ext add kernel` and started its own). S3 first looks in scratch at what an empty kernel itself keeps in `kernel/procs/`; those names (if any) are listed in the code as excluded; everything else (links, dot-files) keeps `<x>`.
4. **Replace the test "value equal to `--src`"** with `--var t=-n=1`: accepted, value `-n=1` (split at the first `=`, value used as is); plus `--var --src` → exit 2 (no `=`: the word after `--var` is always its value). Fable r2: one case per rule.
5. **Examples take `--var work=<folder>`.** The three shipped blueprints read `WORK = var('work')` instead of a hard-coded `/home/you/repo/x`; `team.py` also shows `goal=` (with `ext_add={'agent': ['goal']}`) and one letter `from` a `var('from')`. No new example file (a new file name is a name he sees). `proto9/blueprints/README.md` says "give `--var work=…`" instead of "edit the top lines", and that `team.py` now needs a running sender agent (`--var from=<its root>`) to pass the check. S4 greps `blueprints/example`, `/home/you/repo/x` and team.py's show output across docs, handbook and tests and fixes every reference.
6. **Mail title.** Keep title on argv (show line stays readable); refuse a title starting with `-` at call time (as designed).
7. **Timers**: `timers=` given → the whole `agent/timer/timers.json` is written (replacing the base's), not given → copied as the base has it (same rule as `system=`). Written exactly as `spec/agent/timer/main-detail.md` "Timers from the source" says (the builder reads that section; keys and value forms copied from there, not invented).
8. **Tests registration.** `proto9/test/run` (held by agent-clear-1221) and `proto9/test/README.md` (held by audit-tails2-1221) get one line each per harness. If still held when we submit, submit the harnesses and code first, and the two registration lines as a second commit once free; report which.

## Names (unchanged from 02 §2)

(a) `destroy`, `--var`. (b) `mail=`, `goal=` (request words `agent mail`, `agent goal`), `timers=` (the file `timers.json` and its keys), letter keys `from/title/text/topic` (the letter's own fields). **To confirm with him** (fable r1, 02 §7 points 1–2; built as below, listed in the report with the alternatives, not treated as approved): `var()` (read side of `--var`, Terraform's `var.x`; alternative: inject the vars as globals of the blueprint file) and the output word `not there` (alternatives: `gone`, or no line).

## Build steps (sonnet, one at a time; opus reviews each)

- **S1** `aos_blueprint.py`: `var()`, `load(path, vars)` → returns unused/missing errors; `proc(mail=, goal=)` and `src(timers=)` with call-time checks. `aos_blueprint_src.py`: write `agent/timer/timers.json`; split `compare()` from `make()` (destroy needs compare without write). CLI: options parsed left to right (`--src`, `--var` repeatable), `destroy` action, help text, exit codes.
- **S2** `aos_blueprint_run.py`: show lines for goal/mail/timers; check (`from` path answers `agent status`; mail/goal target has `agent/`); after exec + ext of a newly started proc: `goal set` then each letter; failure → Stop with the unsent lines on stderr.
- **S3** new `aos_blueprint_destroy.py`: the walk, guards (design §4 + changes 2, 3), `AOS_PROC_SELF` guard, src folder removal only when nothing kept and identical.
- **S4** tests: `proto9/test/base/blueprint-cli.sh` (no kernel) and `blueprint-tree.sh` (scratch root, `src/kernel` + `src/human`), cases of design §5 with change 4; examples and docs (README, docs/01, docs/02, blueprints/README).
- **S5** full check: `wf/tools/scratch up --line blueprint-gaps-1221 --overlay-changed`, `proto9/test/run <env>/home` all green (only our two new harnesses added by `--only`, plus the whole run once), `wf/tools/end-check`.

Every code file stays < 900 lines / 24 KB, lines < 200 chars; English output; stdlib only.

## Not done

Undoing `ext_add` on kept procs; a destroy preview; a record of what build made; `timer add` per proc; `say`; `reply_to`; read-back of wiring or bindings.
