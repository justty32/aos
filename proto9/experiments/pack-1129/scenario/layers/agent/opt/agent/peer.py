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
            for _ in range(500):
                if P.info(n).get("state") == "dead":
                    break
                time.sleep(0.005)
            P.ask(op="forget", name=n)
            i += 1
            time.sleep(0.05)
        R["sleeper_at_end"] = P.info("sleeper")
        R["list_at_end"] = P.ask(op="list")
        P.ask(op="kill", name="sleeper", signal="KILL")
        for _ in range(200):
            if P.info("sleeper").get("state") == "dead":
                break
            time.sleep(0.01)
        P.ask(op="forget", name="sleeper")
    except Exception as e:
        R["errors"].append("%r" % e)
    with open(OUT, "w") as f:
        json.dump(R, f, indent=1)
    print("peer  done: %d starts, max %s ms, errors %s" % (len(R["start_ms"]), max(R["start_ms"] or [0]),
                                                          R["errors"]), flush=True)


if __name__ == "__main__":
    main()
