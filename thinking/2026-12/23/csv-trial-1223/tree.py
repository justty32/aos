# tree.py: a throwaway aos tree with its own llm kernel, as a context manager: up on enter, down and removed on exit.
import datetime
import os
import shutil
import subprocess
import sys
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.realpath(os.path.join(HERE, "..", "..", "..", ".."))


def _run_apart(argv):
    """Run argv in its own session, so Ctrl-C cannot cut it halfway; on an interrupt wait for it, then raise on."""
    p = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
    try:
        out = p.communicate()[0]
    except BaseException:
        p.communicate()
        raise
    return subprocess.CompletedProcess(argv, p.returncode, out)


class Tree:
    """with Tree() as tree: tree.run(["aos", "req", tree.root, ...])"""

    def __init__(self, *, line="csv-trial-1223", name=None, models_conf=os.path.join(HERE, "llm.conf.json"),
                 scratch_tool=os.path.join(REPO, "wf", "tools", "scratch"), llm_name="llm"):
        self.line, self.name = line, name or "tree-" + datetime.datetime.now().strftime("%H%M%S")
        self.models_conf, self.scratch_tool, self.llm_name = models_conf, scratch_tool, llm_name
        self.env = self.home = self.root = self.llm = self.environ = None

    def run(self, argv, *, stdin=None, timeout=None):
        """Run argv in the tree's clean environment -> CompletedProcess (stdout and stderr as text)."""
        kw = {"input": stdin} if stdin is not None else {"stdin": subprocess.DEVNULL}
        return subprocess.run(argv, env=self.environ, capture_output=True, text=True, errors="replace", timeout=timeout, **kw)

    def __enter__(self):
        line = self.line
        if not (len(line) > 5 and line[-5] == "-" and line[-4:].isdigit()):
            line += "-" + datetime.date.today().strftime("%m%d")      # scratch adds the date; we need the same path
        env = os.path.join(os.path.expanduser("~"), "aos", "scratch", line, self.name)
        if os.path.exists(env):
            raise RuntimeError(f"{env} exists")
        try:
            r = _run_apart([self.scratch_tool, "up", "--line", self.line, "--name", self.name])
            self.env = env
            if r.returncode:
                raise RuntimeError(f"scratch up failed ({r.returncode}):\n{r.stdout}")
            self._start_llm()
        except BaseException:
            self.env = env if os.path.exists(os.path.join(env, "scratch.json")) else None
            self.__exit__(None, None, None)
            raise
        return self

    def _start_llm(self):
        sys.path.insert(0, os.path.dirname(os.path.realpath(self.scratch_tool)))
        from scratch_env import clean_env
        self.environ = clean_env(self.env)
        self.home = os.path.join(self.env, "home")
        self.root = os.path.realpath(os.path.join(self.env, "r"))
        src = os.path.join(self.env, "llm-src")
        shutil.copytree(os.path.join(self.home, "src", "llm"), src, symlinks=True)
        shutil.copyfile(self.models_conf, os.path.join(src, "llm", "conf.json"))
        r = self.run(argv=["aos", "req", self.root, "kernel", "exec", "--name", self.llm_name, "--log", "log", src], timeout=60)
        if r.returncode:
            raise RuntimeError(f"llm kernel did not start: {r.stdout}{r.stderr}")
        self.llm = os.path.join(self.root, "kernel", "procs", self.llm_name)
        end = time.monotonic() + 30
        while self.run(argv=["aos", "req", self.llm, "llm", "status"], timeout=30).returncode:
            if time.monotonic() > end:
                raise RuntimeError("llm kernel does not answer `llm status` after 30 s")
            time.sleep(0.1)

    def __exit__(self, *exc):
        if self.env and os.path.exists(self.env):
            try:
                r = _run_apart([self.scratch_tool, "down", self.env, "--rm"])
                lines = r.stdout.strip().splitlines()
                # down also counts any process under ~/aos/ that ended meanwhile (the live tree's short hooks do). When that is all
                # it found, nothing of this tree is left running (that would be another line), so the env can go.
                if r.returncode and lines and all(x.startswith("down: live process gone: ") and self.env not in x for x in lines):
                    shutil.rmtree(self.env)
                elif r.returncode:
                    print(f"tree down reported a problem, env left at {self.env}:\n{r.stdout.strip()}", file=sys.stderr)
            except OSError as e:
                print(f"tree down could not run ({e}), env left at {self.env}", file=sys.stderr)
        return False
