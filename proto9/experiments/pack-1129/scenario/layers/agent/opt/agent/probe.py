#!/usr/bin/python3
"""probe.py: run inside a pack started -in an agent; it sees the agent's request socket (the mount tree is copied) and
asks the init to start something in the agent's name. The init must refuse (the peer is not the agent itself)."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from aosreq import Req, SOCK  # noqa: E402

out = {"saw_socket": os.path.exists(SOCK)}
try:
    r = Req(timeout=5)
    out["reply"] = r(op="start", pack="evil-tool", name="from-probe", argv=["/bin/sleep", "5"], cwd="/")
    out["list"] = r(op="list")
except OSError as e:
    out["reply"] = {"ok": False, "error": "connect: %s" % e}
print(json.dumps(out))
