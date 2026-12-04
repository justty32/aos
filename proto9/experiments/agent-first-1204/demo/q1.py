#!/usr/bin/env python3
# demo/q1.py: question 1 side by side — A asks for a slow tool, B cuts in 0.5 s later; q1=a (user's pseudo code order) vs q1=b (queue).
import sys
sys.dont_write_bytecode = True
import os  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Timeline, banner, finish, start, stop  # noqa: E402

WHAT = {"a": "a = the user's 11-06 order: finish the tool, then add new words before the next model call",
        "b": "b = queue (agent-sock-1202 today): finish the whole round, then take the next sentence"}

try:
    print("Question 1: someone cuts in mid-round. A asks at 0.0 s for the slow tool (sleeps 2 s);")
    print("B asks something else at 0.5 s. The fake model takes 0.3 s per call. Watch when each answer")
    print("comes out and who gets what.")
    for q in "ab":
        banner(f"q1={WHAT[q]}")
        p, P, log = start(AOS_AGENT_Q1=q, FAKE_LLM_DELAY=0.3)
        tl = Timeline()
        tl.ask("A", P, "use slow 2", 0.0)
        tl.ask("B", P, "and one more thing", 0.5)
        tl.show(log)
        stop(p)
    print("\nRead it: with a, B's words wait in the inbox until the tool is done, then go in before the")
    print("next model call; the model is asked once more and that one final answer goes to both A and B")
    print("(the same text, mixing both). With b, A's round ends first with an answer only about A; B's")
    print("sentence goes in after that, the model is asked again, and B gets an answer only about B.")
finally:
    finish()
