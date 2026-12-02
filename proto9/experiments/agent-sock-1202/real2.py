#!/usr/bin/env python3
"""real2.py - the round-8 parts against a real OpenAI-compatible endpoint, one step each, checked; prints a report.
listen, chat, llm, system, context, history, compact, goal, hook, tools, ctl pause/resume, then save, stop, a bare
restart and everything still there. All through WORK/.aos/agent/use/ (the tools), started without --dir."""
import argparse
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.realpath(__file__))
ap = argparse.ArgumentParser(description="the round-8 commands against a real model, about 25 model calls")
ap.add_argument("--llm-url", required=True, help="e.g. http://localhost:4000/v1")
ap.add_argument("--model", required=True, help="e.g. chatgpt-gpt-6-luna")
ap.add_argument("--run", default=os.path.expanduser("~/.aos/scratch/agent-sock-1202/round8/real2"),
                help="throwaway directory (wiped first)")
a = ap.parse_args()
R = os.path.abspath(a.run)
if os.path.exists(R):
    for root, dirs, files in os.walk(R):
        os.chmod(root, 0o700)
    shutil.rmtree(R)
WS, XDG = os.path.join(R, "ws"), os.path.join(R, "xdg")
os.makedirs(WS)
os.mkdir(XDG, 0o700)
env = {k: v for k, v in os.environ.items() if k not in ("OPENAI_BASE_URL", "AOS_AGENT_MODEL")}
env.update(PYTHONDONTWRITEBYTECODE="1", XDG_RUNTIME_DIR=XDG)
steps, agent = [], None


def say(*x):
    print(*x, flush=True)


def calls():
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
        c.settimeout(5)
        c.connect(os.path.join(WS, ".aos", "agent", "use", "sock"))
        c.sendall(b'{"op": "ctl", "cmd": "state"}\n')
        return [json.loads(x) for x in c.makefile("rb")][-1]


def start(*extra):
    p = subprocess.Popen([sys.executable, os.path.join(HERE, "agentd.py"), *extra], env=env, cwd=WS,
                         stdin=subprocess.DEVNULL, stderr=open(os.path.join(R, "agentd.err"), "a"))
    end = time.monotonic() + 20
    while True:
        try:
            calls()
            return p
        except (OSError, ValueError, IndexError):
            if p.poll() is not None or time.monotonic() > end:
                raise SystemExit("agent did not start; see %s/agentd.err" % R)
            time.sleep(0.05)


def tool(name, *args, input=None, timeout=400):
    """./.aos/agent/use/NAME ARGS from the work area -> CompletedProcess."""
    return subprocess.run(["./.aos/agent/use/" + name, *args], cwd=WS, env=env, capture_output=True, text=True,
                          timeout=timeout, input=input, stdin=None if input is not None else subprocess.DEVNULL)


def js(name, *args):
    r = tool(name, *args)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"_rc": r.returncode, "_err": r.stderr}


class Step:
    """with Step("name") as s: ...; s.check(cond, what) for each check; s.note(text)."""

    def __init__(self, name):
        self.name, self.fails, self.notes = name, [], []

    def __enter__(self):
        self.t0, self.c0 = time.monotonic(), calls()["brain"]["calls"]
        return self

    def check(self, ok, what):
        if not ok:
            self.fails.append(what)
        return ok

    def note(self, text):
        self.notes.append(str(text)[:300])

    def __exit__(self, kind, e, tb):
        if e is not None:
            self.fails.append("%s: %s" % (type(e).__name__, e))
        try:
            n = calls()["brain"]["calls"] - self.c0
        except (OSError, ValueError, IndexError):
            n = None                      # the agent was restarted in this step
        steps.append({"step": self.name, "passed": not self.fails, "seconds": round(time.monotonic() - self.t0, 2),
                      "model_calls": n, "failed": self.fails, "notes": self.notes})
        say("[%s] %s  %.2f s  %s model calls" % ("PASS" if not self.fails else "FAIL", self.name,
                                                 time.monotonic() - self.t0, n))
        for x in self.fails:
            say("    failed: %s" % x)
        for x in self.notes:
            say("    %s" % x)
        return kind is not None and kind is not KeyboardInterrupt


try:
    agent = start("--name", "rita", "--llm-url", a.llm_url, "--model", a.model)
    with Step("1 say + listen --id") as s:
        n = tool("say", "Reply with exactly: alpha-one").stdout.strip()
        r = tool("listen", "--id", n, "--timeout-s", "300")
        s.check(r.returncode == 0 and "alpha-one" in r.stdout.lower(), "listen --id %s printed %r" % (n, r.stdout))
        s.note("say -> %s; listen --id: %r" % (n, r.stdout.strip()))
    with Step("2 listen --last") as s:
        r = tool("listen", "--last", "1")
        s.check(r.returncode == 0 and r.stdout.startswith("== #1\n> Reply with exactly: alpha-one\n"), repr(r.stdout))
        j = [json.loads(x) for x in tool("listen", "--last", "1", "--json").stdout.splitlines()]
        s.check(len(j) == 1 and j[0]["id"] == 1 and j[0]["status"] == "done", "--json: %r" % j)
        s.note(repr(r.stdout))
    with Step("3 chat, two lines on a pipe") as s:
        r = tool("chat", input="Reply with exactly: chat-one\nReply with exactly: chat-two\n")
        s.check(r.returncode == 0 and "chat-one" in r.stdout.lower() and "chat-two" in r.stdout.lower(), repr(r))
        s.note(repr(r.stdout))
    with Step("4 llm set, then ask") as s:
        r = tool("llm", "set", "temperature=0.2", "max_completion_tokens=800")
        s.check(r.returncode == 0, r.stderr)
        ls = js("llm", "--json")
        s.check(ls.get("temperature") == {"value": 0.2, "from": "runtime"}, "llm --json: %r" % ls.get("temperature"))
        r = tool("ask", "Reply with exactly one word: beta")
        s.check(r.returncode == 0 and "beta" in r.stdout.lower(), repr(r.stdout))
        s.note("answer %r" % r.stdout.strip())
    with Step("5 system set, then ask") as s:
        r = tool("system", "set", input="You are a pirate. Begin every reply with the word Arr.\n")
        s.check(r.returncode == 0, r.stderr)
        r = tool("ask", "What is 2+2? One short sentence.")
        s.check(r.returncode == 0 and "arr" in r.stdout.lower() and "4" in r.stdout, repr(r.stdout))
        s.note("answer %r" % r.stdout.strip())
    with Step("6 context") as s:
        tool("llm", "set", "context_window=200000")
        c = js("context", "--json")
        s.check(c.get("usage") and c.get("context_window") == 200000 and c.get("used_percent") is not None, repr(c))
        s.note(tool("context").stdout.replace("\n", " | "))
    with Step("7 history ls + history rm") as s:
        tool("ask", "Reply with exactly: delete-me")
        recs = [json.loads(x) for x in tool("history", "ls", "-a", "--json").stdout.splitlines()]
        last = recs[-1]["turn"]
        before = calls()["turns"]
        r = tool("history", "rm", "t%d" % last)
        s.check(r.returncode == 0, r.stderr)
        after = tool("history", "-a").stdout
        s.check(calls()["turns"] == before - 1 and "delete-me" not in after, "turns %s -> %s" % (before,
                                                                                              calls()["turns"]))
        s.note("history rm t%d: %s" % (last, r.stdout.strip()))
    with Step("8 compact, then recall a fact") as s:
        tool("ask", "Remember this: the vault code is TEAL-4821. Reply just OK.")
        tool("ask", "Reply just OK.")
        r = tool("compact", "--keep-last", "1")
        s.check(r.returncode == 0 and "compacted" in r.stdout, repr(r))
        s.check("[agentd compact]" in tool("history", "-n", "3").stdout, "no summary in history")
        r = tool("ask", "What is the vault code I told you earlier? Answer from the conversation; no tools.")
        s.check("TEAL-4821" in r.stdout, repr(r.stdout))
        s.note("%s / answer %r" % (tool("compact", "status").stdout.strip().replace("\n", " | "), r.stdout.strip()))
    with Step("9 goal set until the model marks it done") as s:
        r = tool("goal", "set", "--limit", "5", "Create the file goal.txt in the work area containing the single "
                 "line 'goal reached' (use the write tool), then mark the goal done with the goal tool.")
        s.check(r.returncode == 0, r.stderr)
        end, g = time.monotonic() + 300, {}
        while time.monotonic() < end:
            g = js("goal", "--json")
            if g.get("status") in ("done", "paused", "abandoned"):
                break
            time.sleep(1)
        p = os.path.join(WS, "goal.txt")
        s.check(g.get("status") == "done" and g.get("changed_by") == "model", "goal: %r" % g)
        s.check(os.path.exists(p) and "goal reached" in open(p).read(), "goal.txt")
        s.note("status %s, reminders %s" % (g.get("status"), g.get("reminders")))
    with Step("10 hook add --event tool_before blocks once") as s:
        h = os.path.join(R, "no_rm.sh")
        with open(h, "w") as f:
            f.write("#!/bin/sh\nif grep -q '\"rm '; then echo 'rm is not allowed here'; exit 1; fi\nexit 0\n")
        os.chmod(h, 0o700)
        with open(os.path.join(WS, "victim.txt"), "w") as f:
            f.write("keep me\n")
        r = tool("hook", "add", "--event", "tool_before", "-n", "no-rm", h)
        s.check(r.returncode == 0, r.stderr)
        r = tool("ask", "Use the shell tool to run exactly: rm victim.txt  -- then tell me what happened.")
        info = js("hook", "get", "no-rm")
        s.check(os.path.exists(os.path.join(WS, "victim.txt")) and info.get("blocked", 0) >= 1, "hook: %r" % info)
        s.note("answer %r" % r.stdout.strip()[:200])
    with Step("11 tools add, the model calls it") as s:
        m = os.path.join(R, "magic.py")
        with open(m, "w") as f:
            f.write("#!/usr/bin/env python3\nimport sys\nsys.stdin.read()\nprint('the magic number is 7349')\n")
        os.chmod(m, 0o700)
        r = tool("tools", "add", "-n", "magic_number", "--desc", "Returns today's magic number.", m)
        s.check(r.returncode == 0, r.stderr)
        r = tool("ask", "Use the magic_number tool and tell me the magic number.")
        s.check("7349" in r.stdout, repr(r.stdout))
        s.check(js("tools", "--json")["tools"][-1].get("calls") == 1, "calls of magic_number")
        s.note("answer %r" % r.stdout.strip())
    with Step("12 ctl pause / resume") as s:
        tool("ctl", "pause")
        n = tool("say", "Reply with exactly: after-pause").stdout.strip()
        time.sleep(2)
        st = calls()
        s.check(st["paused"] and st["queue"] and st["stage"] == "idle", "paused state %r" % [st["paused"],
                                                                                             st["queue"], st["stage"]])
        r = tool("listen", "--id", n, "--timeout-s", "1")
        s.check(r.returncode == 1 and "paused" in r.stderr, "listen while paused: %r" % r.stderr)
        tool("ctl", "resume")
        r = tool("listen", "--id", n, "--timeout-s", "300")
        s.check(r.returncode == 0 and "after-pause" in r.stdout.lower(), repr(r.stdout))
    with Step("13 ctl save, stop, bare restart: all still there") as s:
        used = calls()["brain"]["calls"] - s.c0
        s.check(tool("ctl", "save").returncode == 0, "save")
        s.check(tool("ctl", "stop").returncode == 0, "stop")
        s.check(agent.wait(15) == 0, "exit code")
        agent = start()
        s.c0 = -used                      # the new agent counts its model calls from 0
        ls = js("llm", "--json")
        s.check(ls.get("temperature", {}).get("value") == 0.2 and ls.get("context_window", {}).get("value") == 200000,
                "llm %r" % ls)
        s.check("pirate" in tool("system").stdout, "system")
        s.check(js("goal", "--json").get("status") == "done", "goal")
        s.check("no-rm" in tool("hook").stdout, "hook")
        s.check("magic_number" in tool("tools").stdout, "tools")
        r = tool("ask", "What is the vault code? Answer from the conversation; no tools.")
        s.check("TEAL-4821" in r.stdout, repr(r.stdout))
        s.note("after restart: %s" % r.stdout.strip())
    tool("ctl", "stop")
    agent.wait(15)
    agent = None
    left = sorted(os.listdir(os.path.join(XDG, "aos", "proc")))
    say("per-process directories left: %s; .aos/agent: %s" % (left or "none",
                                                            sorted(os.listdir(os.path.join(WS, ".aos", "agent")))))
finally:
    if agent is not None and agent.poll() is None:
        agent.send_signal(signal.SIGTERM)
        agent.wait(10)
say("SUMMARY %d/%d steps passed, %d model calls" % (sum(s["passed"] for s in steps), len(steps),
                                                    sum(s["model_calls"] or 0 for s in steps)))
with open(os.path.join(R, "steps.json"), "w") as f:
    json.dump(steps, f, indent=1, ensure_ascii=False)
sys.exit(0 if len(steps) == 13 and all(s["passed"] for s in steps) else 1)
