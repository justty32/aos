This file is opus's review of fable's plan for line decl-all-1220: verdict, issues and fixes, the wave 0 brief ready to dispatch, and the names that need his word.

# decl-all-1220 / review

← [README](README.md)｜[fable](fable.md)｜[brief](brief.md)

**Verdict: sound; wave 0 can start now.** decl-v2 landed (bf3013eea). His 12-20 ruling settles fable's two questions: prose and checks coexist, the uncheckable is read from prose (§1 a); webchat/wca send side is prose only (§5 a). A sonnet checked the refs; exceptions below.

**Exit-code ruling** (「就是要全0才通過」): fable adds nothing to the checker. Probe and guarded negative (`…; [ $? -eq 2 ]`) live inside each require's own shell; X fits only when every require exits 0. **Cost is being deleted** by another line: `.cost` removed from fable's format row; no checks for base/cost.md, base/cmd/cost.md or cost words.

## Issues and fixes

1. **Cross table cost.** "Under 1 min" counts only the diagonal. Full table ≈ 30 specs × 15 objects = 450 runs × ~0.75 s (25 requires × 30 ms) ≈ 6 min serial. Fix: run cells `-P 8` and time it in wave 0; over 2 min → `fit` runs diagonal + 3 near-misses per spec (plain folder, stopped agent, nearest sibling), `fit --all` the rest.
2. **Optional items pass empty**, also on the object that should have them; the table cannot see it. Fix: each builder asserts every optional word answers 0 on the object built to carry it.
3. **`spec-zh gen` collides**: one shared file `proto9/spec-zh/.gen`, one working tree. Fix: wave-1 lines skip it; the window runs it once after each wave.
4. **`decl/` is not in structure.md** (only structure-run.md:17). Fix: default `decl.json` (4 precedents); `decl/<page>.json` only past 8 KB; wave 0 adds the `decl/` row (D2 decided it).
5. **Shared harness files.** Fix: wave-1 lines never edit `test/run` or the harness; it globs `fit/tree-*.sh`, `fit/kinds-*.tsv`, boots one root, builders add objects under it; `--test` cells run one at a time. Now: ns-blockers-1220 holds claims on `test/run` and `test/README.md`: wave 0 claims them after that line commits.
6. **Refs.**
   - main-queue.md:40–55 has no rate/ban text: fable's inference, drop the cite.
   - structure.md:37's 8 KB is a suggestion.
   - `X eca help` has no own spec line; it rests on call-help.md:15. The eca line confirms eca is a level or picks another probe.
   - `D hook ls` exists (proc/hook/main.md:58–60). "Timer's require 3" = index 3.
   - Whether W starts without a page: llm line, not wave 0.

**Levels without `at`**: consistent (ruling 1; review.md:78 「把字寫進 argv」). **`AOS_DECL_AT` is not needed: drop it.** It would be a new reserved name (base/decl.md:95–100, frozen) and breaks `AOS_DECL_BUSY`. Generic T scripts take level words as argv; if repeats grow, use `$ref` (decl-detail.md:37–38) with a file-local `envs` variable.

**test/ policy**: matches. user.md allows the cheapest model freely (「想試多少次都可以」); fakes by default is our choice for speed and repeatability; haiku fixture opt-in, never on the live tree; expensive models need his word.

**Line splits**: collision-free with fixes 3 and 5. Each line owns its subtree's `decl*`, `test/`, readme rows, its own `tree-`/`kinds-` files; decl-v2's files stay frozen.

## Wave 0 brief (one opus lead, two sonnets; line decl-all-1220)

**Goal**: harness + fixture every later line uses, proven on the four converted specs. No new requires.

**Read**: common rules; this file; fable.md §2, §4; base/decl.md, decl-detail.md; proto9/test/README.md, `run`, `decl/lib.sh`, `decl/check.sh`; the four decl files and timer's test/.

**Sonnet A**:
- `proto9/test/fit/fit.sh` (harness `fit`), `fit-test.sh` (`fit-test`); register in `run` HARNESSES and README.md.
- Boot one root under `<work>/fit/r`; trap shuts it by recorded pid / `aos-shutdown`.
- Source every `fit/tree-*.sh`; read every `fit/kinds-*.tsv` (`spec<TAB>object` = must fit; unlisted = must not).
- Each spec × object: `aos-decl-check X --spec <repo>/proto9/spec/<Y>` (repo tree, no reinstall), `-P 8`; print `PASS/FAIL fit <spec> <object>`.
- `fit-test`: `--test` on listed cells, one at a time. Print both wall times.
- `fit/tree-core.sh`: root kernel, nested kernel, plain proc, fsm-text agent (timer, mail), stopped agent, plain folder; asserts its optional words. `fit/kinds-core.tsv` for proc, base/req, base/ext, agent/timer.

**Sonnet B**:
- spec/spec/structure.md: `decl/` row (decl files, master tree only, run before `decl.json`).
- New spec/spec/writing-decl.md: probe first; guard negatives inside the require; optional items + builder's positive control; exact text in `envs`; not written: impl.md, "should", N rules, cost; one fixture file per subtree. Row in spec/spec/readme.md; `wf/tools/spec-zh gen` for these pages (wave 0 runs alone).

**Do not touch**: base/decl*.md, base/cmd/decl.md; lib/base/decl-check, declrun.py, declref.py, aos-inst; spec/spec/*.py; the four decl files and timer's test/; anything about cost.

**Done when**: `proto9/test/run <scratch home>` all pass, `fit` and `fit-test` included; the agent fits all four, the root kernel fits proc, req, ext but not timer, the plain folder and stopped agent fit nothing; end-check clean; pgrep same before and after; scripts ≤300 lines / 8 KB; report gives both wall times and whether fix 1's fallback was needed.

## Names

By precedent, none needs his word:
- `proto9/test/fit/`: folder per area like `decl/`, `ns/`; "fit" is the checker's verb (base/decl.md:15, prints `fits`).
- Harnesses `fit`, `fit-test` (bare-word precedent `check`); `tree-*.sh`, `kinds-*.tsv` (internal, like `check-build.sh`); `decl/<page>.json` (D2).
- `writing-decl.md` instead of `requires.md`: the `<page>-<branch>` split, like `structure-run.md`.

Dropped: `AOS_DECL_AT`, `AOS_DECL_LEVEL`. **Nothing is left for his word**; the window just tells him the names above.
