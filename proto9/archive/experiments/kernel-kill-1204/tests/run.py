#!/usr/bin/env python3
# tests/run.py: run every kernel-kill experiment (problem 2 tree, cost, pidns side effects; problem 1 zombie; problem 3 procs_ctl) and print the result tables.
import os, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib                                                  # noqa: E402
import bench, ctl, pidns, tree, zombie                      # noqa: E402


def header(t):
    print(f"\n== {t}", flush=True)


def main():
    t0 = time.monotonic()
    out = {}
    print(f"machine: {os.uname().release}; cgroup subtree writable: {lib.CG_OK}; temp dir {lib.T}")
    header("problem 2: kill k1 (or R) in R > k1 > (a1, k2 > a2); each worker a1/a2 calls kid, sid (setsid), cgh (cgroup hop)")
    out["tree"] = tree.main()
    print(f"  subreaper name clash: R/procs after adoption = {tree.subreaper_collision()}")
    lib.kill_marked()
    header("problem 2: cost per exec")
    out["bench"] = bench.main()
    lib.kill_marked()
    header("problem 2: pidns side effects")
    out["pidns"] = pidns.main()
    lib.kill_marked()
    header("problem 1: zombies")
    out["zombie"] = zombie.main()
    lib.kill_marked()
    header("problem 3: writing procs_ctl of a dead kernel")
    out["ctl"] = ctl.main()
    lib.kill_marked()

    header("summary, problem 2: procs left / direct-call kids left (of 3 or 4 procs, 6 kids)")
    print(f"  {'mode':<14}" + "".join(f"{t + ' ' + s:<22}" for t, s in tree.CASES))
    for m in tree.MODES:
        print(f"  {m:<14}" + "".join(f"{tree.cell(tree.RESULTS.get((m, t, s))):<22}" for t, s in tree.CASES))
    e, mc = out["bench"]
    print("  extra ms per K/exec vs none: " + ", ".join(f"{m} {v - e['none']:+.1f}" for m, v in e.items() if m != "none"))
    print("  extra ms of the bare mechanism: " + ", ".join(f"{k} {v - mc['plain']:+.2f}" for k, v in mc.items() if k != "plain"))
    return t0, sum(1 for r in out["tree"] if r[-1].startswith("ERROR"))


if __name__ == "__main__":
    t0, errors = None, 0
    try:
        t0, errors = main()               # an exception propagates after the cleanup below: exit 1 with its traceback
    finally:
        left = lib.cleanup()
        print(f"\ncleanup: {left} marked process(es) left; temp dir removed: {not os.path.exists(lib.T)}"
              + (f"; total {time.monotonic() - t0:.0f} s" if t0 else ""))
    if errors:
        print(f"{errors} cell(s) of the problem 2 table are ERROR")
    sys.exit(1 if left or errors else 0)
