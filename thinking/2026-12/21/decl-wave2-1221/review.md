This file holds Argon's review of the wave 2 plan (12-21, agy eca in the live tree, by `agent ask`) and opus's adoption table; plan.md was revised after it.

# decl-wave2-1221 / review

← [README](README.md)｜[plan](plan.md)

Argon answered in full (its earlier turns that day had hit a quota; this one went through). Raw text: `~/aos/scratch/decl-wave2-1221-argon.txt` (not in the repo). 22 items, 18 MUST.

## Adoption

| # | Argon said | Adopt | How / why |
|---|---|---|---|
| 1 | `fit` globs `tree-*.sh`, would source `tree-test-*`; guard empty glob | yes | fit skips `tree-test-*` like `tree-real-*`; fit-test sources them after the rest; no file is fine |
| 2 | fit-test needs its own `tests-*.tsv` loader: specs found by `test/*.json`, both missing-row and stray-row rules, unknown object, dedupe | yes | step 0 |
| 3 | log boot+build of fit-test | yes | `fit_time` already prints it; step 0 reports the baseline |
| 4 | `llm/` top has no decl files; no fake image-gen | yes | llm line is `llm/kernel` only; `agent/image` image-gen.md and llm image-gen go to wave 3 |
| 5 | `proc/ns` decl checks a shut-in proc, ns T rules are about a kernel | yes | proc/ns leaves wave 2; the five ns harnesses already cover it; wave 3 decides |
| 6 | `base/req/later*` has no word of its own; base main-detail is metatable ops on files; ext script path depth and needs `<ext-name>` | yes | later* rules are checked where timer/hook register them (or left, noted); main-detail tests probe the kind first; generic ext script takes `<ext-name> <level words…>`, callers write the `../` for their depth |
| 7 | proc/hook X is `R/D`; firing needs a holder that can fire | yes | hook line builds a triggerable holder in `tree-test-proc.sh`; generic script takes `<event> <level words…>` |
| 8 | webchat page-less, eca stub exits 1: most pages cannot round-trip | yes | webchat: hook add/rm, settings, limits only; eca: only what runs on the stub; real-CLI pages to wave 3 (haiku) |
| 9 | no butler fixture (600 s wait); wca already done in wave 1 | yes | butler.md and wca leave wave 2 |
| 10 | base/cmd shell.md needs zsh and a pty | yes | zsh is at /usr/bin/zsh; cmd line tries with a Python pty, else leaves it noted |
| 11 | "file ≤10 s" vs "cell ≤10 s" vs 25 s × 13 > 4 min | yes | one rule: a cell (all test files of a spec on one object) ≤10 s; one object per spec; fit-test whole ≤5 min |
| 12 | shell way has 2 s; longer tests need inst way + `timeout_ms` | yes | anything over 1.5 s is inst way with `timeout_ms` |
| 13 | sub-lines too big | yes | re-split to 12 lines of 40–80 T rules |
| 14 | two lines in one tree break each other's fit-test | yes | step 0 adds `fit-test.sh … --spec Y…` (only those specs; test/run never passes it); lines develop with it |
| 15 | lead must run `<env>/repo/proto9/test/run` | yes | §5 |
| 16 | `index.md` holds the file tables in base, agent, agent/eca; `fit/README.md` rows before end-check; no `.md` inside `test/` | yes | ownership and checklist |
| 17 | kernel depends on ext (1) not hook; eca kernel independent; timer pair already in tests-core | yes | new order; dedupe makes a repeated pair harmless; lines never edit tests-core.tsv |
| 18 | `--test` reads only `test/*.json`: each test probes its kind; proof on `stopped` too | yes | checklist |
| 19 | mutating tests pollute shared objects; trap may be cut by SIGKILL | yes | say/ask, ext add/rm, mail, attention tests run on their own `tree-test-<sub>.sh` objects (up to 4 a line), never on core or wave-1 objects |
| 20 | proc top pages, base/home, portable, updatable, spec missing from §1/§3 | yes | proc top joins the hook line; home, portable, updatable (own harnesses) and spec (0 T) listed as out |
| 21 | known wave-1 implementation faults will resurface | yes | each brief points at its wave-1 README |
| 22 | (B) everything above as proposals | yes | folded in |

Nothing rejected. No new name needs his word (`tests-`, `tree-test-`, `--spec` are internal to proto9/test).
