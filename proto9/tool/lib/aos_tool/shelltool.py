"""shelltool: the body of the tool shell -- run one bash command line in the cwd the tool was started in and give back its output and exit code.

The agent starts a tool in its own cwd ("Calling a tool" in aos-spec/agent: the tool runs in X's cwd), so the command
runs where the tool runs: no cwd argument. `bash -c <command>`, stdin /dev/null, in a process group of its own; the
environment is a small clean one (KEEP, KEEP_PREFIX): nothing else of the agent's env is passed on (no tokens, keys,
other AOS_*, ANTHROPIC_*, CLAUDE_*). Output: stdout and stderr together, as they came; more than HEAD + TAIL bytes keeps
the first HEAD and the last TAIL with one line saying how many bytes were left out between; then a last line
"exit: <code>" or "timeout after N s: ...". On a timeout the group and everything below the command (in any session)
are stopped and killed. When the command has ended but something it left in the background still holds the output
open, that is ended too after GRACE seconds (the result says so). The tool exits 0 when the command exited 0, else 1:
the command's own code is in the last line (a tool exit 124 or 130 would read as "the agent stopped the tool").

An agent that is itself shut in (its record ns/list.json names more than mem and cpu: "A proc shut in" in aos-spec/proc/ns) gets the command run one box
further in (lib/proc/ns/nsinner.py): only the cwd writable, a fresh /tmp (HOME and TMPDIR), $AOS_HOME and sys read only,
no network, nothing else -- not the agent's instance, not a socket. When that box cannot be made, nothing is run.
Giving an agent that is not shut in this tool gives it everything this account can do (see tool/docs/03-add-to-agent.md)."""
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

from aos_tool import toolio

DEFAULT, MAX = 120, 290     # seconds; MAX stays under the agent's own 300 s limit on a tool (TOOL_TIMEOUT in lib/agent)
HEAD = TAIL = 8192          # bytes of output kept from the start and from the end
GRACE = 2                   # seconds the output may stay open after the command itself ended
KEEP = ("PATH", "HOME", "USER", "LANG", "TERM", "TMPDIR", "AOS_HOME", "AOS_AGENT_SELF")
KEEP_PREFIX = ("LC_",)


def clean_env(src):
    """The command's environment: only KEEP and LC_* from src, nothing else."""
    return {k: v for k, v in src.items() if k in KEEP or k.startswith(KEEP_PREFIX)}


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


def shut_in():
    """True when the agent running this tool is itself shut in: its record ns/list.json says so (aos_box.record_shuts;
    a list of mem and cpu only shuts nothing in)."""
    me = os.environ.get("AOS_AGENT_SELF", "")
    if not me.startswith("/") or not os.path.lexists(os.path.join(me, "ns", "list.json")):
        return False
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "base"))
    try:
        import aos_box
    except ImportError as e:
        toolio.die("BoxFailed", "this agent has a namespace record, but the module that reads it is missing (%s); nothing was run" % e)
    return aos_box.record_shuts(me)


def nsinner():
    """The module that makes the inner box (lib/proc/ns/nsinner.py, next to this lib/aos_tool/); loaded only when needed."""
    lib = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
    sys.path.insert(0, os.path.join(lib, "base"))
    try:
        import aos_path  # noqa: F401  (puts every module folder of lib/ on sys.path)
        import nsinner as mod
    except ImportError as e:
        toolio.die("BoxFailed", "this agent is shut in, but the module that makes the box is missing (%s); nothing was run" % e)
    return mod


def run(command, timeout, env, boxed=False):
    """-> (the text for the model, the command's exit code or None on a timeout). boxed: inside the inner box, or nothing runs."""
    tmp = box = None
    if boxed:
        box, cwd = nsinner(), os.getcwd()
        me = os.environ.get("AOS_AGENT_SELF", "")
        if box.encloses(cwd, os.path.realpath(me)):
            toolio.die("BoxFailed", "the cwd %s holds this agent's own instance: nothing was run" % cwd)
        tmp = tempfile.mkdtemp(prefix="aos-shell-")
        env = dict(env, HOME="/tmp", TMPDIR="/tmp")
    try:
        return _run(command, timeout, env, box, tmp)
    finally:
        if tmp:
            box.drop(tmp)


def _run(command, timeout, env, box, tmp):
    bash = shutil.which("bash", path=env.get("PATH")) or "/bin/bash"
    argv, pre = [bash, "-c", command], None
    if tmp:
        argv, why = box.make(os.getcwd(), tmp, os.environ.get("AOS_HOME", ""), env, argv)
        if not argv:
            toolio.die("BoxFailed", "the box for the command cannot be made: %s; nothing was run" % why)
        pre = box.limit_self
    try:
        p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             env=env, start_new_session=True, preexec_fn=pre)
    except (OSError, subprocess.SubprocessError) as e:
        toolio.die("CallFailed", "cannot run %s: %s" % (argv[0], getattr(e, "strerror", None) or e))
    out = Output(p.stdout)
    end = time.time() + timeout
    notes = []
    try:
        p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        end_all(p.pid)
        p.wait()
        out.thread.join(GRACE)
        return out.text(), None
    out.thread.join(max(0.0, min(GRACE, end - time.time())))
    if out.thread.is_alive():      # it ended, but what it left in the background still holds the output open
        _signal([], p.pid, signal.SIGKILL)
        out.thread.join(GRACE)
        notes.append("[note] the command ended, but processes it left in its group kept the output open: they were "
                     "ended (redirect a background job's output, e.g. > file 2>&1 &, to keep it running)")
    return out.text() + "".join(n + "\n" for n in notes), p.returncode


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
    text, rc = run(command, timeout, clean_env(os.environ), shut_in())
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
