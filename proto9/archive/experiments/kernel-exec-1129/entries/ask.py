#!/usr/bin/python3
"""ask.py: a kernel entry that does not start anything itself: it sends CMD to the kernel's own socket ($AOS_CD/sock) and the kernel (a live proc) decides."""
# ask.py CMD [ARGS...]  -> one JSON line {"argv": [...]} to $AOS_CD/sock, one JSON line back.
# Yes: the output is copied and the exit code is the command's. No: "ask: the kernel refused: REASON" on stderr, exit 126.
# No socket / no answer: exit 125.

import json
import os
import socket
import sys


def main():
    if len(sys.argv) < 2:
        sys.stderr.write("usage: ask.py CMD [ARGS...]\n")
        sys.exit(2)
    path = os.path.join(os.environ.get("AOS_CD", "."), "sock")
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(40)
    try:
        s.connect(path)
        s.sendall((json.dumps({"argv": sys.argv[1:]}) + "\n").encode())
        buf = b""
        while b"\n" not in buf:
            b = s.recv(65536)
            if not b:
                break
            buf += b
        rep = json.loads(buf.split(b"\n", 1)[0])
    except (OSError, ValueError) as e:
        sys.stderr.write("ask: error: no answer from %s: %s\n" % (path, e))
        sys.exit(125)
    if not rep.get("ok"):
        sys.stderr.write("ask: the kernel refused: %s\n" % rep.get("reason", "(no reason)"))
        sys.exit(126)
    sys.stdout.write(rep.get("stdout", ""))
    sys.stderr.write(rep.get("stderr", ""))
    sys.exit(int(rep.get("code", 0)))


if __name__ == "__main__":
    main()
