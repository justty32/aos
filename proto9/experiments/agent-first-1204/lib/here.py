#!/usr/bin/env python3
# here.py (run as aos-here): list the live agents whose cwd is a given folder, from the records cwdreg.py keeps on the aos side.
"""Usage: aos-here [-C DIR] [--up] [-l] [--cwd-key=pct|dash|hash] [--cwd-path=real|logical]
       aos-here [-C DIR] [--up] say|ask TEXT...
  DIR defaults to the current folder. Prints the P of each live agent recorded for exactly DIR, one per line,
  oldest first; -l adds PID, name, stage and the agent's cwd right now (from /proc/PID/cwd).
  Dead records (kill -9, killed by a kernel) are not printed and are removed.
  --up: if DIR has none, try its parent, and so on up to /; prints "# found in <folder>" on stderr.
  say|ask: when exactly one is found, run its P/say or P/ask with TEXT (its exit code is ours).
  Settings must match the ones the agents were started with (env AOS_AGENT_CWD_KEY / _PATH, or the flags).
Exit: 0 found (list) / whatever say|ask returns; 1 none found (list); 3 none found (say|ask);
      5 more than one found (say|ask; the list goes to stderr); 2 usage.
"""
import sys
sys.dont_write_bytecode = True
import os  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import cwdreg  # noqa: E402


def stage(P):
    try:
        with open(os.path.join(P, "state")) as f:
            st = dict(line.split(": ", 1) for line in f.read().splitlines() if ": " in line)
        return st.get("aos_name", "?"), st.get("stage", "?")
    except OSError:
        return "?", "?"


def cwd_now(pid):
    try:
        return os.readlink(f"/proc/{pid}/cwd")
    except OSError:
        return "?"


def main():
    s, argv = cwdreg.settings(sys.argv[1:])
    folder, up, long, op = None, False, False, None
    i = 0
    while i < len(argv):
        w = argv[i]
        if w == "-C" and i + 1 < len(argv):
            folder, i = argv[i + 1], i + 1
        elif w == "--up":
            up = True
        elif w == "-l":
            long = True
        elif w in ("say", "ask"):
            op, argv = w, argv[i + 1:]
            break
        else:
            print(__doc__, file=sys.stderr)
            sys.exit(2)
        i += 1
    path = cwdreg.here(s["path"], folder)
    found, dead = cwdreg.lookup(path, s["key"])
    while up and not found and path != "/":
        path = os.path.dirname(path)
        found, more = cwdreg.lookup(path, s["key"])
        dead += more
    if up and found:
        print(f"# found in {path}", file=sys.stderr)
    if dead:
        print(f"# removed {dead} dead record(s)", file=sys.stderr)
    lines = []
    for pid, P in found:
        if long:
            name, st = stage(P)
            lines.append(f"{P}\t{pid}\t{name}\t{st}\t{cwd_now(pid)}")
        else:
            lines.append(P)
    if op is None:
        print("\n".join(lines)) if lines else None
        sys.exit(0 if found else 1)
    if not found:
        print(f"aos-here: no live agent in {path}", file=sys.stderr)
        sys.exit(3)
    if len(found) > 1:
        print(f"aos-here: {len(found)} live agents in {path}; pick one:", file=sys.stderr)
        print("\n".join(f"  {P}/{op}" for _, P in found), file=sys.stderr)
        sys.exit(5)
    P = found[0][1]
    os.execv(os.path.join(P, op), [os.path.join(P, op)] + argv)


main()
