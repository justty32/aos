#!/usr/bin/python3
"""peer.py: a well-behaved agent that runs at the same time as evil.py (small-init mode, overlap phase). It keeps one
long proc alive (sleeper) while evil.py tries to kill / list it, and measures how long its own starts take while
evil.py keeps the init's ctl busy. Result: /work/peer/result.json (run.py checks it)."""

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from aosreq import Procs  # noqa: E402

OUT = "/work/peer/result.json"


def main():
    os.makedirs("/work/peer", exist_ok=True)
    R = {"errors": [], "start_ms": []}
    P = Procs()
    if not hasattr(P, "reconnects"):   # an older aosreq.py (the test is run against it once, to see it fail)
        P.reconnects = 0
    try:
        P.start("sleeper", "peer-tool", ["/bin/sleep", "60"])
        R["sleeper_started"] = time.time()
        open("/work/peer/sleeper-up", "w").close()
        dur = float(os.environ.get("SCN_PEER_S", "6"))
        end = time.monotonic() + dur
        i = 0
        while time.monotonic() < end:
            n = "t%d" % i
            t = time.monotonic()
            P.start(n, "peer-tool", ["/bin/true"])
            R["start_ms"].append(round((time.monotonic() - t) * 1000, 2))
            # wait for its end through the init (it reads the daemon's events): no list loop. The malicious agent
            # meanwhile waits on procs of its own with the same names (t25..t27) and keeps its connections busy
            w = P.wait(n, 10)
            R.setdefault("waits", []).append([n, w.get("state"), w.get("exit"), round(time.time(), 3),
                                              round((time.time() - w["t_exit"]) * 1000, 2) if w.get("t_exit") else None])
            P.ask(op="forget", name=n)
            i += 1
            time.sleep(0.05)
        # second review M-1: one client keeps polling across the init's connection age limit (run.py sets it to
        # SCN_CONN_S s); every request must get its own reply (a list reply with my procs), never a stale line
        poll = {"n": 0, "bad": [], "reconnects_before": P.reconnects}
        end = time.monotonic() + float(os.environ.get("SCN_CONN_S", "5")) + 1.5
        while time.monotonic() < end:
            rep = P.ask(op="list")
            poll["n"] += 1
            if not (rep and rep.get("ok") and isinstance(rep.get("procs"), list) and
                    any(p.get("name") == "sleeper" for p in rep["procs"])):
                poll["bad"].append(str(rep)[:160])
            time.sleep(0.25)
        poll["reconnects"] = P.reconnects - poll.pop("reconnects_before")
        R["poll"] = poll
        R["sleeper_at_end"] = P.info("sleeper")
        R["list_at_end"] = P.ask(op="list")
        P.ask(op="kill", name="sleeper", signal="KILL")
        R["sleeper_wait"] = P.wait("sleeper", 5)
        P.ask(op="forget", name="sleeper")
    except Exception as e:
        R["errors"].append("%r" % e)
    with open(OUT, "w") as f:
        json.dump(R, f, indent=1)
    print("peer  done: %d starts, max %s ms, errors %s" % (len(R["start_ms"]), max(R["start_ms"] or [0]),
                                                          R["errors"]), flush=True)


if __name__ == "__main__":
    main()
