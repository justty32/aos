#!/usr/bin/env python3
# here.py (run as aos-here): find the live self-placed agents whose cwd is the current folder, by scanning their P folders.
"""usage: aos-here [say|ask TEXT...]
  Scans the folders self-placed agents put their P in ($AOS_AGENT_RUN, else $XDG_RUNTIME_DIR/aos/proc)
  and prints each P whose .aos/proc counts (leads into a process that is not a zombie) and whose cwd
  (P/.aos/proc/cwd) is the current folder, both compared after realpath; one per line.
  A P whose .aos/proc no longer leads in (left by kill -9) is removed on the way.
  say|ask TEXT: when exactly one is found, run its P/say or P/ask with TEXT.
exit: 0 found, or what say|ask returns; 1 none found; 3 none found (say|ask);
      5 more than one found (say|ask; nothing is said, they are listed on stderr); 2 usage.
"""
import sys
sys.dont_write_bytecode = True
import os, shutil  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import place  # noqa: E402


def counts(P):
    try:
        with open(f"{P}/.aos/proc/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0] not in ("Z", "X")
    except (OSError, IndexError):
        return False


def main():
    op, words = (sys.argv[1], sys.argv[2:]) if sys.argv[1:2] in (["say"], ["ask"]) else (None, sys.argv[1:])
    if words and op is None:
        print(__doc__, file=sys.stderr, end="")
        sys.exit(2)
    here, base, found = os.path.realpath("."), place.run_dir(), []
    for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        P, link = os.path.join(base, name), os.path.join(base, name, ".aos/proc")
        if os.path.islink(link) and not os.path.exists(link):
            shutil.rmtree(P, ignore_errors=True)       # left by kill -9: nobody else will clean it
        elif counts(P) and os.path.realpath(f"{link}/cwd") == here:
            found.append(P)
    if op is None:
        print("".join(f"{P}\n" for P in found), end="")
        sys.exit(0 if found else 1)
    if len(found) != 1:
        print(f"aos-here: {len(found) or 'no'} live agents in {here}" + "".join(f"\n  {P}/{op}" for P in found),
              file=sys.stderr)
        sys.exit(5 if found else 3)
    os.execv(f"{found[0]}/{op}", [f"{found[0]}/{op}"] + words)


main()
