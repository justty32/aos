#!/usr/bin/env python3
# fake_llm.py: a scripted, deterministic stand-in for the model (S/llm links here); no network, no keys. Swap the link for a real one.
"""Usage: llm PROMPTS TOOLS
  PROMPTS  a folder of messages (one file each, see msgs.py), or '-' = a JSON list of messages on stdin
  TOOLS    the tools folder; TOOLS/.aos/decl (JSON) is the tool list a real model would be shown
Prints one reply as JSON: {"text": "...", "calls": [{"name": ..., "args": ...}]}.
Exit 0 = replied; 7 = "endpoint failed" (reason on stderr); 2 = usage.
Env FAKE_LLM_DELAY: seconds to sleep before replying (default 0.2), to look like a model thinking.

Script (looks only at the current round = messages after the last final answer):
  a user line "LLMFAIL ..."      -> fail with exit 7
  user lines "use NAME ARGS"     -> ask for those tools (the ones not asked for yet), all at once
  a user line "what tools"       -> "tools: NAME NAME ..." read from TOOLS/.aos/decl
  a user line "how many"         -> "you have said N things so far" (counts every user message)
  otherwise                      -> "answer to: U1 | U2 ; tools said: T1 | T2"
"""
import sys
sys.dont_write_bytecode = True
import json, os, time
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import msgs  # noqa: E402


def current_round(all_msgs):
    turn = []
    for m in all_msgs:
        if m["role"] == "system":
            continue
        turn.append(m)
        if m["role"] == "assistant" and not m.get("calls"):
            turn = []                       # a final answer closes a round
    return turn


def reply(all_msgs, tools):
    turn = current_round(all_msgs)
    users = [m["text"] for m in turn if m["role"] == "user"]
    outs = [m["text"] for m in turn if m["role"] == "tool"]
    asked = sum(len(m.get("calls") or []) for m in turn if m["role"] == "assistant")
    if any(u.startswith("LLMFAIL") for u in users):
        print("404 endpoint not found", file=sys.stderr)
        sys.exit(7)
    uses = [u[4:].partition(" ") for u in users if u.startswith("use ")]
    if len(uses) > asked:
        return {"text": "", "calls": [{"name": n, "args": a} for n, _, a in uses[asked:]]}
    if "what tools" in users:
        with open(os.path.join(tools, ".aos/decl")) as f:
            names = [t["name"] for t in json.load(f)["members"]]
        return {"text": "tools: " + " ".join(names), "calls": []}
    if "how many" in users:
        n = sum(1 for m in all_msgs if m["role"] == "user")
        return {"text": f"you have said {n} things so far", "calls": []}
    text = "answer to: " + " | ".join(users)
    if outs:
        text += " ; tools said: " + " | ".join(outs)
    return {"text": text, "calls": []}


def main():
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    src, tools = sys.argv[1], sys.argv[2]
    all_msgs = json.load(sys.stdin) if src == "-" else msgs.load_dir(src)
    time.sleep(float(os.environ.get("FAKE_LLM_DELAY", "0.2")))
    print(json.dumps(reply(all_msgs, tools)))


main()
