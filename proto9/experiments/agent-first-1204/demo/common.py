# demo/common.py: shared bits of the three demos — a temp work area, starting agents, people talking on a clock, a merged timeline.
import os, re, shutil, signal, subprocess, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALICE = os.path.join(HERE, "alice")
CALL = os.path.realpath(os.path.join(HERE, "..", "kernel-first-1204", "aos-call"))
TMP = tempfile.mkdtemp(prefix="agent-demo-")
W = os.path.join(TMP, "work")
os.makedirs(W)
ENV = {k: v for k, v in os.environ.items() if not k.startswith(("AOS_", "FAKE_LLM"))}
ENV.update(AOS_AGENT_RUN=os.path.join(TMP, "run"), PYTHONDONTWRITEBYTECODE="1", FAKE_LLM_DELAY="0")
agents = []


def short(path):
    """Paths printed relative to the temp folder, so lines stay short."""
    return path.replace(TMP, "$TMP").replace(HERE, ".").replace(os.path.dirname(HERE), "..")


def sh(*argv):
    """Print a command the way you would type it."""
    return " ".join(a if re.fullmatch(r"[\w./$=-]+", a) else repr(a) for a in map(short, argv))


def start(*args, src=ALICE, **env):
    """Start one agent by a direct call (aos-call SRC) in the background; return (Popen, P, log path)."""
    e = dict(ENV)
    e.update({k: str(v) for k, v in env.items()})
    log = os.path.join(TMP, f"agent-{len(agents)}.log")
    p = subprocess.Popen([CALL, src, *args], cwd=W, env=e, stdin=subprocess.DEVNULL,
                         stdout=open(log, "w"), stderr=subprocess.STDOUT)
    agents.append(p)
    P = os.path.join(TMP, "run", str(p.pid))
    t0 = time.monotonic()
    while not os.path.lexists(os.path.join(P, "say")):
        if time.monotonic() - t0 > 10 or p.poll() is not None:
            sys.exit(f"demo: the agent did not come up:\n{open(log).read()}")
        time.sleep(0.005)
    envs = " ".join(f"{k}={v}" for k, v in env.items())
    print(f"$ {envs + ' ' if envs else ''}{sh(CALL, src, *args)} &     # P = {short(P)}")
    return p, P, log


def run(*argv, show=True):
    """Run a command in the work area, print it and what it printed; return (code, out, ms)."""
    t0 = time.monotonic()
    r = subprocess.run(list(argv), cwd=W, env=ENV, capture_output=True, text=True, timeout=60)
    ms = (time.monotonic() - t0) * 1000
    if show:
        print(f"$ {sh(*argv)}")
        for line in (r.stdout + r.stderr).rstrip("\n").split("\n"):
            if line and not line.startswith("agent["):     # the agent's own log lines are left out
                print(f"    {line}")
        print(f"    (exit {r.returncode}, {ms:.0f} ms)")
    return r.returncode, r.stdout, ms


class Timeline:
    """People talk at set times; afterwards print their lines and the agent's log on one clock (seconds from t0)."""

    def __init__(self):
        self.t0 = time.monotonic()
        self.events, self.threads, self.who = [], [], {}

    def note(self, who, text, t=None):
        self.events.append(((t if t is not None else time.monotonic()) - self.t0, who, text))

    def ask(self, who, P, words, at):
        def go():
            time.sleep(max(0, self.t0 + at - time.monotonic()))
            self.note(who, f"asks {words!r}          ($ P/ask {words!r})")
            p = subprocess.Popen([os.path.join(P, "ask"), words], cwd=W, env=ENV, text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.who[str(p.pid)] = who        # the id the asker picks ends in its PID
            out, _ = p.communicate()
            self.note(who, f"GOT (exit {p.returncode}): {out.strip()!r}")
        th = threading.Thread(target=go)
        th.start()
        self.threads.append(th)

    def show(self, log):
        for th in self.threads:
            th.join()
        for line in open(log):
            m = re.match(r"agent\[\d+\] (\d+\.\d+) (.*)", line)
            if m and float(m.group(1)) >= self.t0 and not m.group(2).startswith("heard"):
                text = re.sub(r"'?\d+-(\d+)'?", lambda x: self.who.get(x.group(1), x.group(0)), m.group(2))
                self.note("agent", text, float(m.group(1)))
        for t, who, text in sorted(self.events, key=lambda e: e[0]):
            print(f"  t={t:5.2f}s  {who:6} {text}")


def banner(text):
    print(f"\n{'=' * 78}\n{text}\n{'=' * 78}")


def stop(p):
    p.send_signal(signal.SIGTERM)
    p.wait(timeout=5)


def finish():
    for p in agents:
        if p.poll() is None:
            stop(p)
    shutil.rmtree(TMP, ignore_errors=True)
