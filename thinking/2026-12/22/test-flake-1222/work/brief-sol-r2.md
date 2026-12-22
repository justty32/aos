Second brief for test-flake-1222: the rerun also covers must-not-fit cells whose "does not fit" rests only on timeouts.

# Round 2: rerun must-not-fit cells that failed only by timeout

Same rules as brief-sol.md (edit only the named files; no git, no fit/test/run, no aos boot; the lead measures).
You already changed proto9/test/fit/fitlib.sh `fit_cells`; the lead kept it. The lead also edited proto9/test/README.md (keep it as it is now).

## Why
Measured: under load, a cell that must NOT fit (e.g. `cost/concept/comparable` on `cost-money`, whose real verdict is "fits" = a wrong row)
timed out on `decl/type.json#/requires/0` and so "did not fit" and PASSED. A timeout can hide a real failure in this direction too.

## Change in fit_cells (proto9/test/fit/fitlib.sh)
1. Which cells are rerun alone (still only when PAR > 1), by the first report `$W/cells/$i` (rc on line 1, report lines after):
   - want fits (listed): rc is not 0 and some report line has third tab field starting `timeout ` (as now; `fail` or `optional`).
   - want does not fit (not listed): rc is not 0, at least one line has first field `fail` and third field starting `timeout `,
     and EVERY line whose first field is `fail` has a third field starting `timeout ` (the not-fit verdict rests only on timeouts).
     A cell with no rc (empty) is not rerun.
   Put the test in one small function, e.g. `fc_timed WANT FILE` returning 0 when the cell is to be rerun (one awk call).
2. Judge a rerun cell only by its `.alone` file, with the same rule as any cell (want fits: rc 0; want does not fit: rc non-empty and not 0):
   - right: `PASS fit $s $o`, then `  slow: timeout at -P $par, judged alone` ; count it in fc_slow.
   - wrong: `FAIL fit $s $o`, `  want fits` or `  want does not fit`, then `  first at -P $par:` + first report (`  | `),
     `  alone (load L):` + the `.alone` report (`  | `), as now.
3. The summary line becomes: `SLOW fit: N of M cells timed out at -P P and were judged by a run alone (load L)` (only when N > 0).
4. proto9/test/fit/README.md: update the two sentences you wrote so they say: a cell whose verdict rests on a `timeout`
   (should fit and has one; or should not fit and every failing line is one) is run again alone after the batch and judged by that run;
   right = PASS plus an indented `slow:` line, counted in the `SLOW fit:` line; wrong = FAIL with both reports. L is the 1-minute load when the reruns start.
   Keep the README no bigger than needed.

## Check
`bash -n proto9/test/fit/fitlib.sh` if you have a shell; line lengths <= 200. Then report the diff summary and stop.
