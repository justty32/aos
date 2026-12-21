This file is the implementation plan of decl-all wave 2 (the `test/` checks of every spec folder), refined by opus from fable's decl-all plan and revised after Argon's review (review.md).

# decl-wave2-1221 / plan

← [README](README.md)｜[review](review.md)｜source: [fable.md](../../20/decl-all-1220/fable.md) §4, §6, [review.md](../../20/decl-all-1220/review.md), [wave1.md](../../20/decl-fit0-1220/wave1.md), `proto9/spec/spec/writing-decl.md` "Tests in test"

## 1. What wave 2 is

Spec folders that have decl files get `test/<page>.json` (plus the scripts they run) for their T rules: rules that change things or wait. First pass: a round trip of every word with side effects, on the fake fixture, X left as found (trap, names `decl-test-$$`). Rulings as in wave 1: prose stays; all requires exit 0; no cost; webchat and wca send side prose only.

Out of wave 2: stopping, restarting or sleeping X itself (`*restart*` pages); waits over 10 s; big-file limits; any real model or real CLI turn (eca, eca-a2a, claude pages that need a turn); image-gen (no fake returns media); attention butler (600 s); wca (wave 1 covered presence); `proc/ns` (the five ns harnesses cover it); `llm/` top (no decl files); base/home, proc/portable, proc/updatable (own harnesses); spec (0 T); impl.md, "should", N rules.

## 2. Step 0: the harness (one sub-line, alone, first)

1. `fit-test` runs exactly the pairs in `fit/tests-*.tsv` (`spec<TAB>object`, first line `#`), deduplicated, one at a time. Specs are found by `test/*.json`. A spec with tests and no row: FAIL. A row whose spec has no `test/*.json`, or an unknown object: FAIL. `kinds-*.tsv` no longer drives fit-test.
2. `fit/tree-test-*.sh`: sourced only by fit-test, after every `tree-*.sh`; `fit` skips them as it skips `tree-real-*`; none present is fine. `kinds-*.tsv` never names their objects.
3. `fit-test.sh <home> <work> [--real] [--spec Y]...`: with `--spec`, only those specs' rows run and are checked (for a line at work; `test/run` never passes it).
4. A `TIME cell <spec> <object> <s>` line per cell; the total line as now, boot+build included.
5. `fit/tests-core.tsv`: `agent/timer	agent`.
6. fit/README.md documents 1–5 and the budget in §4.

After step 0, only the lead edits `fit-test.sh`, `fitlib.sh`, `fit/README.md`, `tests-core.tsv`.

## 3. Sub-lines

One sonnet each (≤60 turns; another continues if it runs out), two at once. Each owns: its folders' `test/`, the readme.md or index.md row that lists `test/` in those folders, `fit/tests-<sub>.tsv`, `fit/tree-test-<sub>.sh`. Never edits: what step 0 owns, wave-1 `tree-*`/`kinds-*`, any `decl.json`/`decl/`, `base/decl*.md`, the checker, `spec/spec/*.py`, `proto9/lib`, `src`, `tool`, prose pages (a prose fault is reported, not fixed).

| # | Sub-line | Pages (T rules) | Batch |
|---|---|---|---|
| 0 | harness | §2 | A |
| 1 | base | base call (6), main-detail (10, probe the kind first); base/req main, main-detail (15); base/ext main, main-detail (16) as the generic `base/ext/test/<name>.sh <ext-name> <level words…>`; req later* only where a word registers it, else noted | B |
| 2 | proc | proc main, main-detail, pause, cwd, log (~24); proc/hook main, main-detail (28) as the generic `proc/hook/test/<name>.sh <event> <level words…>`, with a holder that can fire in `tree-test-proc.sh` | B |
| 3 | cmd | base/cmd main (17), req (6), shell (14, zsh in a Python pty, or noted) | C |
| 4 | kernel-a | proc/kernel main (16), main-detail (21), exec (26) | C |
| 5 | kernel-b | proc/kernel registry (8), rename (15), log (20), as-kernel (17) | D |
| 6 | agent-main | agent/main main, ctl, llm, detail (68); from (7), tokens (16); say/ask on fake-llm | D |
| 7 | agent-branch | agent hook (33), hook-tool (17), park (14), timeout (≤10 s), ext (3) | E |
| 8 | agent-sub | agent/mail main, send, event (44); goal (22); timer the rest (38) | E |
| 9 | llm-kernel | llm/kernel main (25), queue (34), tokens (9), hook (22), as-llm (16) | F |
| 10 | attention | attention main, main-user, as-attention, standard (no butler) | F |
| 11 | agentext | compact (43), tools-call (19), llm-self, aos-mcp, image main (not image-gen) | G |
| 12 | eca-lite | agent/eca/kernel main, queue; agent/eca top words that run on the stub CLI; webchat on the page-less W: hook add/rm, settings, limits | G |

A generic script is called as `{"$env": "AOS_SPEC", "$path": "<../ to spec root>base/ext/test/<name>.sh"}` plus arguments; the caller writes the `../` for its depth.

## 4. Budget and fixture

- A cell (every test file of a spec, on one object) ≤ 10 s. One object per spec in `tests-<sub>.tsv` unless a second kind must be covered. fit-test whole ≤ 5 min on a quiet machine.
- A require over 1.5 s is the inst way with `timeout_ms` (the shell way has 2 s).
- Tests that say/ask, add/rm ext, send mail, or use attention run on the line's own `tree-test-<sub>.sh` objects (up to 4), never on core or wave-1 objects. Others reuse objects and undo in their trap.
- Fakes only: `fake-llm`, the stub claude. Never a real model, never the live tree.

## 5. How a sub-line works and proves

- `wf/tools/scratch up --line w2-<sub>-1221 --no-boot` once (home from HEAD; wave 2 changes no installed code). Work with `bash ~/repo/aos/proto9/test/fit/fit-test.sh <env>/home <env>/work/ft --spec Y…` through `wf/tools/scratch run <env> -- …` (the shell carries the live tree's `AOS_*`). `scratch down <env> --rm` at the end.
- Checklist: (1) read your wave-1 README's list of implementation faults first; (2) every test file starts with its kind's positive probe (`--test` does not read `decl/`); (3) proof: passes on its object, fails on `folder`, `stopped` and the nearest other kind; (4) no `.md` inside `test/`; list `test/` in the folder's readme.md or index.md file table.
- A rule our implementation fails: not bent, not committed; listed (spec file:line, what happens).
- Notes: `thinking/2026-12/21/decl-wave2-1221/<sub>.md`, Traditional Chinese, ≤3 KB: pages, rules checked vs left, failing rules, cell times.
- The lead per batch: reads the diff, reruns proof spots, adds the fit/README.md rows, `scratch up --overlay <the batch's files>` and runs `<env>/repo/proto9/test/run <env>/home`, end-check, then one hand-in per sub-line.

## 6. New names

None for his word: `tests-<sub>.tsv`, `tree-test-<sub>.sh`, `--spec` (internal to proto9/test, like `kinds-`, `tree-`); `test/<page>.json` (D2); script names in `test/` are free like timer's `late.sh`.

## 7. His decisions, 12-21 noon (end of this line)

Wave 3 is not built. On the wave 3 questions he chose "all" for the first box, but his note overrides it, and he answered no to the gate, the run length and the account. His words are in [README](README.md) (他的原話). In short: decl may be written freely; what to run is the user's choice; the point is the explanation.

So: no gate variable, no `--slow`, no real-CLI fixtures, no account folder. Wave 2 stops with the sub-lines already in flight; agent-sub, agentext and eca-lite were never started.

Then a further decision (words in README): all-0 is too strict, loosen it. He chose "split into required and optional", and to delete the `aos decl --check` feature. A require may carry `"optional": true` (name approved); one without it counts as required. Another line (decl-loosen-1221) builds this.

What that means for wave 2's work: the `test/` files stay valid as declarations (all their requires are required ones). If `aos decl --check` (aos-decl-check) is deleted, `fit` and `fit-test` lose their runner; that line decides what runs them, if anything. The fixture guards (TL_*, KB_*, AM_*, AT2_*, AB_*) and the cmd shell test kept aside in cmd-shell/ were stop-gaps for a wave 3 that will not come.
