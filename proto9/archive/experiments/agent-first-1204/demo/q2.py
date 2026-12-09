#!/usr/bin/env python3
# demo/q2.py: question 2 side by side — how `prompts` shows once running: q2=a in memory + a program to read it, q2=b real files.
import sys
sys.dont_write_bytecode = True
import os  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import banner, finish, run, short, start, stop  # noqa: E402

WHAT = {"a": "a = in memory; P/prompts is a program that prints them (12-02 'write no files by default' kept)",
        "b": "b = real files; P/prompts/ is a folder, one file per message"}


def files_written(P):
    """Plain files under P the agent wrote (links, the socket and folders not counted)."""
    out = []
    for d, _, fs in os.walk(P):
        out += [short(os.path.join(d, f)) for f in fs if os.path.isfile(os.path.join(d, f))
                and not os.path.islink(os.path.join(d, f))]
    return sorted(out)


try:
    print("Question 2: how the running agent's prompts show. Same talk both times, then look at P.")
    for q in "ab":
        banner(f"q2={WHAT[q]}")
        p, P, log = start(AOS_AGENT_Q2=q, FAKE_LLM_DELAY=0)
        run(os.path.join(P, "ask"), "first")
        run(os.path.join(P, "ask"), "use upper hi")
        run("ls", "-AF", P)
        if q == "a":
            run(os.path.join(P, "prompts"))
        else:
            run("ls", os.path.join(P, "prompts"))
            run("cat", os.path.join(P, "prompts", "0004-assistant"))
            print("# change the talk from outside with plain file tools: remove the first user message")
            run("rm", os.path.join(P, "prompts", "0001-user"))
        run(os.path.join(P, "ask"), "how many")
        fw = files_written(P)
        print(f"# plain files under P now: {len(fw)}: {' '.join(os.path.basename(f) for f in fw)}")
        stop(p)
        print(f"# after it ends: P is {'still there' if os.path.lexists(P) else 'gone'} (self-placed, polite end)")
    print("\nRead it: with a, the only plain file is state; the talk is read by running P/prompts, and")
    print("ls/cat/rm cannot see or change it. With b, every message is one file, cat and rm work, and an")
    print("rm from outside changes what the model sees on the next call ('how many' counts 2, not 3).")
finally:
    finish()
