"""shelltool: the body of the tool shell -- run one bash command line in the cwd the tool was started in and give back its output and exit code.

The agent starts a tool in its own cwd ("Calling a tool" in aos-spec/agent: the tool runs in X's cwd), so the command
runs where the tool runs: no cwd argument. `bash -c <command>`, stdin /dev/null, in a process group of its own; the
environment is a small clean one (KEEP, KEEP_PREFIX, and the names the tool was added with: `agent tools add -- <this folder>
GH_TOKEN HTTPS_PROXY`, seen in `agent tools get shell`): nothing else of the agent's env is passed on (no tokens, keys, other
AOS_*, ANTHROPIC_*, CLAUDE_*). Output: stdout and stderr together, as they came; more than HEAD + TAIL bytes keeps
the first HEAD and the last TAIL with one line saying how many bytes were left out between; then a last line
"exit: <code>" or "timeout after N s: ...". On a timeout the group and everything below the command (in any session)
are stopped and killed. When the command has ended but something it left in the background still holds the output
open, that is ended too after GRACE seconds (the result says so). The tool exits 0 when the command exited 0, else 1:
the command's own code is in the last line (a tool exit 124 or 130 would read as "the agent stopped the tool").
When a program was killed for memory under the agent's own "mem" limit, a [note] says so ("probably", where no count can be read).

An agent that is itself shut in (its record ns/list.json names more than mem and cpu: "A proc shut in" in aos-spec/proc/ns) gets the command run one box
further in (lib/proc/ns/nsinner.py): the cwd and the folders its list names in ro and rw, a fresh /tmp (HOME and TMPDIR),
$AOS_HOME and sys read only; never the agent's instance; other procs' folders, socks and the network only when the list names them
("shell" in the list). What of the list the command does not get is said in a [note]. When that box cannot be made, nothing is run.
Giving an agent that is not shut in this tool gives it everything this account can do (see tool/docs/03-add-to-agent.md)."""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

from aos_tool import nsrecord, toolio

DEFAULT, MAX = 120, 290     # seconds; MAX stays under the agent's own 300 s limit on a tool (TOOL_TIMEOUT in lib/agent)
HEAD = TAIL = 8192          # bytes of output kept from the start and from the end
GRACE = 2                   # seconds the output may stay open after the command itself ended
KEEP = ("PATH", "HOME", "USER", "LANG", "TERM", "TMPDIR", "AOS_HOME", "AOS_AGENT_SELF", "AOS_KERNEL",
        "AOS_USER_KERNEL")
KEEP_PREFIX = ("LC_",)


def clean_env(src, more=()):
    """The command's environment: only KEEP, LC_* and the names in more from src, nothing else."""
    return {k: v for k, v in src.items() if k in KEEP or k in more or k.startswith(KEEP_PREFIX)}


def more_names(argv):
    """The words the tool was added with: names of environment variables passed on besides KEEP."""
    for n in argv:
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", n):
            toolio.die("ToolBad", "this tool was added with a word that is not a name of an environment variable (letters, digits, _); "
                       "add it again: agent tools add -- <the tool's folder> NAME...; nothing was run")
    return argv


class Output:
    """Reads a pipe to its end, keeping the first HEAD and the last TAIL bytes and counting all."""

    def __init__(self, pipe):
        self.head, self.tail, self.total = bytearray(), bytearray(), 0
        self.thread = threading.Thread(target=self._read, args=(pipe,), daemon=True)
        self.thread.start()

    def _read(self, pipe):
        for b in iter(lambda: pipe.read1(65536), b""):
            self.total += len(b)
            room = HEAD - len(self.head)
            if room > 0:
                self.head += b[:room]
                b = b[room:]
            if b:
                self.tail += b
                del self.tail[:-TAIL]

    def text(self):
        head = self.head.decode("utf-8", "replace")
        tail = self.tail.decode("utf-8", "replace")
        out = self.total - len(self.head) - len(self.tail)
        if out > 0:
            head += "%s[... %d bytes left out of %d ...]\n" % ("" if head.endswith("\n") else "\n", out, self.total)
        return head + tail


def _parent(pid):
    try:
        with open("/proc/%d/stat" % pid) as fh:
            return int(fh.read().rsplit(")", 1)[1].split()[1])
    except (OSError, ValueError, IndexError):
        return None


def below(pid):
    """Every live process below pid (children, theirs, ...), whatever group or session they moved to."""
    kids = {}
    for n in os.listdir("/proc"):
        if n.isdigit():
            kids.setdefault(_parent(int(n)), []).append(int(n))
    out, todo = [], [pid]
    while todo:
        for c in kids.get(todo.pop(), ()):
            if c not in out:
                out.append(c)
                todo.append(c)
    return out


def _signal(pids, group, sig):
    try:
        os.killpg(group, sig)
    except OSError:
        pass
    for x in pids:
        try:
            os.kill(x, sig)
        except OSError:
            pass


def end_all(pid):
    """SIGKILL to the process group pid and everything below pid: all are stopped first (SIGSTOP), looked at again until
    none is new, so none starts another between the look and the kill. A trap on TERM does not help it."""
    seen = []
    try:
        for _ in range(5):
            _signal(seen, pid, signal.SIGSTOP)
            new = [x for x in below(pid) if x not in seen]
            if not new:
                break
            seen += new
            _signal(new, pid, signal.SIGSTOP)
    finally:
        _signal(seen, pid, signal.SIGKILL)


def _oom():
    """-> (the counts oom_kill and oom, memory.max in bytes) of the cgroup this tool is in; None when not readable or it has no limit."""
    try:
        with open("/proc/self/cgroup") as fh:
            d = "/sys/fs/cgroup" + re.search(r"(?m)^0::(.*)$", fh.read()).group(1)
        with open(d + "/memory.max") as fh:
            top = int(fh.read())      # "max": ValueError
        with open(d + "/memory.events") as fh:
            d = dict(line.split() for line in fh)
            return int(d["oom_kill"]), int(d["oom"]), top
    except (OSError, ValueError, KeyError, AttributeError):
        return None


def _mem_notes(before, rc):
    """The note about a kill for memory, [] for none. before: _oom() from before the command; rc: its code, None on a timeout."""
    path = os.path.join(nsrecord.me(), "ns", "list.json")
    try:
        if not nsrecord.me() or not os.path.isfile(path):
            return []
        with open(path, encoding="utf-8") as fh:
            mem = json.load(fh)["mem"]      # the list the agent was started with; no "mem" in it: never a note
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return []
    after, more = _oom(), 'a higher limit is a larger "mem" in the list the agent is started with'
    if before and after:
        n, top = after[0] - before[0], after[2]
        if n <= 0 or after[1] == before[1]:      # no new "oom": killed because the whole computer was out of memory, not by this limit
            return []
        size = next(("%d%s" % (top >> s, u) for s, u in ((30, "G"), (20, "M")) if top % (1 << s) == 0), "%d bytes" % top)
        return ["[note] %d %s killed while this ran, because this agent reached its memory limit of %s (not a crash, not a person): "
                "use less memory or split the work; %s" % (n, "program was" if n == 1 else "programs were", size, more)]
    if rc not in (137, -9):
        return []
    return ['[note] the program was probably killed because this agent reached its memory limit ("mem": %s): use less memory or '
            "split the work; %s" % (json.dumps(mem), more)]


def run(command, timeout, env, rec=None):
    """-> (the text for the model, the command's exit code or None on a timeout). rec: the list of an agent that is shut in
    (nsrecord.read): the command runs inside the inner box, or nothing runs; None: no box."""
    tmp = box = None
    if rec is not None:
        cwd = os.getcwd()
        try:
            box = nsrecord.lib("nsinner")
        except nsrecord.Missing as e:
            toolio.die("BoxFailed", "%s; nothing was run" % e)
        if box.encloses(cwd, nsrecord.me()):
            toolio.die("BoxFailed", "the cwd %s holds this agent's own instance: nothing was run" % cwd)
        tmp = tempfile.mkdtemp(prefix="aos-shell-")
        env = dict(env, HOME="/tmp", TMPDIR="/tmp")
    try:
        return _run(command, timeout, env, box, tmp, rec)
    finally:
        if tmp:
            box.drop(tmp)


def _run(command, timeout, env, box, tmp, rec):
    bash = shutil.which("bash", path=env.get("PATH")) or "/bin/bash"
    argv, pre, notes = [bash, "-c", command], None, []
    if tmp:
        t0 = time.time()
        argv, why, left = box.make(os.getcwd(), tmp, os.environ.get("AOS_HOME", ""), env, argv, rec, nsrecord.me())
        notes = ["[note] " + n for n in left]
        if not argv:
            toolio.die("BoxFailed", "the box for the command cannot be made: %s; nothing was run" % why)
        pre = box.limit_self
        timeout = max(1, min(timeout, MAX - (time.time() - t0)))      # the box took of the agent's own limit on a tool
    oom = _oom()
    try:
        p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             env=env, start_new_session=True, preexec_fn=pre)
    except (OSError, subprocess.SubprocessError) as e:
        toolio.die("CallFailed", "cannot run %s: %s" % (argv[0], getattr(e, "strerror", None) or e))
    out = Output(p.stdout)
    end = time.time() + timeout
    try:
        p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        end_all(p.pid)
        p.wait()
        out.thread.join(GRACE)
        return _noted(out.text(), notes + _mem_notes(oom, None)), None
    out.thread.join(max(0.0, min(GRACE, end - time.time())))
    if out.thread.is_alive():      # it ended, but what it left in the background still holds the output open
        _signal([], p.pid, signal.SIGKILL)
        out.thread.join(GRACE)
        notes.append("[note] the command ended, but processes it left in its group kept the output open: they were "
                     "ended (redirect a background job's output, e.g. > file 2>&1 &, to keep it running)")
    return _noted(out.text(), notes + _mem_notes(oom, p.returncode)), p.returncode


def _noted(text, notes):
    """text, then the notes, each on a line of its own."""
    if notes and text and not text.endswith("\n"):
        text += "\n"
    return text + "".join(n + "\n" for n in notes)


def main(here):
    """shell's .exec: {command, timeout?} -> the output and the last line; exit 0 when the command exited 0, else 1."""
    toolio.start("shell")
    a = toolio.arguments(here)
    command, timeout = a["command"], a.get("timeout", DEFAULT)
    if not command.strip():
        toolio.die("ArgumentsBad", "command is empty: give a bash command line")
    if "\0" in command:
        toolio.die("ArgumentsBad", "command holds a NUL character, which bash cannot take")
    if timeout > MAX:
        toolio.die("ArgumentsBad", "timeout must be at most %d (seconds); nothing was run" % MAX)
    env = clean_env(os.environ, more_names(sys.argv[1:]))
    try:
        rec = nsrecord.read()
    except nsrecord.Missing as e:
        toolio.die("BoxFailed", "%s; nothing was run" % e)
    text, rc = run(command, timeout, env, rec)
    if text and not text.endswith("\n"):
        text += "\n"
    if rc is None:
        last = "timeout after %d s: the command and everything it started were ended" % timeout
    elif rc < 0:
        last = "exit: %d (killed by signal %d)" % (128 - rc, -rc)
    else:
        last = "exit: %d" % rc
    sys.stdout.buffer.write((text + last + "\n").encode("utf-8", "replace"))
    sys.stdout.flush()
    sys.exit(0 if rc == 0 else 1)
