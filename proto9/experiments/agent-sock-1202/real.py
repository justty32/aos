#!/usr/bin/env python3
"""real.py - opt-in smoke test of agentd.py against a real OpenAI-compatible endpoint (about 12 model calls); prints a report.
Round 6: each agent starts in its work area (cwd) without --dir and is reached through WORK/.aos/agent/use/."""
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
ap = argparse.ArgumentParser(description="eight steps against a real model; about 12 model calls in total")
ap.add_argument("--llm-url", required=True, help="e.g. http://localhost:4000/v1")
ap.add_argument("--model", required=True, help="e.g. chatgpt-gpt-6-luna")
ap.add_argument("--run", default=os.path.expanduser("~/.aos/scratch/agent-sock-1202/round9/real"),
                help="throwaway directory (wiped first)")
ap.add_argument("--steps", default="1,2,3,4,4b,5,6", help="which steps to run, e.g. 2 (4 needs 2 before it; "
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
WS, WS2, WS3 = (os.path.join(R, n) for n in ("ws", "ws2", "ws3"))   # work areas of three agents
SAVE2, XDG = os.path.join(R, "save2"), os.path.join(R, "xdg")
for d in (WS, WS2, WS3):
    os.makedirs(d)
os.mkdir(XDG, 0o700)
# No address or model in the environment: the first start gives them as options; later starts must get them
# from the save (or --def). Per-process directories go to XDG (this run's own, not the real $XDG_RUNTIME_DIR).
env = {k: v for k, v in os.environ.items() if k not in ("OPENAI_BASE_URL", "AOS_AGENT_MODEL")}
env["PYTHONDONTWRITEBYTECODE"] = "1"
env["XDG_RUNTIME_DIR"] = XDG


def use(ws=None):
    return os.path.join(ws or WS, ".aos", "agent", "use")
steps, agent = [], None


def say(*x):
    print(*x, flush=True)


def start(ws=None, *extra):
    """agentd started in the work area ws (default WS; the model's tools work there), no --dir; options extra."""
    p = subprocess.Popen([sys.executable, os.path.join(HERE, "agentd.py"), *extra], env=env, cwd=ws or WS,
                         stdin=subprocess.DEVNULL, stderr=open(os.path.join(R, "agentd.err"), "a"))
    end = time.monotonic() + 20
    while True:
        try:
            state(ws)
            return p
        except (OSError, ValueError, IndexError):
            if p.poll() is not None or time.monotonic() > end:
                raise SystemExit("agent did not start; see %s/agentd.err" % R)
            time.sleep(0.05)


def raw(obj, timeout=400, ws=None):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
        c.settimeout(timeout)
        c.connect(os.path.join(use(ws), "sock"))
        c.sendall((json.dumps(obj) + "\n").encode())
        return [json.loads(x) for x in c.makefile("rb")]


def state(ws=None):
    return raw({"op": "ctl", "cmd": "state"}, 5, ws)[-1]


def tool(name, *args, ws=None):
    """A tool through the link, run from the work area: ./.aos/agent/use/NAME ARGS."""
    return subprocess.run(["./.aos/agent/use/" + name, *args], cwd=ws or WS, env=env, capture_output=True, text=True,
                          timeout=400, stdin=subprocess.DEVNULL)


def ask(text, ws=None):
    c0 = state(ws)["brain"]["calls"]
    t0 = time.monotonic()
    final = raw({"op": "ask", "text": text}, ws=ws)[-1]
    st = state(ws)
    return final, time.monotonic() - t0, st["brain"]["calls"] - c0, st["brain"]


def step(name, passed, seconds, calls, answer, note=""):
    steps.append({"step": name, "passed": bool(passed), "seconds": round(seconds, 2), "model_calls": calls,
                  "answer": answer, "note": note})
    say("[%s] %s  %.2f s  %s model calls%s" % ("PASS" if passed else "FAIL", name, seconds, calls,
                                               "  (" + note + ")" if note else ""))
    say("    answer: %s" % json.dumps(answer, ensure_ascii=False)[:600])


try:
    agent = start(WS, "--name", "bob", "--llm-url", a.llm_url, "--model", a.model)
    # 1. plain ask, through ./.aos/agent/use/ask from the work area
    if "1" in WANT:
        c0, t0 = state()["brain"]["calls"], time.monotonic()
        r = tool("ask", "Reply with exactly one word: pong")
        dt, b = time.monotonic() - t0, state()["brain"]
        n = b["calls"] - c0
        f = {"ok": r.returncode == 0, "answer": r.stdout.strip()} if r.returncode == 0 else {"error": r.stderr}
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
    # 4. save, kill -9, a bare restart in the same folder (no options; the environment has no address or model),
    #    ask about the earlier conversation: the same agent comes back from .aos/agent/saved.jsonl
    if "4" in WANT:
        t0 = time.monotonic()
        r = tool("ctl", "save")
        old_pid = agent.pid
        agent.kill()
        agent.wait()
        left = sorted(os.listdir(os.path.join(WS, ".aos", "agent")))
        agent = start(WS)
        st = state()
        restored = (st["aos_name"], st["turns"], st["messages"], st["brain"]["model"], st["brain"]["url"])
        took_over = os.readlink(os.path.join(WS, ".aos", "agent", "proc")) == "/proc/%d" % agent.pid
        old_gone = not os.path.exists(os.path.join(XDG, "aos", "proc", str(old_pid)))
        f, dt, n, b = ask("Earlier in this conversation you ran `uname -r`. What exact string did it print? "
                          "Answer from the conversation; do not run anything.")
        step("4 save, kill -9, bare restart, recall", r.returncode == 0 and kernel in (f.get("answer") or "")
             and n == 1 and st["aos_name"] == "bob" and st["brain"]["model"] == a.model and took_over and old_gone,
             time.monotonic() - t0, n, f.get("answer") or f, "%s; left after kill -9: %s; restored name/turns/"
             "messages/model/url %s; links replaced %s; old per-process dir removed %s"
             % (r.stdout.strip(), left, list(restored), took_over, old_gone))
    # 4b. save into a second directory; a second agent in another work area starts with --load from it (the
    #     address and model come from that save)
    if "4b" in WANT:
        t0 = time.monotonic()
        saved = raw({"op": "ctl", "cmd": "save " + SAVE2}, 10)[-1]
        second = start(WS2, "--load", SAVE2)
        try:
            st = state(WS2)
            restored = (st["turns"], st["messages"], st["dirty"], st["cwd"], st["save_dir"])
            f, dt, n, b = ask("Earlier in this conversation you created a file with the write tool. What was its "
                              "name and what line did it contain? Answer from the conversation; do not run anything.",
                              WS2)
            stop = raw({"op": "ctl", "cmd": "stop"}, 20, WS2)[-1]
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
    # 6. --def file start: a new agent (name, system prompt, address, model from the file) in its own work area
    if "6" in WANT:
        t0 = time.monotonic()
        deff = os.path.join(R, "deffy.json")
        with open(deff, "w") as f:
            json.dump({"name": "deffy", "llm_url": a.llm_url, "model": a.model,
                       "system": "You are an agent named deffy. When asked for your name, answer with exactly: "
                                 "deffy"}, f)
        agent = start(WS3, "--def", deff)
        st = state(WS3)
        f, dt, n, b = ask("What is your name? Answer with one word.", WS3)
        stop = raw({"op": "ctl", "cmd": "stop"}, 20, WS3)[-1]
        rc = agent.wait(10)
        agent = None
        left = sorted(os.listdir(os.path.join(WS3, ".aos", "agent")))
        step("6 --def file start", st["aos_name"] == "deffy" and st["turns"] == 0 and "deffy" in (f.get("answer") or "")
             .lower() and n == 1 and rc == 0 and left == [], time.monotonic() - t0, n, f.get("answer") or f,
             "name %s, model %s; after stop .aos/agent has %s; exit %s" % (st["aos_name"], st["brain"]["model"], left, rc))
    after = sorted(os.listdir(os.path.join(XDG, "aos", "proc")))
    say("per-process directories left under the run's XDG_RUNTIME_DIR/aos/proc: %s" % (after or "none"))
finally:
    if agent is not None and agent.poll() is None:
        agent.send_signal(signal.SIGTERM)
        agent.wait(10)
say("SUMMARY %d/%d steps passed, %d model calls" % (sum(s["passed"] for s in steps), len(steps),
                                                    sum(s["model_calls"] for s in steps)))
with open(os.path.join(R, "steps.json"), "w") as f:
    json.dump(steps, f, indent=1, ensure_ascii=False)
sys.exit(0 if steps and all(s["passed"] for s in steps) else 1)
