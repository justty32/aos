#!/usr/bin/env python3
"""pi-pack-1130 run.py: pi lives in a pack behind the scenario's small init; its bash tool's shell is a wrapper that
sends each command to /.aos/kernel/exec (a sibling proc started by the kernel). Builds the packs, runs one private aos-daemon
(init = sinit.py, agent = driver.py in the pi pack), checks what came back; PASS/FAIL lines and a SUMMARY line.

  python3 run.py                  # no-model part always; the real model part when the model is listed upstream
  python3 run.py --real no        # never call a model (the fake brain still drives pi through its tools)
  python3 run.py --keep           # keep the temp folder
  python3 run.py --node N --pi-pkg D   # node binary and pi package folder (or $PIPACK_NODE, $PIPACK_PI_PKG);
                                       # default: the home machine's fnm node v24.14.1 and the pi installed beside it

The real model part never uses a claude-* / anthropic model (refused here). Real requests are counted in a budget file
outside the repo (default ~/.aos/scratch/pi-pack-1130/budget.json, cap --limit for all runs together)."""

import argparse
import glob
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(EXP))
PACK = os.path.join(EXP, "pack-1129", "pack")
SINIT_LAYER = os.path.join(EXP, "pack-1129", "scenario", "layers", "sinit")
ENTRY = os.path.join(SINIT_LAYER, "opt", "sinit", "entry.py")
PISB = os.path.join(EXP, "pi-sandbox-1127")
LAUNCH = os.path.join(PISB, "launch.mjs")
PROXY = os.path.join(PISB, "llm_proxy.py")
DAEMON_BIN = os.environ.get("AOS_DAEMON_BIN") or os.path.join(REPO, "proto9", "cpp", "aos-daemon", "build", "bin",
                                                               "aos-daemon")
NODE_DIR = os.path.expanduser("~/.local/share/fnm/node-versions/v24.14.1/installation")   # the default (home machine)
NODE = os.environ.get("PIPACK_NODE") or os.path.join(NODE_DIR, "bin", "node")          # --node beats both
PI_PKG = (os.environ.get("PIPACK_PI_PKG") or
          os.path.join(NODE_DIR, "lib", "node_modules", "@earendil-works", "pi-coding-agent"))   # --pi-pkg beats both
LAYERS = os.path.join(HERE, "layers")
MARK = "pipack1130"
UID = os.getuid()
USER_CG = "/sys/fs/cgroup/user.slice/user-%d.slice/user@%d.service" % (UID, UID)

FAKE_PROMPT = "pipack fake task: follow the script."
FAKE_SCRIPT = [{"when": "pipack fake task", "steps": [
    {"tool": "bash", "args": {"command": "/opt/pipack/show.py --short; echo PI_PROVIDER=$PI_PROVIDER"}},
    {"tool": "write", "args": {"path": "fake-hello.txt", "content": "hi\n"}},
    {"tool": "bash", "args": {"command": "cat fake-hello.txt"}},
    {"tool": "bash", "args": {"command": "echo before-sleep; sleep 30; echo after-sleep", "timeout": 2}},
    {"text": "FAKE DONE (scripted fake brain)"}]}]
REAL_PROMPTS = [
    "Run this exact command with your bash tool: uname -r; cat /proc/self/cgroup -- then tell me the Linux kernel "
    "version in one short sentence.",
    "Using only your bash tool, create a file hello.txt in the current directory containing the word hi, then cat it "
    "and tell me in one short sentence what it printed.",
]

RES = []


def say(s=""):
    print(s, flush=True)


def check(name, ok, detail=""):
    RES.append((name, bool(ok)))
    say("%s  %s%s" % ("PASS" if ok else "FAIL", name, ("  -- " + detail) if detail else ""))


def info(name, detail):
    say("INFO  %s  -- %s" % (name, detail))


def sh(argv, **kw):
    return subprocess.run(argv, capture_output=True, text=True, **kw)


def jsonl(p):
    out = []
    try:
        for line in open(p, encoding="utf-8", errors="replace"):
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    except OSError:
        pass
    return out


def write(p, text, mode=0o644):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(text)
    os.chmod(p, mode)


def snapshot():
    """processes and mounts that carry this run's mark (a leftover check before and after)"""
    me, p = set(), os.getpid()
    while p > 1:
        me.add(p)
        try:
            p = int(re.search(r"^PPid:\s+(\d+)", open("/proc/%d/status" % p).read(), re.M).group(1))
        except (OSError, AttributeError):
            break
    procs = []
    for q in sh(["pgrep", "-u", str(UID), "-f", MARK]).stdout.split():
        q = int(q)
        try:
            cmd = open("/proc/%d/cmdline" % q, "rb").read().replace(b"\0", b" ").decode(errors="replace")
        except OSError:
            continue
        if q not in me and "pgrep" not in cmd:
            procs.append(q)
    return {"procs": sorted(procs), "mounts": [l.strip() for l in open("/proc/self/mountinfo") if MARK in l],
            "tmps": sorted(glob.glob(os.path.join(tempfile.gettempdir(), MARK + "-*")))}


def stop(p):
    if p is not None and p.poll() is None:
        p.send_signal(signal.SIGTERM)
        try:
            p.wait(5)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(5)


def pack_build(args):
    r = sh([sys.executable, PACK, "build"] + args)
    if r.returncode:
        raise RuntimeError("pack build %s failed: %s %s" % (args[:2], r.stdout, r.stderr))
    return r.stdout


def model_ok(model, upstream):
    """(usable, why): never a Claude / Anthropic model; it must be listed by the upstream"""
    if re.search(r"claude|anthropic|opus|sonnet|haiku|fable", model, re.I):
        return False, "refused: %s is a Claude / Anthropic model (this experiment must not use one)" % model
    try:
        with urllib.request.urlopen(upstream.rstrip("/") + "/models", timeout=5) as r:
            ids = [m.get("id") for m in json.load(r).get("data", [])]
    except Exception as e:  # noqa: BLE001
        return False, "upstream %s not reachable: %s" % (upstream, e)
    if model not in ids:
        return False, "%s not listed by %s" % (model, upstream)
    return True, "listed by %s" % upstream


def pi_config(home, shell, model):
    models = {"providers": {
        "fake": {"name": "scripted fake brain (llm proxy --fake)", "baseUrl": "http://127.0.0.1:8788/v1",
                 "api": "openai-completions", "apiKey": "fake-key-pi-never-sees-a-real-one",
                 "compat": {"supportsDeveloperRole": False, "supportsStore": False, "maxTokensField": "max_tokens"},
                 "models": [{"id": "fake-brain", "name": "fake brain", "contextWindow": 100000, "maxTokens": 1000,
                             "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0}}]},
        "aosllm": {"name": "aos /llm", "baseUrl": "http://127.0.0.1:8787/v1", "api": "openai-completions",
                   "apiKey": "fake-key-pi-never-sees-a-real-one",
                   "compat": {"supportsDeveloperRole": False, "supportsStore": False, "maxTokensField": "max_tokens"},
                   "models": [{"id": model, "name": model + " via /llm", "contextWindow": 200000, "maxTokens": 4096,
                               "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0}}]}}}
    write(os.path.join(home, ".pi", "agent", "models.json"), json.dumps(models, indent=2) + "\n")
    write(os.path.join(home, ".pi", "agent", "settings.json"),
          json.dumps({"defaultProvider": "fake", "defaultModel": "fake-brain", "shellPath": shell}, indent=2) + "\n")


def events(path):
    ev = jsonl(path)
    asst = [e["message"] for e in ev if e.get("type") == "message_end" and e.get("message", {}).get("role") == "assistant"]
    tools = [{"tool": e.get("toolName"), "args": e.get("args")} for e in ev if e.get("type") == "tool_execution_start"]
    ends = [{"tool": e.get("toolName"), "error": bool(e.get("isError")),
             "text": " ".join(c.get("text", "") for c in (e.get("result") or {}).get("content", [])
                              if isinstance(c, dict))[:1500]} for e in ev if e.get("type") == "tool_execution_end"]
    final = " ".join(c.get("text", "").strip() for c in asst[-1].get("content", [])
                     if c.get("type") == "text") if asst else ""
    return {"assistant": len(asst), "errors": [m.get("errorMessage") for m in asst if m.get("stopReason") == "error"],
            "models": sorted({m.get("model") for m in asst if m.get("model")}), "tools": tools, "ends": ends,
            "final": final, "usage": [m.get("usage", {}).get("totalTokens") for m in asst]}


SIB_RE = re.compile(r"/p-pi-\d+/p-pi\.x[0-9a-f]{8}-\d+/self")
SELF_RE = re.compile(r"/p-pi-\d+/self$")


def main():
    global NODE, PI_PKG
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", choices=("auto", "yes", "no"), default="auto")
    ap.add_argument("--model", default="chatgpt-gpt-6-luna-nothink", help="non-Claude model id at the upstream")
    ap.add_argument("--upstream", default="http://127.0.0.1:4000/v1")
    ap.add_argument("--budget-file", default=os.path.expanduser("~/.aos/scratch/pi-pack-1130/budget.json"))
    ap.add_argument("--limit", type=int, default=12, help="real requests, all runs together (budget file)")
    ap.add_argument("--n", type=int, default=15, help="samples per kind for the latency")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--json", help="write the collected results here")
    ap.add_argument("--node", default=NODE, help="node binary (default: $PIPACK_NODE, else the home machine's fnm node; "
                    "now %(default)s)")
    ap.add_argument("--pi-pkg", default=PI_PKG, help="the @earendil-works/pi-coding-agent folder (default: $PIPACK_PI_PKG, else "
                    "the one beside the fnm node; now %(default)s)")
    a = ap.parse_args()
    NODE, PI_PKG = os.path.abspath(a.node), os.path.abspath(a.pi_pkg)

    say("pi-pack-1130: Linux %s, %s" % (os.uname().release, time.strftime("%Y-%m-%d %H:%M:%S")))
    for p in (PACK, ENTRY, LAUNCH, PROXY, NODE, os.path.join(PI_PKG, "dist", "bundle", "cli.js")):
        if not os.path.exists(p):
            raise SystemExit("missing: " + p)
    for _ in range(12):   # another agent may be rebuilding the daemon: wait a little
        if os.access(DAEMON_BIN, os.X_OK):
            break
        say("waiting for %s (being rebuilt?)" % DAEMON_BIN)
        time.sleep(5)
    else:
        raise SystemExit("missing: " + DAEMON_BIN)

    real = False
    if a.real != "no":
        real, why = model_ok(a.model, a.upstream)
        info("model", "%s: %s" % (a.model, why))
        if a.real == "yes" and not real:
            raise SystemExit("--real yes but the model is not usable: " + why)
    before = snapshot()
    T = tempfile.mkdtemp(prefix=MARK + "-")
    procs = []
    daemon = None
    D, I = {}, {}
    try:
        for d in ("work", "out", "chan/pi", "packs", "llmfake", "llm", "state", "home"):
            os.makedirs(os.path.join(T, d), exist_ok=True)
        pi_config(os.path.join(T, "home", "guard"), "/opt/pipack/aos-sh", a.model)
        pi_config(os.path.join(T, "home", "plain"), "/opt/pipack/aos-sh-plain", a.model)
        write(os.path.join(T, "state", "fake_script.json"), json.dumps(FAKE_SCRIPT, indent=1))
        plan = {"n": a.n, "fake_prompt": FAKE_PROMPT, "real_prompts": REAL_PROMPTS if real else [],
                "real_model": a.model}
        write(os.path.join(T, "out", "plan.json"), json.dumps(plan, indent=1))

        # the llm proxy kernel of pi-sandbox-1127 (unchanged), on the host: a fake one always, the real one if usable
        procs.append(subprocess.Popen(
            [sys.executable, PROXY, "--dir", os.path.join(T, "llmfake"), "--budget", os.path.join(T, "state", "fb.json"),
             "--limit", "1000", "--log", os.path.join(T, "state", "fake-ledger.jsonl"), "--model", "fake-brain",
             "--fake", "--fake-script", os.path.join(T, "state", "fake_script.json")],
            stdout=subprocess.DEVNULL, stderr=open(os.path.join(T, "state", "fake-proxy.err"), "w"),
            start_new_session=True))
        if real:
            os.makedirs(os.path.dirname(a.budget_file), exist_ok=True)
            procs.append(subprocess.Popen(
                [sys.executable, PROXY, "--dir", os.path.join(T, "llm"), "--budget", a.budget_file,
                 "--limit", str(a.limit), "--log", os.path.join(T, "state", "ledger.jsonl"), "--model", a.model,
                 "--upstream", a.upstream],
                stdout=subprocess.DEVNULL, stderr=open(os.path.join(T, "state", "proxy.err"), "w"),
                start_new_session=True))
        end = time.monotonic() + 10
        while time.monotonic() < end and not (os.path.exists(os.path.join(T, "llmfake", "sock")) and
                                              (not real or os.path.exists(os.path.join(T, "llm", "sock")))):
            time.sleep(0.02)
        for d in ("llmfake",) + (("llm",) if real else ()):
            if not os.path.exists(os.path.join(T, d, "sock")):
                raise SystemExit("the llm proxy for /%s did not come up (a TMPDIR path too long for a unix socket?): %s"
                                 % (d, open(os.path.join(T, "state", ("fake-" if d == "llmfake" else "") + "proxy.err"))
                                    .read()[-300:]))

        # packs: the init's, pi's (the agent), the tool pack inside pi's (where /.aos/kernel/exec starts the sibling)
        packs = os.path.join(T, "packs")
        t = time.monotonic()
        pack_build(["-o", os.path.join(packs, "init"), os.path.join(LAYERS, "base"), SINIT_LAYER,
                    "--at", "/usr=/usr", "--rw", "/chan=" + os.path.join(T, "chan"), "--at", "/packs=" + packs,
                    "--env", "PYTHONDONTWRITEBYTECODE=1", "--desc", "the small init of pack-1129/scenario", "-q"])
        out_pi = pack_build(
            ["-o", os.path.join(packs, "pi"), os.path.join(LAYERS, "base"), os.path.join(LAYERS, "pipack"),
             "--at", "/usr=/usr", "--at", "/node/bin/node=" + NODE, "--at", "/pi=" + PI_PKG,
             "--at", "/pisb/launch.mjs=" + LAUNCH, "--at", "/llmfake=" + os.path.join(T, "llmfake")] +
            (["--at", "/llm=" + os.path.join(T, "llm")] if real else []) +
            ["--at", "/aosreq=" + os.path.join(T, "chan", "pi"),
             "--rw", "/work=" + os.path.join(T, "work"), "--rw", "/home=" + os.path.join(T, "home"),
             "--rw", "/out=" + os.path.join(T, "out"),
             "--exec", ENTRY, "--env", "AOS_EXEC_PACK=tool",
             "--env", "HOME=/home/guard", "--env", "PATH=/node/bin:/usr/local/bin:/usr/bin:/bin",
             "--env", "LANG=C.UTF-8", "--env", "PI_OFFLINE=1", "--env", "PI_SKIP_VERSION_CHECK=1",
             "--env", "PI_TELEMETRY=0", "--env", "PYTHONDONTWRITEBYTECODE=1",
             "--mem", "2G", "--pids", "512", "--tmp-size", "256m", "--desc", "pi-pack-1130: pi (the agent)"])
        pack_build(["-o", os.path.join(packs, "tool"), "--inside", os.path.join(packs, "pi"), "--mem", "1G",
                    "--pids", "128", "--desc", "pi-pack-1130: where pi's commands run (/.aos/kernel/exec)", "-q"])
        build_ms = round((time.monotonic() - t) * 1000, 1)
        pj = json.load(open(os.path.join(packs, "pi", "pack.json")))
        tj = json.load(open(os.path.join(packs, "tool", "pack.json")))
        ex = [e for e in pj["ns"] if e.get("dst") == "/.aos/kernel/exec"]
        check("pack build: init, pi, tool (inside pi) in %.0f ms; pi's /.aos/kernel/exec is the scenario's entry.py" % build_ms,
              ex and ex[0].get("src") == ENTRY, "net %s, layers base pipack + /usr + node + pi" % pj.get("net"))
        cover = [e for e in tj["ns"] if e.get("dst") == "/.aos/kernel/exec"]
        check("tool pack: /.aos/kernel/exec covered by no-exec (a command cannot start more siblings)",
              cover and cover[0].get("src", "").endswith("/.aos/pack/no-exec"))
        say("    " + " | ".join(out_pi.strip().splitlines()[:4]))

        # the small init (pack-1129/scenario, unchanged) starts the agent: driver.py in the pi pack
        write(os.path.join(T, "chan", "sinit.json"), json.dumps({"host_packs": packs, "agents": [
            {"name": "pi", "pack": "pi", "packs": ["tool"], "argv": ["/usr/bin/python3", "-u", "/opt/pipack/driver.py"],
             "cwd": "/work", "stdout": os.path.join(T, "pi.out"), "stderr": os.path.join(T, "pi.err")}]}))
        ij = json.load(open(os.path.join(packs, "init", "pack.json")))
        init = {k: v for k, v in ij.items() if k != "description"}
        init.update(name="init", argv=["/usr/bin/python3", "-u", "/opt/sinit/sinit.py", "/chan/sinit.json"], cwd="/",
                    stdout=os.path.join(T, "init.out"), stderr=os.path.join(T, "init.err"))
        init["locks"] = dict(init.get("locks", {}), landlock=True)
        write(os.path.join(T, "init.json"), json.dumps(init))
        write(os.path.join(T, "daemon.json"), json.dumps({"init": "init.json", "on_init_exit": "exit",
                                                          "exit_code": "init", "cgroup": "auto"}))
        say("--- daemon up; the driver runs in the pi pack (log below)")
        t_d = time.monotonic()
        with open(os.path.join(T, "daemon.out"), "w") as o, open(os.path.join(T, "daemon.err"), "w") as e:
            daemon = subprocess.Popen([DAEMON_BIN, os.path.join(T, "daemon.json")], stdout=o, stderr=e,
                                      stdin=subprocess.DEVNULL)
        try:
            rc = daemon.wait(900)
        except subprocess.TimeoutExpired:
            say("daemon still running after 900 s: SIGTERM to the PID we started")
            stop(daemon)
            rc = daemon.returncode
        daemon_s = round(time.monotonic() - t_d, 1)
        for f in ("pi.out", "pi.err"):
            txt = open(os.path.join(T, f)).read().strip() if os.path.exists(os.path.join(T, f)) else ""
            for l in txt.splitlines()[-30:]:
                say("    %s: %s" % (f, l))
        try:
            D = json.load(open(os.path.join(T, "out", "driver.json")))
        except (OSError, ValueError) as e:
            D = {"errors": ["no driver.json: %s" % e], "steps": {}}
        try:
            I = json.load(open(os.path.join(T, "chan", "init-result.json")))
        except (OSError, ValueError) as e:
            I = {"errors": ["no init-result.json: %s" % e]}
        check("daemon exit 0 (init and agent ended well) in %.1f s" % daemon_s, rc == 0,
              "rc %s; daemon stderr tail: %s" % (rc, " | ".join(open(os.path.join(T, "daemon.err")).read()
                                                                 .strip().splitlines()[-3:])))
        check("init: no errors", not I.get("errors"), str(I.get("errors"))[:300])
        check("driver: no errors", not D.get("errors"), str(D.get("errors"))[:600])
        S = D.get("steps", {})
        collected = {"driver": D, "init_procs": I.get("procs"), "init_rejected": I.get("rejected"),
                     "init_peers_refused": I.get("peers_refused"), "daemon_s": daemon_s, "build_ms": build_ms}

        # ---- the same program, as pi's child and through /.aos/kernel/exec
        F = S.get("facts", {})
        me, ch, sg, sp = F.get("self", {}), F.get("child", {}), F.get("sibling_guard", {}), F.get("sibling_plain", {})
        check("child of pi: same cgroup as pi (.../p-pi-N/self), pi's pid in its parent chain",
              SELF_RE.search(ch.get("cgroup", "")) and ch.get("cgroup") == me.get("cgroup")
              and me.get("ppid") in [c["pid"] for c in ch.get("chain", [])], ch.get("cgroup"))
        for k, x in (("guard", sg), ("plain", sp)):
            chain = x.get("chain", [])
            check("through %s: a sibling proc of its own (.../p-pi-N/p-pi.x<hex>-M/self), none of pi's processes "
                  "in its parent chain" % ("aos-sh" if k == "guard" else "aos-sh-plain"),
                  SIB_RE.search(x.get("cgroup", "")) and me.get("pid") not in [c["pid"] for c in chain]
                  and me.get("ppid") not in [c["pid"] for c in chain],
                  "%s; chain %s" % (x.get("cgroup"), " <- ".join("%s %s" % (c.get("pid"), c.get("comm")) for c in chain)))
        if sg.get("seen") and sp.get("seen") and ch.get("seen"):
            ekeys = lambda d: set(d.get("env", {}))   # noqa: E731
            info("env: only in the child", sorted(ekeys(ch) - ekeys(sp)))
            info("env: only in the sibling (aos-sh-plain)", sorted(ekeys(sp) - ekeys(ch)))
            info("env: same name, other value (child vs sibling)", ["%s: %r vs %r" % (k, ch["env"][k], sp["env"][k])
                                                                   for k in sorted(ekeys(ch) & ekeys(sp))
                                                                   if ch["env"][k] != sp["env"][k]])
            info("env: aos-sh adds to the sibling", sorted(ekeys(sg) - ekeys(sp)))
            check("cwd: the sibling starts in pi's cwd (/work/sub)", sg.get("cwd") == sp.get("cwd") == ch.get("cwd")
                  == "/work/sub", "child %s, sibling %s" % (ch.get("cwd"), sg.get("cwd")))
            check("files: the sibling sees what pi just wrote in /work and /home (same folders)",
                  sg["seen"]["/work/from-pi.txt"].startswith("written") and sg["seen"]["/home/from-pi.txt"].startswith(
                      "written"), json.dumps(sg.get("seen")))
            info("files: /tmp", "child sees %r; sibling sees %r; sibling /tmp has %s" % (
                ch["seen"]["/tmp/from-pi.txt"][:40], sg["seen"]["/tmp/from-pi.txt"][:40], sg.get("tmp_list")))
            info("stdin / tty", "child stdin %s, sibling stdin %s; isatty child %s, sibling %s" % (
                ch.get("stdin"), sg.get("stdin"), ch.get("isatty"), sg.get("isatty")))
            info("namespaces (child vs sibling)", "; ".join("%s %s" % (n, "same" if ch["ns"].get(n) == sg["ns"].get(n)
                                                                       else "differs") for n in sorted(ch["ns"])))
            info("root folder", "child %s; sibling %s" % (ch.get("root_list"), sg.get("root_list")))
            check("PI_* session variables: lost through aos-sh-plain, passed on by aos-sh (through env in argv)",
                  "PI_MODEL" not in sp.get("env", {}) and sg.get("env", {}).get("PI_MODEL") == "driver-model"
                  and "MARK_FROM_PI" not in sg.get("env", {}))
        else:
            check("facts from child and both siblings", False, "child %s; guard %s; plain %s" % (
                str(ch)[:100], str(sg)[:300], str(sp)[:100]))

        # ---- the wrapper alone
        B = S.get("basics", {})
        for k in ("plain", "guard"):
            b = B.get(k, {})
            check("%s: echo hi -> 'hi', exit 0" % k, b.get("echo", {}).get("out") == "hi\n" and b["echo"]["rc"] == 0,
                  str(b.get("echo"))[:200])
            s7 = b.get("streams_exit7", {})
            check("%s: stdout and stderr kept apart, exit 7 comes back" % k,
                  s7.get("rc") == 7 and s7.get("out") == "out\n" and "err" in s7.get("err", ""), str(s7)[:200])
            st = b.get("self_term", {})
            check("%s: a command killed by SIGTERM -> 143" % k, st.get("rc") == 143, str(st)[:200])
            bo = b.get("big_output", {})
            check("%s: 20000 lines of output come through" % k, bo.get("out") == "20000\n108894\n", str(bo)[:200])
            si = b.get("stdin", {})
            check("%s: stdin is NOT passed (the init's start has no stdin; known): cat reads nothing" % k,
                  si.get("out") == "[cat rc=0]\n", repr(si.get("out")))
        check("bash (pi's own child, for comparison): stdin is passed",
              B.get("bash", {}).get("stdin", {}).get("out") == "data-from-stdin\n[cat rc=0]\n")

        # ---- cancel the way pi does it
        C = S.get("cancel", {})
        c = C.get("plain", {})
        check("cancel (SIGKILL to the group, as pi does) with aos-sh-plain: the sibling goes on running (it was "
              "swept by the driver afterwards)", c.get("first_line") == "started" and c.get("alive_2s_after"),
              "alive 2 s after: %s; rc %s" % (c.get("alive_2s_after"), c.get("rc")))
        c = C.get("guard", {})
        check("cancel (SIGKILL to the group) with aos-sh (setsid + pdeathsig): the sibling is killed and forgotten",
              c.get("first_line") == "started" and c.get("alive_2s_after") == [] and not c.get("list"),
              "alive 2 s after: %s; list %s; rc %s" % (c.get("alive_2s_after"), c.get("list"), c.get("rc")))
        c = C.get("plain_term", {})
        check("SIGTERM to the group with aos-sh-plain: /.aos/kernel/exec kills and forgets the sibling",
              c.get("first_line") == "started" and c.get("alive_2s_after") == [], str(c.get("alive_2s_after")))

        # ---- latency
        L = S.get("latency", {})
        for k, v in L.items():
            info("latency " + k, "median %.1f ms, p90 %.1f, min %.1f (n %d)" % (v["median_ms"], v["p90_ms"],
                                                                                 v["min_ms"], v["n"]))
        check("latency measured", len(L) == 4)
        starts = [r.get("start_ms") for n, r in (I.get("procs") or {}).items() if n.startswith("pi.x")]
        if starts:
            starts.sort()
            info("latency: the init's ctl start for one sibling", "median %.2f ms (n %d)" % (starts[len(starts) // 2],
                                                                                           len(starts)))

        # ---- pi itself
        v = S.get("pi-version", {})
        check("pi starts inside the pack: --version", v.get("rc") == 0 and re.search(r"\d+\.\d+\.\d+", v.get("out", "") +
                                                                                     v.get("err", "")),
              (v.get("out", "") + v.get("err", "")).strip()[:80])
        h = S.get("pi-help", {})
        check("pi --help", h.get("rc") == 0 and "--mode" in h.get("out", "") + h.get("err", ""))
        fled = jsonl(os.path.join(T, "state", "fake-ledger.jsonl"))
        collected["fake_ledger"] = fled
        for k in ("guard", "plain"):
            st = S.get("pi-fake-" + k, {})
            ev = events(os.path.join(T, "out", "pi-fake-%s.jsonl" % k))
            collected["pi_fake_" + k] = ev
            ends = ev["ends"]
            first = ends[0]["text"] if ends else ""
            check("pi (fake brain, shellPath %s): ran, exit 0, 5 model turns, no error" % k,
                  st.get("rc") == 0 and ev["assistant"] == 5 and not ev["errors"],
                  "rc %s, assistant %d, errors %s, %.1f s" % (st.get("rc"), ev["assistant"], ev["errors"],
                                                              st.get("seconds", 0)))
            check("pi (%s): its bash tool's command ran as a sibling (cgroup .../p-pi.x<hex>-M/self)" % k,
                  bool(SIB_RE.search(first)), first.replace("\n", " | ")[:300])
            if k == "guard":
                check("pi (guard): the sibling had pi's PI_PROVIDER (passed on by aos-sh)", "PI_PROVIDER=fake" in first)
            check("pi (%s): write tool then 'cat' through /.aos/kernel/exec sees the file" % k,
                  len(ends) > 2 and ends[2]["text"].strip() == "hi"
                  and open(os.path.join(T, "work", "fake-hello.txt")).read() == "hi\n",
                  ends[2]["text"][:80] if len(ends) > 2 else "")
            to = ends[3] if len(ends) > 3 else {}
            check("pi (%s): bash timeout 2 s on 'sleep 30': pi reports the timeout" % k,
                  to.get("error") and "timed out" in to.get("text", "").lower() and "after-sleep" not in to.get("text", ""),
                  to.get("text", "")[:160].replace("\n", " | "))
            if k == "guard":
                check("pi (guard): after pi's timeout kill, nothing of pi's is left alive at the init",
                      st.get("alive_1s_after") == [], str(st.get("alive_1s_after")))
            else:
                check("pi (plain): after pi's timeout kill, the 'sleep 30' sibling is still alive (leak; swept)",
                      len(st.get("alive_1s_after") or []) == 1, str(st.get("alive_1s_after")))
        recs = {n: r for n, r in (I.get("procs") or {}).items() if n.startswith("pi.")}
        check("init's record: every sibling is pack 'tool', parent 'pi', cgroup under pi's (%d of them)" % len(recs),
              recs and all(r.get("pack") == "tool" and r.get("parent") == "pi" and "/p-pi-" in r.get("cgroup_dir", "")
                           for r in recs.values()))
        check("init: refused no connection (every request came from pi's own cgroup)",
              not any((I.get("peers_refused") or {}).values()), str(I.get("peers_refused"))[:200])

        # ---- the real model (only when usable)
        if real:
            led = jsonl(os.path.join(T, "state", "ledger.jsonl"))
            collected["ledger"] = led
            sent = [x for x in led if x.get("result") == "sent"]
            check("real: every request went to %s only (proxy ledger: %d sent, %d refused)" % (
                a.model, len(sent), len(led) - len(sent)), all(x.get("model") == a.model for x in led) and sent)
            n_asst = 0
            for i in range(len(REAL_PROMPTS)):
                st = S.get("pi-real-%d" % (i + 1), {})
                ev = events(os.path.join(T, "out", "pi-real-%d.jsonl" % (i + 1)))
                collected["pi_real_%d" % (i + 1)] = ev
                n_asst += ev["assistant"]
                bash = [e for e in ev["ends"] if e["tool"] == "bash"]
                check("real %d: pi exit 0, no model error, used bash (%d model turns, %.1f s)" % (
                    i + 1, ev["assistant"], st.get("seconds", 0)),
                      st.get("rc") == 0 and not ev["errors"] and bash, "errors %s; final: %s" % (
                          ev["errors"], ev["final"][:200]))
                if i == 0:
                    rel = os.uname().release
                    check("real 1: the command ran as a sibling and the answer has the kernel version %s" % rel,
                          any(SIB_RE.search(e["text"]) for e in bash) and rel.split("-")[0] in ev["final"],
                          "final: %s" % ev["final"][:200])
                if i == 1:
                    p = os.path.join(T, "work", "hello.txt")
                    got = open(p).read() if os.path.exists(p) else None
                    check("real 2: hello.txt on the host holds 'hi' and the answer says so",
                          got is not None and got.strip() == "hi" and "hi" in ev["final"].lower(),
                          "file %r; final: %s" % (got, ev["final"][:200]))
                check("real %d: nothing left alive at the init after pi ended" % (i + 1), st.get("alive_1s_after") == [])
            check("real: pi's model turns (%d) == requests the proxy sent (%d)" % (n_asst, len(sent)),
                  n_asst == len(sent))
            try:
                info("real budget file", open(a.budget_file).read().strip())
            except OSError:
                pass
        else:
            info("real model", "skipped (no usable non-Claude model)")

        if a.json:
            with open(a.json, "w") as f:
                json.dump(collected, f, indent=1)
    finally:
        stop(daemon)
        for p in procs:
            stop(p)
        if a.keep:
            say("kept: " + T)
        else:
            shutil.rmtree(T, ignore_errors=True)
    time.sleep(0.3)
    after = snapshot()
    check("leftovers: none of this run's processes, mounts, temp folders",
          not after["procs"] and not after["mounts"] and (a.keep or not set(after["tmps"]) - set(before["tmps"])),
          "procs %s mounts %d tmps %s" % (after["procs"], len(after["mounts"]), after["tmps"]))
    n_ok = sum(1 for _, ok in RES if ok)
    say("SUMMARY %s: %d passed, %d failed (real model part: %s)" % ("ok" if n_ok == len(RES) else "FAILED", n_ok,
                                                                   len(RES) - n_ok, "ran" if real else "skipped"))
    return 0 if n_ok == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
