# scratchenv.py: the one scratch aos of this line (copied from csv-trial-1223/tree.py, but left up): its llm kernel, call caps and ledger.
import glob
import json
import os
import shutil
import subprocess
import sys
import time

sys.dont_write_bytecode = True
import common  # noqa: E402

ENVNAME = "env" + common.SUFFIX
ENVDIR = os.path.join(common.SCRATCH, ENVNAME)
SCRATCH_TOOL = os.path.join(common.REPO, "wf", "tools", "scratch")
MODELS = {"limit": 8, "presets": [], "models": [
    {"name": "fake", "about": "FAKE, not a real model: no network, it only answers echo: <your words>",
     "llm": ["$AOS_HOME/lib/llm/fake-llm"], "flags": [], "media": ["image"]},
    {"name": "luna", "about": "ChatGPT subscription, luna family: light and quick, for chores",
     "openai": {"url": "http://127.0.0.1:4000/v1/chat/completions", "model": "chatgpt-gpt-luna"},
     "flags": ["effort"], "efforts": ["low", "medium", "high", "xhigh"], "timeout": 590},
    {"name": "haiku", "about": "Anthropic API key, haiku family: light and quick, for chores",
     "openai": {"url": "http://127.0.0.1:4000/v1/chat/completions", "model": "anthropic-haiku"},
     "flags": ["effort"], "efforts": ["low", "medium", "high", "xhigh", "max"], "media": ["image"], "timeout": 590}]}


def _run_apart(*, argv):
    """Run argv in its own session, so Ctrl-C cannot cut it halfway."""
    p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         start_new_session=True)
    try:
        out = p.communicate()[0]
    except BaseException:
        p.communicate()
        raise
    return subprocess.CompletedProcess(argv, p.returncode, out)


class Env:
    """The scratch aos that is up: home, root, llm (the llm kernel's root), repo (the env's own copy), tool (blueprint folder)."""

    def __init__(self):
        sys.path.insert(0, os.path.dirname(SCRATCH_TOOL))
        from scratch_env import clean_env
        self.dir = ENVDIR
        self.environ = clean_env(ENVDIR)
        self.home = os.path.join(ENVDIR, "home")
        self.root = os.path.realpath(os.path.join(ENVDIR, "r"))
        self.llm = os.path.join(self.root, "kernel", "procs", "llm")
        self.repo = os.path.join(ENVDIR, "repo")
        self.tool = os.path.join(self.repo, "proto9", "tool", "blueprint")

    def run(self, *, argv, stdin="", timeout=60):
        """Run argv in the clean environment -> CompletedProcess; a timeout is exit code 124."""
        try:
            return subprocess.run(argv, env=self.environ, capture_output=True, text=True, errors="replace",
                                  timeout=timeout, input=stdin)
        except subprocess.TimeoutExpired:
            return subprocess.CompletedProcess(argv, 124, "", f"no answer in {timeout} s")

    def req(self, *, words, stdin="", timeout=60):
        """One `aos req` that must succeed -> its stdout."""
        r = self.run(argv=["aos", "req", *words], stdin=stdin, timeout=timeout)
        if r.returncode:
            raise common.Failed(f"aos req {' '.join(words)} failed (exit {r.returncode}): {(r.stdout + r.stderr).strip()[:400]}")
        return r.stdout

    def wait_answers(self, *, words, seconds=30):
        end = time.monotonic() + seconds
        while self.run(argv=["aos", "req", *words], timeout=30).returncode:
            if time.monotonic() > end:
                raise common.Failed(f"aos req {' '.join(words)} does not answer after {seconds} s")
            time.sleep(0.1)

    def limit_calls(self, *, who, most):
        """Let the llm kernel refuse calls of `who` beyond most; replaces an earlier row of the same who."""
        spare = self._spare_calls()
        if most < spare:
            raise common.Failed(f"this llm kernel lets {spare} call more than its limit through: it cannot hold {most}")
        self._write_limit(who=who, most=most - spare)

    def _write_limit(self, *, who, most):
        path = os.path.join(self.llm, "llm", "limits.json")
        rows = common.read_json(path=path) if os.path.exists(path) else []
        rows = [x for x in rows if x.get("who") != who]
        common.write_json(path=path, value=rows + [{"cost": "calls", "who": who, "per": "run", "max": most, "then": "refuse"}])

    def _spare_calls(self):
        """How many calls more than "max" the llm kernel lets through, 0 or 1 (from agentcall.py); measured once, fake model."""
        path = os.path.join(self.dir, "spare-calls.json")
        if not os.path.exists(path):
            self._write_limit(who="probe-calls", most=0)
            r = self.run(argv=["aos", "req", self.llm, "llm", "call", "--model", "fake", "--from", "probe-calls"],
                         stdin='{"history":[{"role":"user","text":"hello"}]}\n', timeout=30)
            if r.returncode not in (0, 5):
                raise common.Failed(f"the calls cap could not be measured (exit {r.returncode}): {r.stdout + r.stderr}")
            common.write_json(path=path, value=0 if r.returncode == 5 else 1)
        return common.read_json(path=path)

    def ledger(self, *, who):
        """-> the llm ledger rows of the proc at root `who`, refused ones left out."""
        rows = []
        for name in sorted(glob.glob(os.path.join(self.llm, "llm", "ledger", "*"))):
            with open(name, encoding="utf-8") as f:
                for line in f:
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    if row.get("from") == who and row.get("rc") != 5 and row.get("sent") is not False:
                        rows.append(row)
        return rows

    def spent(self, *, roots, before):
        """-> {model_calls, tokens_in, tokens_out, partial} of the procs at roots, leaving out the first before[root] calls.
        Tokens are None when no call has usage; partial: some calls lack it, so the sums are lower bounds."""
        rows = [x for root in roots for x in self.ledger(who=root)[before.get(root, 0):]]
        used = [x for x in rows if x.get("in") is not None and x.get("out") is not None]
        unknown = bool(rows) and not used
        return {"model_calls": len(rows), "tokens_in": None if unknown else sum(x["in"] for x in used),
                "tokens_out": None if unknown else sum(x["out"] for x in used), "partial": 0 < len(used) < len(rows)}


def up():
    """-> the Env, brought up when none is there."""
    if os.path.exists(os.path.join(ENVDIR, "scratch.json")):
        env = Env()
        if env.run(argv=["aos", "req", env.llm, "llm", "status"], timeout=30).returncode:
            raise common.Failed(f"the scratch aos at {ENVDIR} is broken: run ./tree down, then build again")
        return env
    if os.path.exists(ENVDIR):
        raise common.Failed(f"{ENVDIR} exists without scratch.json: look at it and move it away")
    r = _run_apart(argv=[SCRATCH_TOOL, "up", "--line", common.LINE, "--name", ENVNAME])
    if r.returncode:
        raise common.Failed(f"scratch up failed ({r.returncode}):\n{r.stdout}")
    try:
        env = Env()
        _start_llm(env=env)
    except BaseException:
        down()
        raise
    return env


def _start_llm(*, env):
    src = os.path.join(env.dir, "llm-src")
    shutil.copytree(os.path.join(env.home, "src", "llm"), src, symlinks=True)
    common.write_json(path=os.path.join(src, "llm", "conf.json"), value=MODELS)
    env.req(words=[env.root, "kernel", "exec", "--name", "llm", "--log", "log", src])
    env.wait_answers(words=[env.llm, "llm", "status"])


def down():
    """Take the scratch aos down and remove it -> None; a problem is printed and the folder stays."""
    if not os.path.exists(os.path.join(ENVDIR, "scratch.json")):
        print("no scratch aos is up")
        return
    r = _run_apart(argv=[SCRATCH_TOOL, "down", ENVDIR, "--rm"])
    lines = r.stdout.strip().splitlines()
    # down also counts processes of ~/aos that ended meanwhile (the live tree's short hooks do); when that is all it found,
    # nothing of this env is left running, so the folder can go (from csv-trial-1223/tree.py).
    if r.returncode and lines and all(x.startswith("down: live process gone: ") and ENVDIR not in x for x in lines):
        shutil.rmtree(ENVDIR)
    elif r.returncode:
        raise common.Failed(f"tree down reported a problem, env left at {ENVDIR}:\n{r.stdout.strip()}")
    print("down: ok")
