#!/usr/bin/python3
"""inside_exec.py: the entry a proc sees in its own sky (/.aos/exec, /.aos/pack/exec, /.aos/parent/exec): asks the experiment's init (kinit.py) over /kreq/sock to start CMD as a sibling under that pack."""
# inside_exec.py CMD [ARGS...]   (a proc has no ctl; only the init has, so this entry sends a request)
# Sends {"argv": [...], "entry": <the path this entry was called by>}; the init picks the pack from that path.
# Yes: output copied, exit code = the sibling's. No: "inside_exec: refused: REASON", exit 126. No init: exit 125.

import json
import os
import socket
import sys

SOCK = os.environ.get("KX_REQ", "/kreq/sock")


def main():
    if len(sys.argv) < 2:
        sys.stderr.write("usage: %s CMD [ARGS...]\n" % sys.argv[0])
        sys.exit(2)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(60)
    try:
        s.connect(SOCK)
        s.sendall((json.dumps({"argv": sys.argv[1:], "entry": os.path.abspath(sys.argv[0])}) + "\n").encode())
        buf = b""
        while b"\n" not in buf:
            b = s.recv(65536)
            if not b:
                break
            buf += b
        rep = json.loads(buf.split(b"\n", 1)[0])
    except (OSError, ValueError) as e:
        sys.stderr.write("inside_exec: error: no answer from the init at %s: %s\n" % (SOCK, e))
        sys.exit(125)
    if not rep.get("ok"):
        sys.stderr.write("inside_exec: refused: %s\n" % rep.get("reason", "(no reason)"))
        sys.exit(126)
    sys.stdout.write(rep.get("stdout", ""))
    sys.stderr.write(rep.get("stderr", ""))
    sys.exit(int(rep["code"]) if rep.get("code") is not None else 125)


if __name__ == "__main__":
    main()
