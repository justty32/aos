#!/usr/bin/env python3
"""inproc: the driver run.py starts inside the pack proc (bound at /demo). Prints one JSON object.

  burst N CMD [ARG...]   start N copies of CMD at once (last arg job-<i> added), sample /live/sched/status while
                         they run, wait for all; per job: exit code, stdout, stderr, seconds
  one CMD [ARG...]       run CMD once: exit code, stdout, stderr, seconds
  lat N                  added latency: run the real program directly vs through the launcher, interleaved
"""

import json
import os
import statistics
import subprocess
import sys
import threading
import time

STATUS = "/live/sched/status"


def read_status():
    try:
        return dict(l.split(" ", 1) if " " in l else (l, "") for l in open(STATUS).read().splitlines())
    except OSError as e:
        return {"error": e.strerror}


def burst(n, cmd):
    samples = []
    done = threading.Event()

    def sampler():
        t0 = time.time()
        while not done.is_set():
            st = read_status()
            samples.append({"t": round(time.time() - t0, 3), "running": st.get("running"), "queue": st.get("queue"),
                            "served": st.get("served")})
            done.wait(0.1)

    env = dict(os.environ, AOS_GATE_VERBOSE="1")
    t0 = time.time()
    ps = [subprocess.Popen(cmd + ["job-%d" % i], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
          for i in range(n)]
    th = threading.Thread(target=sampler)
    th.start()
    jobs = []
    for i, p in enumerate(ps):
        out, err = p.communicate()
        jobs.append({"i": i, "code": p.returncode, "out": out, "err": err})
    wall = time.time() - t0
    done.set()
    th.join()
    return {"t0": t0, "wall": wall, "jobs": jobs, "samples": samples}


def one(cmd):
    t0 = time.monotonic()
    r = subprocess.run(cmd, capture_output=True, text=True)
    return {"code": r.returncode, "out": r.stdout, "err": r.stderr, "seconds": time.monotonic() - t0}


def stats(xs):
    xs = sorted(xs)
    return {"n": len(xs), "median_ms": round(statistics.median(xs) * 1000, 3),
            "p90_ms": round(xs[int(0.9 * (len(xs) - 1))] * 1000, 3), "min_ms": round(xs[0] * 1000, 3)}


def lat(n):
    cases = [
        ("noop direct (/usr/bin/true)", ["/usr/local/libexec/aos-gate/real/noop"]),
        ("noop via gate (C)", ["/usr/local/bin/noop"]),
        ("noop via gate.py (Python)", ["/usr/local/bin/noop-py"]),
        ("git --version direct (/real/usr-bin/git)", ["/real/usr-bin/git", "--version"]),
        ("git --version via gate (/usr/bin/git)", ["/usr/bin/git", "--version"]),
    ]
    times = {k: [] for k, _ in cases}
    for _ in range(10):  # warm up
        for k, c in cases:
            subprocess.run(c, stdout=subprocess.DEVNULL, check=True)
    for _ in range(n):
        for k, c in cases:
            t0 = time.perf_counter()
            r = subprocess.run(c, stdout=subprocess.DEVNULL)
            times[k].append(time.perf_counter() - t0)
            if r.returncode != 0:
                return {"error": "%s exited %d" % (k, r.returncode)}
    return {k: stats(v) for k, v in times.items()}


def main():
    a = sys.argv[1:]
    if a[:1] == ["burst"]:
        res = burst(int(a[1]), a[2:])
    elif a[:1] == ["one"]:
        res = one(a[1:])
    elif a[:1] == ["lat"]:
        res = lat(int(a[1]))
    else:
        print(__doc__, file=sys.stderr)
        return 2
    res["status_after"] = read_status()
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
