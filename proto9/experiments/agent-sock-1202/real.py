#!/usr/bin/env python3
"""real.py - opt-in smoke test of agentd.py against a real OpenAI-compatible endpoint (about 11 model calls); prints a report."""
import argparse
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.realpath(__file__))
ap = argparse.ArgumentParser(description="six steps against a real model; about 11 model calls in total")
ap.add_argument("--llm-url", required=True, help="e.g. http://localhost:4000/v1")
ap.add_argument("--model", required=True, help="e.g. chatgpt-gpt-6-luna")
ap.add_argument("--run", default=os.path.expanduser("~/.aos/scratch/agent-sock-1202/round5/real"),
                help="throwaway directory (wiped first)")
ap.add_argument("--steps", default="1,2,3,4,4b,5", help="which steps to run, e.g. 2 (4 needs 2 before it; "
                                                          "4b needs 3)")
a = ap.parse_args()
WANT = set(a.steps.split(","))
R = os.path.abspath(a.run)
if os.path.exists(R):
    for root, dirs, files in os.walk(R):
        os.chmod(root, 0o700)
        for d in dirs:
            os.chmod(os.path.join(root, d), 0o700)
    shutil.rmtree(R)
BOB, WS = os.path.join(R, "bob"), os.path.join(R, "ws")
BOB2, SAVE2 = os.path.join(R, "bob2"), os.path.join(R, "save2")
os.makedirs(WS)
env = {k: v for k, v in os.environ.items() if k not in ("OPENAI_BASE_URL", "AOS_AGENT_MODEL")}
env["PYTHONDONTWRITEBYTECODE"] = "1"
steps, agent = [], None


def say(*x):
    print(*x, flush=True)


def start(bob=None, *extra):
    """agentd in bob (default BOB), its cwd (where the model's tools work) WS."""
    p = subprocess.Popen([sys.executable, os.path.join(HERE, "agentd.py"), "--dir", bob or BOB,
                          "--llm-url", a.llm_url, "--model", a.model, *extra], env=env, cwd=WS,
                         stderr=open(os.path.join(R, "agentd.err"), "a"))
    end = time.monotonic() + 20
    while True:
        try:
            state(bob)
            return p
        except (OSError, ValueError, IndexError):
            if p.poll() is not None or time.monotonic() > end:
                raise SystemExit("agent did not start; see %s/agentd.err" % R)
            time.sleep(0.05)


def raw(obj, timeout=400, bob=None):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
        c.settimeout(timeout)
        c.connect(os.path.join(bob or BOB, "sock"))
        c.sendall((json.dumps(obj) + "\n").encode())
        return [json.loads(x) for x in c.makefile("rb")]


def state(bob=None):
    return raw({"op": "ctl", "cmd": "state"}, 5, bob)[-1]


def ask(text, bob=None):
    c0 = state(bob)["brain"]["calls"]
    t0 = time.monotonic()
    final = raw({"op": "ask", "text": text}, bob=bob)[-1]
    st = state(bob)
    return final, time.monotonic() - t0, st["brain"]["calls"] - c0, st["brain"]


def step(name, passed, seconds, calls, answer, note=""):
    steps.append({"step": name, "passed": bool(passed), "seconds": round(seconds, 2), "model_calls": calls,
                  "answer": answer, "note": note})
    say("[%s] %s  %.2f s  %s model calls%s" % ("PASS" if passed else "FAIL", name, seconds, calls,
                                               "  (" + note + ")" if note else ""))
    say("    answer: %s" % json.dumps(answer, ensure_ascii=False)[:600])


try:
    agent = start()
    # 1. plain ask
    if "1" in WANT:
        f, dt, n, b = ask("Reply with exactly one word: pong")
        step("1 plain ask", f.get("ok") and "pong" in (f.get("answer") or "").lower(), dt, n, f.get("answer") or f,
             "finish_reason=%s, message keys=%s" % (b["last_finish_reason"], b["last_message_keys"]))
    # 2. needs the shell tool
    kernel = subprocess.run(["uname", "-r"], capture_output=True, text=True).stdout.strip()
    tools = []
    if "2" in WANT:
        f, dt, n, b = ask("Use the shell tool to run `uname -r`, then tell me its output exactly, nothing else.")
        tools = [r["dump"]["msg"] for r in raw({"op": "ctl", "cmd": "dump"}) if "dump" in r]
        used = [c["function"]["name"] for m in tools if m["role"] == "assistant" for c in m.get("tool_calls") or []]
        step("2 shell tool", f.get("ok") and kernel in (f.get("answer") or ""), dt, n, f.get("answer") or f,
             "tools used: %s; uname -r here: %s" % (used, kernel))
    # 3. write + read in the cwd (WS)
    if "3" in WANT:
        f, dt, n, b = ask("Use the write tool to create note.txt containing exactly the line "
                          "'hello from bob', then use the read tool to read it back, and tell me what it contains.")
        path = os.path.join(WS, "note.txt")
        content = open(path).read() if os.path.exists(path) else None
        msgs = [r["dump"]["msg"] for r in raw({"op": "ctl", "cmd": "dump"}) if "dump" in r]
        used = [c["function"]["name"] for m in msgs[len(tools):] if m["role"] == "assistant"
                for c in m.get("tool_calls") or []]
        step("3 write + read", f.get("ok") and content is not None and "hello from bob" in content
             and "hello from bob" in (f.get("answer") or ""), dt, n, f.get("answer") or f,
             "tools used: %s; note.txt = %r" % (used, content))
    # 4. save, kill -9, restart, ask about the earlier conversation
    if "4" in WANT:
        t0 = time.monotonic()
        saved = raw({"op": "ctl", "cmd": "save"}, 10)[-1]
        agent.kill()
        agent.wait()
        agent = start()
        st = state()
        restored = (st["turns"], st["messages"])
        f, dt, n, b = ask("Earlier in this conversation you ran `uname -r`. What exact string did it print? "
                          "Answer from the conversation; do not run anything.")
        step("4 save, kill -9, restart, recall", saved.get("ok") and kernel in (f.get("answer") or "") and n == 1,
             time.monotonic() - t0, n, f.get("answer") or f, "restored turns/messages %s; saved %s bytes"
             % (list(restored), saved.get("bytes")))
    # 4b. save into a second directory; a second agent in another directory starts with --load from it
    if "4b" in WANT:
        t0 = time.monotonic()
        saved = raw({"op": "ctl", "cmd": "save " + SAVE2}, 10)[-1]
        second = start(BOB2, "--load", SAVE2)
        try:
            st = state(BOB2)
            restored = (st["turns"], st["messages"], st["dirty"], st["cwd"], st["save_dir"])
            f, dt, n, b = ask("Earlier in this conversation you created a file with the write tool. What was its "
                              "name and what line did it contain? Answer from the conversation; do not run anything.",
                              BOB2)
            stop = raw({"op": "ctl", "cmd": "stop"}, 20, BOB2)[-1]
            rc = second.wait(10)
        finally:
            if second.poll() is None:
                second.send_signal(signal.SIGTERM)
                second.wait(10)
        ans = f.get("answer") or ""
        step("4b save to another dir, second agent --load", saved.get("ok") and "note.txt" in ans
             and "hello from bob" in ans and n == 1 and rc == 0 and stop.get("status") == "stopped",
             time.monotonic() - t0, n, ans or f, "saved %s (%s bytes); second agent turns/messages/dirty/cwd/save_dir "
             "%s; it exited %s" % (saved.get("file"), saved.get("bytes"), list(restored), rc))
    # 5. cancel during a call, then stop during a call
    if "5" not in WANT:
        raw({"op": "ctl", "cmd": "stop"}, 20)
        agent.wait(10)
    else:
        res = {}
        th = threading.Thread(target=lambda: res.update(final=raw({"op": "ask", "text": "Write a 1500-word story about "
                                                                    "a lighthouse keeper. No tools."})[-1]))
        th.start()
        end = time.monotonic() + 10
        while state()["stage"] != "thinking" and time.monotonic() < end:
            time.sleep(0.05)
        time.sleep(1.0)
        t0 = time.monotonic()
        c = raw({"op": "ctl", "cmd": "cancel"}, 20)[-1]
        th.join(20)
        dt = time.monotonic() - t0
        msgs = [r["dump"]["msg"] for r in raw({"op": "ctl", "cmd": "dump"}) if "dump" in r]
        note = msgs[-1]["content"] if msgs else ""
        step("5a ctl cancel during a call", c.get("status") == "cancelled" and res["final"].get("status") == "cancelled"
             and dt < 2 and "[agentd]" in (note or ""), dt, 1, c.get("text"),
             "the asker got: %s; last message kept: %r" % (res["final"].get("status"), (note or "")[:120]))
        res = {}
        th = threading.Thread(target=lambda: res.update(final=raw({"op": "ask", "text": "Write a 1500-word story about "
                                                                    "a cartographer. No tools."})[-1]))
        th.start()
        end = time.monotonic() + 10
        while state()["stage"] != "thinking" and time.monotonic() < end:
            time.sleep(0.05)
        time.sleep(1.0)
        t0 = time.monotonic()
        s = raw({"op": "ctl", "cmd": "stop"}, 20)[-1]
        rc = agent.wait(10)
        th.join(20)
        dt = time.monotonic() - t0
        step("5b ctl stop during a call", s.get("status") == "stopped" and rc == 0 and dt < 2
             and res["final"].get("status") == "stopped", dt, 1, s, "exit code %s; the asker got: %s"
             % (rc, res["final"].get("status")))
    agent = None
finally:
    if agent is not None and agent.poll() is None:
        agent.send_signal(signal.SIGTERM)
        agent.wait(10)
say("SUMMARY %d/%d steps passed, %d model calls" % (sum(s["passed"] for s in steps), len(steps),
                                                    sum(s["model_calls"] for s in steps)))
with open(os.path.join(R, "steps.json"), "w") as f:
    json.dump(steps, f, indent=1, ensure_ascii=False)
sys.exit(0 if steps and all(s["passed"] for s in steps) else 1)
