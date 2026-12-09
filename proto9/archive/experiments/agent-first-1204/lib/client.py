#!/usr/bin/env python3
# client.py: the say / ask / prompts members of a running agent — one program; the name it was called by says which.
"""Usage (P = the running agent's folder):
  P/say TEXT...      hand over one sentence; prints its id. Exit 0 = received (not done), 2 = usage, 3 = not running
  P/ask TEXT...      hand over one sentence and wait for the final answer of the round it landed in.
                     Exit 0 = answer, 1 = that round has no answer (the model failed), 3 = not running,
                     4 = the agent ended before answering
  call P TEXT...     the same as ask (P/.aos/.meta/call -> ../../ask; question 3, a and b)
  P/prompts          print the conversation (only when the prompts are kept in memory, q2=a)
No TEXT: say and ask read it from stdin.
"""
import json, os, socket, sys, time

TAIL = "/.aos/.meta/call"


def main():
    argv0 = os.path.abspath(sys.argv[0])
    if argv0.endswith(TAIL):
        P, op = argv0[:-len(TAIL)], "ask"
    else:
        P, op = os.path.dirname(argv0), os.path.basename(argv0)
    if op not in ("say", "ask", "prompts") or sys.argv[1:2] in (["-h"], ["--help"]):
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    text = " ".join(sys.argv[1:])
    if op != "prompts" and not text and not sys.stdin.isatty():
        text = sys.stdin.read().strip()
    if op != "prompts" and not text:
        print(f"{op}: nothing to say", file=sys.stderr)
        sys.exit(2)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        os.chdir(P)                           # relative connect: socket paths are at most 107 bytes
        s.connect(".agent.sock")
    except OSError as e:
        print(f"{op}: the agent at {P} is not running ({e.strerror})", file=sys.stderr)
        sys.exit(3)
    id = f"{time.time_ns()}-{os.getpid()}"   # the speaker picks the id (small 【擬】 16)
    s.sendall((json.dumps({"op": op, "id": id, "text": text}) + "\n").encode())
    line = s.makefile("rb").readline()
    if not line:
        print(f"{op}: the agent ended before answering", file=sys.stderr)
        sys.exit(4)
    r = json.loads(line)
    if op == "say":
        print(r["id"])
        sys.exit(0)
    print(r["text"])
    sys.exit(0 if r["ok"] else 1)


main()
