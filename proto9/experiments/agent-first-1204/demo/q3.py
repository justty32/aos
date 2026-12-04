#!/usr/bin/env python3
# demo/q3.py: question 3 side by side — what calling an agent's folder means: q3=a (plan's pick), q3=b (one round), q3=c (no call).
import sys
sys.dont_write_bytecode = True
import os  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ALICE, CALL, HERE, TMP, banner, finish, run, start, stop  # noqa: E402

WHAT = {"a": "a = call the source folder: start one, runs till killed; call a live folder = ask",
        "b": "b = like a, but call the source folder WITH words: start, one round, print, exit",
        "c": "c = live folders cannot be called; only their say/ask"}


def make_bob(alice_P):
    """A second agent's source tree whose tools/ holds alice's live folder, nothing else."""
    B = os.path.join(TMP, "bob")
    os.makedirs(f"{B}/.aos/.meta")
    os.makedirs(f"{B}/tools/.aos")
    os.makedirs(f"{B}/prompts")
    os.symlink(f"{HERE}/lib/agent.py", f"{B}/.aos/.meta/call")
    os.symlink(f"{HERE}/decl/alice.json", f"{B}/.aos/decl")
    os.symlink(f"{HERE}/lib/fake_llm.py", f"{B}/llm")
    os.symlink(alice_P, f"{B}/tools/alice")
    with open(f"{B}/tools/.aos/decl", "w") as f:
        f.write('{"members": [{"name": "alice", "op": "call", "args": ["text"], "returns": "her answer"}]}\n')
    return B


try:
    print("Question 3: what `call <an agent's folder>` means. The same calls under each switch.")
    print("(The fake model answers at once here: FAKE_LLM_DELAY=0.)")
    banner(f"q3={WHAT['a']}")
    p, P, _ = start(AOS_AGENT_Q3="a", FAKE_LLM_DELAY=0)
    run(CALL, P, "hello live one")
    run(CALL, ALICE, "hello source")
    print("# another agent uses alice as a plain tool: bob's tools/alice -> alice's live folder")
    pb, PB, _ = start(src=make_bob(P), FAKE_LLM_DELAY=0)
    run("ls", "-l", os.path.join(PB, "tools", ""))
    run(os.path.join(PB, "ask"), "use alice what is up")
    stop(pb)
    stop(p)
    banner(f"q3={WHAT['b']}")
    run(CALL, ALICE, "--q3=b", "hello source")
    run(CALL, ALICE, "--q3=b", "how many")
    print("# each call starts a fresh one: no memory of the call before ('how many' = 1)")
    p, P, _ = start("--q3=b", FAKE_LLM_DELAY=0)
    print("# without words it stays up, and its live folder is still = ask")
    run(CALL, P, "hello live one")
    stop(p)
    banner(f"q3={WHAT['c']}")
    p, P, _ = start(AOS_AGENT_Q3="c", FAKE_LLM_DELAY=0)
    run(CALL, P, "hello live one")
    run(os.path.join(P, "ask"), "hello via ask")
    print("# to use it as a tool, tools/ would need a small adapter program instead of a link")
    stop(p)
    print("\nRead it: a and b agree on live folders (call = ask; another agent is a tool by a link).")
    print("They differ on the source folder with words: a refuses (exit 1), b runs one round and exits")
    print("(costs a whole start each time, no memory). c refuses to call a live folder (126 from aos-call).")
finally:
    finish()
