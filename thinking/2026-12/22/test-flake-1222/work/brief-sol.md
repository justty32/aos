Brief for the sol that writes test-flake-1222 (the fit harness reruns timed-out cells alone).

# Task: fit reruns its timed-out cells alone, and reports them as SLOW

Repo ~/repo/aos (branch main, shared working tree: edit only the files below, no git commands that change the tree, no commit; the lead commits).
Rules: AGENTS.md, wf/workflows/common/user.md ("被派出去的 agent"). Do not touch ~/aos/run, ~/aos/home. Program output English. Files within 300 lines, 8 KB, 200 chars a line (proto9/test/README.md "Add a test").
Do not run the fit harness or test/run yourself (the lead measures under a lock). You may run `bash -n` and small offline checks.

## Why
`fit` (proto9/test/fit/fit.sh) runs 2279 decl-check cells 8 at a time (`xargs -P 8`). The heaviest requires of spec `agent`
(decl/source.json requires/1, decl/hook.json requires/0, ctl.json requires/4, detail.json requires/1) take 0.9-1.2 s when a cell runs alone
and over 2 s when 8 agent cells run together, so 20-60 cells fail with `timeout 2000ms` on every full run, even with nothing else on the machine.
The 2000 ms limit is the spec's rule (proto9/spec/base/decl.md) and stays. Precedent: Chromium's test launcher and Bazel's flaky attempts rerun
a failed test once, alone, after the parallel batch, and list it apart.

## Files and exact changes

1. proto9/test/fit/fitlib.sh, function `fit_cells` (around line 104-123). After the xargs batch and before the PASS/FAIL loop:
   - A cell is "timed out" when its want is fits, its rc is not 0, and its report (lines 2.. of `$W/cells/$i`) has a line whose
     third tab field starts with `timeout ` (decl-check writes `fail<TAB>where<TAB>timeout 2000ms<TAB>...`; optional lines say `optional`, count them too).
   - Only when PAR > 1: rerun every timed-out cell once, one at a time, with the same `cell` function, writing to `$W/cells/$i.alone`
     (keep the first report). Record the 1-minute load average (`cut -d' ' -f1 /proc/loadavg`) when the reruns start.
   - In the PASS/FAIL loop, for a rerun cell judge by the `.alone` file:
     - it now fits: print `PASS fit $s $o` then `  slow: timeout at -P $par, fits alone` (indented, not a PASS/FAIL line); count it in SLOWN.
     - still not: `FAIL fit $s $o`, `  want fits`, then `  first at -P $par:` + the first report's lines (`  | ` prefix as now),
       then `  alone (load L):` + the `.alone` report's lines (`  | `).
   - Cells that are not timed out: exactly as now (no rerun; an `exit N` failure is never rerun).
   - After the loop, when SLOWN > 0, print one line `SLOW fit: SLOWN of NCELLS cells timed out at -P PAR and fit when run alone (load L)`.
     Name the variables with a prefix that builders do not use (e.g. `fc_`), and keep `local` where possible.
   - Keep the TIME line (fit_time) unchanged; it is printed after fit_cells and so includes the reruns.
2. proto9/test/fit/fit.sh: the comment line 3 says "then runs the cells 8 at a time" - add "; a cell that times out is run again alone (SLOW)".
3. proto9/test/fit/README.md, the `fit` row of the table: add one sentence, in this sense:
   "A cell that should fit and has a `timeout` line is run again alone after the batch: fits then = PASS plus an indented `slow:` line and the
   `SLOW fit:` count line; still not = FAIL with both reports." And in the paragraph "`TIME` lines are not PASS/FAIL lines." add `SLOW` lines too.
4. proto9/test/run: line `if a.verbose or l.startswith('FAIL '):` becomes `if a.verbose or l.startswith(('FAIL ', 'SLOW ')):` . Nothing else.
5. proto9/test/README.md, "Output contract": after the sentence about the runner printing only FAIL lines and each count line, say it also prints
   `SLOW ` lines (a harness may print `SLOW <harness>: ...` for checks that passed only when run again alone; not counted as pass or fail beyond the PASS it got).
   Keep the wording short.

## Check yourself
- `bash -n proto9/test/fit/fitlib.sh`; `python3 -m py_compile proto9/test/run` (then delete any __pycache__ you made).
- Offline check of the timed-out test: make a temp folder under ~/aos/scratch/test-flake-1222/sol/ with two fake cell files and
  source just your detection snippet if you factored it into a function; or reason it through. Do not boot aos.
- `wc -c -l` and max line length of every file you touched.

## Report
List each file and what changed (short), and the checks you ran. Then stop.
