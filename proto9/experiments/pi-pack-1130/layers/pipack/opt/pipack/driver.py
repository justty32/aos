#!/usr/bin/python3
"""driver.py: the agent proc's main program in the pi pack (started by the small init): compares a command run as pi's
child with the same command run through /.aos/kernel/exec, tests the wrappers (output, exit code, stdin, cwd, env, signals,
time), runs pi (version, a scripted fake brain, and the real model when the plan says so) with shellPath = a wrapper,
and after each step asks the init (/aosreq/sock "list") what is still alive. Plan: /out/plan.json; result:
/out/driver.json; pi's JSON events: /out/pi-*.jsonl."""

import json
import os
import signal
import socket
import statistics
import subprocess
import sys
import time

OUT = "/out"
PLAN = json.load(open(os.path.join(OUT, "plan.json")))
R = {"errors": [], "steps": {}}
NODE = "/node/bin/node"
PI = "/pi/dist/bundle/cli.js"
LAUNCH = "/pisb/launch.mjs"
WRAP = {"plain": "/opt/pipack/aos-sh-plain", "guard": "/opt/pipack/aos-sh"}
SHOW = "/opt/pipack/show.py"


def log(*a):
    print("driver:", *a, flush=True)


def save():
    tmp = os.path.join(OUT, ".driver.json")
    with open(tmp, "w") as f:
        json.dump(R, f, indent=1)
    os.replace(tmp, os.path.join(OUT, "driver.json"))


class Init:
    """the small init's request socket (the same one /.aos/kernel/exec uses): list, kill, forget what this agent started"""

    def __init__(self):
        self.s = None
        self.buf = b""

    def ask(self, **req):
        for _ in (0, 1):
            try:
                if self.s is None:
                    self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                    self.s.settimeout(10)
                    self.s.connect("/aosreq/sock")
                    self.buf = b""
                self.s.sendall((json.dumps(req) + "\n").encode())
                while b"\n" not in self.buf:
                    b = self.s.recv(65536)
                    if not b:
                        raise OSError("closed")
                    self.buf += b
                line, self.buf = self.buf.split(b"\n", 1)
                rep = json.loads(line)
                if rep.get("closing") or str(rep.get("error", "")).startswith("idle"):
                    self.s.close()
                    self.s = None
                    if str(rep.get("error", "")).startswith("idle"):
                        continue
                return rep
            except OSError:
                if self.s:
                    self.s.close()
                self.s = None
        return {"ok": False, "error": "no answer"}

    def alive(self):
        rep = self.ask(op="list")
        return sorted(p["name"] for p in rep.get("procs", []) if p.get("state") != "dead"), rep

    def sweep(self):
        """kill and forget everything this agent started that is still listed (cleanup after a test)"""
        rep = self.ask(op="list")
        done = []
        for p in rep.get("procs", []):
            if p.get("state") != "dead":
                self.ask(op="kill", name=p["name"], signal="KILL")
                self.ask(op="wait", name=p["name"], timeout=5)
            self.ask(op="forget", name=p["name"])
            done.append(p["name"])
        return done


INIT = Init()


def run(argv, inp=None, cwd="/work", env=None, timeout=60):
    t = time.monotonic()
    p = subprocess.run(argv, input=inp, cwd=cwd, env=env, capture_output=True, timeout=timeout)
    return {"rc": p.returncode, "out": p.stdout.decode("utf-8", "replace"), "err": p.stderr.decode("utf-8", "replace"),
            "ms": round((time.monotonic() - t) * 1000, 2)}


def pi_env(**extra):
    e = dict(os.environ)
    e.update({"PI_SESSION_ID": "sess-driver", "PI_PROVIDER": "driver-test", "PI_MODEL": "driver-model",
              "AI_AGENT": "pi", "PI_CODING_AGENT": "true", "MARK_FROM_PI": "only-in-pi"})
    e.update(extra)
    return e


def step_facts():
    """the same program as pi's child and through each wrapper: what differs"""
    with open("/work/from-pi.txt", "w") as f:
        f.write("written by pi's side into /work\n")
    with open("/tmp/from-pi.txt", "w") as f:
        f.write("written by pi's side into /tmp\n")
    with open("/home/from-pi.txt", "w") as f:
        f.write("written by pi's side into /home\n")
    os.makedirs("/work/sub", exist_ok=True)
    r = {"self": json.loads(run([SHOW], cwd="/work/sub", env=pi_env())["out"])}
    r["child"] = json.loads(run(["/bin/bash", "-c", SHOW], cwd="/work/sub", env=pi_env())["out"])
    for k, w in WRAP.items():
        x = run([w, "-c", SHOW], cwd="/work/sub", env=pi_env())
        try:
            r["sibling_" + k] = json.loads(x["out"])
        except ValueError:
            r["sibling_" + k] = {"bad": x}
    R["steps"]["facts"] = r


def step_basics():
    """output, exit code, stderr, stdin, signal exit, for each wrapper and for plain bash"""
    cases = {
        "echo": ("echo hi", None),
        "streams_exit7": ("echo out; echo err >&2; exit 7", None),
        "stdin": ("cat; echo \"[cat rc=$?]\"", b"data-from-stdin\n"),
        "self_term": ("kill -TERM $$", None),
        "big_output": ("seq 1 20000 | tail -n 1; seq 1 20000 | wc -c", None),
    }
    r = {}
    for who, argv0 in (("bash", ["/bin/bash", "-c"]), ("plain", [WRAP["plain"], "-c"]),
                       ("guard", [WRAP["guard"], "-c"])):
        r[who] = {name: run(argv0 + [cmd], inp=inp, env=pi_env()) for name, (cmd, inp) in cases.items()}
    R["steps"]["basics"] = r


def step_cancel():
    """pi cancels a command (abort, or the bash tool's timeout) with SIGKILL to the process group it made (detached:
    a new session). Do the same here to each wrapper, then ask the init what is still alive. Also SIGTERM (polite)."""
    r = {}
    for k, how in (("plain", signal.SIGKILL), ("guard", signal.SIGKILL), ("plain_term", signal.SIGTERM)):
        w = WRAP["plain" if k.startswith("plain") else "guard"]
        before, _ = INIT.alive()
        t = time.monotonic()
        p = subprocess.Popen([w, "-c", "echo started; sleep 30; echo NOT-CANCELLED"], cwd="/work", env=pi_env(),
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        first = p.stdout.readline().decode().strip()   # the entry copies output every 0.5 s: it is running now
        os.killpg(p.pid, how)
        rc = p.wait()
        t_kill = time.monotonic()
        time.sleep(2.0)
        after, rep = INIT.alive()
        rest = p.stdout.read().decode() + p.stderr.read().decode()
        r[k] = {"first_line": first, "rc": rc, "signal": how.name, "alive_before": before, "alive_2s_after": after,
                "list": rep.get("procs"), "after_kill_output": rest[-400:],
                "to_kill_ms": round((t_kill - t) * 1000, 1), "swept": INIT.sweep()}
    R["steps"]["cancel"] = r


def step_latency(n):
    def med(xs):
        xs = sorted(xs)
        return {"median_ms": round(statistics.median(xs), 2), "p90_ms": round(xs[int(len(xs) * 0.9) - 1], 2),
                "min_ms": round(xs[0], 2), "n": len(xs)}
    kinds = {"bash -c true (child)": ["/bin/bash", "-c", "true"],
             "/.aos/kernel/exec /bin/true": ["/.aos/kernel/exec", "/bin/true"],
             "aos-sh-plain -c true": [WRAP["plain"], "-c", "true"],
             "aos-sh -c true": [WRAP["guard"], "-c", "true"]}
    xs = {k: [] for k in kinds}
    for _ in range(n):   # round robin, so a slow moment does not hit one kind only
        for k, argv in kinds.items():
            x = run(argv, env=pi_env())
            if x["rc"] != 0:
                R["errors"].append("latency %s: rc %s %s" % (k, x["rc"], x["err"][-200:]))
            xs[k].append(x["ms"])
            time.sleep(0.02)
    R["steps"]["latency"] = {k: med(v) for k, v in xs.items()}


def pi_run(tag, home, llm, port, provider, model, prompt, timeout):
    argv = [NODE, LAUNCH, "--llm", llm, "--port", str(port), "--", PI, "--mode", "json", "--no-session",
            "--provider", provider, "--model", model, "--thinking", "off", prompt]
    env = dict(os.environ, HOME=home)
    before, _ = INIT.alive()
    t = time.monotonic()
    with open(os.path.join(OUT, "pi-%s.jsonl" % tag), "wb") as o, open(os.path.join(OUT, "pi-%s.err" % tag), "wb") as e:
        p = subprocess.Popen(argv, cwd="/work", env=env, stdout=o, stderr=e, stdin=subprocess.DEVNULL)
        try:
            rc = p.wait(timeout)
        except subprocess.TimeoutExpired:
            p.kill()
            rc = "timeout"
    dur = round(time.monotonic() - t, 2)
    time.sleep(1.0)
    after, rep = INIT.alive()
    R["steps"]["pi-" + tag] = {"rc": rc, "seconds": dur, "home": home, "alive_before": before,
                               "alive_1s_after": after, "list": rep.get("procs"), "swept": INIT.sweep()}
    log("pi %s: rc %s in %.1f s; alive after: %s" % (tag, rc, dur, after))


def main():
    log("up: pid %d, cwd %s" % (os.getpid(), os.getcwd()))
    steps = [("facts", step_facts), ("basics", step_basics), ("cancel", step_cancel),
             ("latency", lambda: step_latency(PLAN.get("n", 15)))]
    for name, fn in steps:
        try:
            fn()
            log("step %s done" % name)
        except Exception as e:  # noqa: BLE001 -- record and go on
            R["errors"].append("%s: %r" % (name, e))
        save()
    for tag, argv in (("version", [NODE, PI, "--version"]), ("help", [NODE, PI, "--help"])):
        try:
            R["steps"]["pi-" + tag] = run(argv, env=dict(os.environ, HOME="/home/guard"))
        except Exception as e:  # noqa: BLE001
            R["errors"].append("pi %s: %r" % (tag, e))
    save()
    for k in ("guard", "plain"):
        try:
            pi_run("fake-" + k, "/home/" + k, "/llmfake", 8788, "fake", "fake-brain", PLAN["fake_prompt"], 120)
        except Exception as e:  # noqa: BLE001
            R["errors"].append("pi fake %s: %r" % (k, e))
        save()
    for i, prompt in enumerate(PLAN.get("real_prompts", [])):
        try:
            pi_run("real-%d" % (i + 1), "/home/guard", "/llm", 8787, "aosllm", PLAN["real_model"], prompt, 240)
        except Exception as e:  # noqa: BLE001
            R["errors"].append("pi real %d: %r" % (i + 1, e))
        save()
    R["end_alive"] = INIT.alive()[0]
    R["end_swept"] = INIT.sweep()
    save()
    log("done; errors %d" % len(R["errors"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
