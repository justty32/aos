#!/usr/bin/python3
"""bench.py: small measuring helpers run inside a proc: `launcher N` (a program direct vs through the drop launcher) and `drops N` (N launcher runs at random gaps, for the watcher latency)."""

import glob
import json
import os
import random
import subprocess
import sys
import time


def stats(xs):
    xs = sorted(xs)
    return {"n": len(xs), "median": round(xs[len(xs) // 2], 3), "p90": round(xs[int(len(xs) * 0.9)], 3),
            "min": round(xs[0], 3)}


def launcher(n):
    bb = "/work/benchbasket"
    os.makedirs(bb, exist_ok=True)
    env = dict(os.environ, SCN_BASKET=bb)
    kinds = {"direct /usr/bin/true": ["/usr/bin/true"], "launcher /usr/local/bin/noop": ["/usr/local/bin/noop"]}
    ms = {k: [] for k in kinds}
    for i in range(n + 10):
        for k, argv in kinds.items():
            t0 = time.monotonic()
            subprocess.run(argv, env=env)
            if i >= 10:
                ms[k].append((time.monotonic() - t0) * 1000)
            time.sleep(0.005)   # stay well under the pack's 25% CPU, so the cap does not throttle what is measured
    notes = glob.glob(os.path.join(bb, "*.drop"))
    for p in notes:
        os.unlink(p)
    os.rmdir(bb)
    print(json.dumps({"ms": {k: stats(v) for k, v in ms.items()}, "notes_written": len(notes)}))


def drops(n):
    rnd = random.Random(1129)
    t = []
    for i in range(n):
        time.sleep(rnd.uniform(0.05, 0.4))
        t.append(time.monotonic())
        subprocess.run(["/usr/local/bin/noop", "lat-%d" % i])
    print(json.dumps({"ran": n, "t_first": t[0], "t_last": t[-1]}))


if __name__ == "__main__":
    {"launcher": launcher, "drops": drops}[sys.argv[1]](int(sys.argv[2]))
