"""What goes into the per-process directory at setup: a copy of client.py for every tool the parts registered,
the declarations (.aos/decl/aos/name, description, util/suffix/in|out), the named pipes and the socket."""
import os
import socket
import stat
import sys

from core.errors import SetupError
from core import self_links
from core.place_fixed import at_dir
from core.place_proc import DIR_MODE, DIR_OPEN_MODE, MARKER, MARKER_TEXT
from core.text import log

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
CLIENT = os.path.join(HERE, "client.py")
TOOL_MODE, DECL_MODE, SOCK_UMASK = 0o500, 0o400, 0o177
SOCK_PATH_MAX = 107                   # bytes of a unix socket path (sun_path is 108 with the final NUL)
DECL_DIRS = (".aos", ".aos/decl", ".aos/decl/aos", ".aos/decl/aos/util", ".aos/decl/aos/util/suffix")
SUFFIX_IN = ("In this directory, a name ending in .in is a write-only delivery target: write lines into it "
             "(echo \"hello\" > say.in). Nothing comes back; use a tool or the socket to see results.\n")
SUFFIX_OUT = ("In this directory, a name ending in .out is a tool that prints something when you run it "
              "(./history.out >> history.jsonl). cat shows the program, not the output.\n")

HEAD = """\
%(name)s: a resident agent. This is its per-process directory: the tools and delivery targets named here are in
this directory (the one holding .aos/); tools work from any cwd.
Nothing is written to disk unless you ask: the conversation lives in memory only.
If the agent dies before a save, the whole conversation is gone.
This directory is not writable: only the agent changes it, and only when it starts and stops. In the default
place ($XDG_RUNTIME_DIR/aos/proc/PID) the agent removes it when it stops cleanly.
.aos/agentd marks it as set up by agentd; agentd refuses any other non-empty directory.
The agent's work area is the directory it was started in; the model's tools work there. In the work area,
.aos/agent/ holds:
  running        who is working here ("name: value" lines: aos_name, aos_pid, aos_started_at, proc_start,
                 proc_dir; running.json has the same as JSON); locked while the agent lives, removed when it stops
                 cleanly
  proc           link to /proc/PID (the agent's process)
  use            link to this directory: ./.aos/agent/use/TOOL from the work area
  saved.jsonl    only after a save (the default save directory)
A second agent in the same work area uses .aos/agents/NAME/ in the same way (started with --agent-dir).
A turn may call the model any number of times (no limit).

Tools (run them yourself; each is the same small program under another name). Exit codes: 0 ok, 1 the agent said
no (e.g. the turn failed), 2 usage (bad option, nothing to send, text not UTF-8), 3 agent not reachable,
4 connection lost before the answer, 5 local trouble (cannot read stdin, cannot write stdout), 130 interrupted.
"""
PIPES = """
Write-only delivery targets (named pipes; no reply; one line = one item):
%(lines)s
  Lines longer than 4096 bytes from two writers at once may get mixed; a writer that pauses more than
  1 second in the middle of a line splits it into two messages. A line over 1 MiB is dropped.
  If the agent is not running, a writer either blocks (pipe left by a crash) or gets an error
  (pipe removed on a clean stop; the directory is not writable). Check the state first when it matters.
"""
SOCK = """
Delivery target with replies: sock (unix stream socket, owner only). One connection = one request.
  Send one JSON line: {"op": TOOL, "args": [ARG, ...], "stdin": TEXT or null, "cwd": DIR} (what the tools do).
  Every reply line is a JSON object: "out"/"err" = text for stdout/stderr, "prompt" = send back {"line": "..."}
  (or {"eof": true}), "read_stdin" = send back {"stdin": TEXT or null}; other keys are details. The last line
  has "ok" and "exit" (the tool's exit code); then the agent closes the connection.
  Older forms, still taken: {"op": TOOL, "text": "..."} (the text as stdin) and {"op": TOOL, "cmd": "SUB REST"}.
  A connection that sends nothing for 30 seconds is closed.
"""


def indent(text, n):
    return "\n".join((" " * n + line) if line else line for line in text.strip("\n").split("\n"))


def describe(agent):
    """The description file: HEAD, then every tool's `about` (subcommands under their group), pipes, sock."""
    reg, out = agent.reg, [HEAD % {"name": agent.name}]
    for top in reg.tops():
        subs = reg.subs(top)
        if subs:
            out.append("  %-14s CMD is one of:" % (top + " CMD"))
            out += [indent(c.about or c.usage or c.sub, 19) for c in subs]
        else:
            c = reg.find(top)
            out.append(indent(c.about or c.usage or top, 2))
    lines = []
    for top in reg.pipes():
        subs = reg.subs(top)
        if subs:
            no = [c.sub for c in subs if not c.pipe]
            lines.append("  %-14s each line is one %s command (like: %s LINE)%s" % (
                top + ".in", top, top, "; not taken here (no reply possible): %s; refusals are counted in the "
                "state's pipes" % ", ".join(no) if no else ""))
        else:
            lines.append("  %-14s each line is one message for %s (like: echo LINE | %s)" % (top + ".in", top, top))
    text = "\n".join(out) + "\n"
    if lines:
        text += PIPES % {"lines": "\n".join(lines)}
    return text + SOCK


def put_file(a, rel, data, mode):
    """Put a file at rel (inside the dir) with this content and mode, only if it differs. Setup time only."""
    dfd = a.dir_fd
    d, base = os.path.split(rel)
    tmp = os.path.join(d, ".%s.new" % base)
    try:
        os.unlink(tmp, dir_fd=dfd)                   # left by a setup that crashed
    except FileNotFoundError:
        pass
    try:
        fd = os.open(rel, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=dfd)
        with os.fdopen(fd, "rb") as f:
            st = os.fstat(f.fileno())
            if stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode) == mode and f.read() == data:
                return
    except OSError:
        pass
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=dfd)
    try:
        view = memoryview(data)
        while view:
            view = view[os.write(fd, view):]
        os.fchmod(fd, mode)
    finally:
        os.close(fd)
    os.replace(tmp, rel, src_dir_fd=dfd, dst_dir_fd=dfd)


def install_tools(a):
    """client.py once per tool name; the first line becomes '#!<this python> -I'."""
    with open(CLIENT, "rb") as f:
        data = f.read()
    exe = sys.executable
    if exe and os.path.isabs(exe) and not any(c.isspace() for c in exe):
        # -I: the tool never imports from the agent's directory and ignores PYTHON* variables
        data = data.replace(b"#!/usr/bin/env python3\n", b"#!%s -I\n" % exe.encode(), 1)
    for name in a.reg.tops():
        put_file(a, name, data, TOOL_MODE)


def install_decl(a):
    dfd = a.dir_fd
    for d in DECL_DIRS:
        try:
            st = os.stat(d, dir_fd=dfd, follow_symlinks=False)
        except FileNotFoundError:
            os.mkdir(d, DIR_OPEN_MODE, dir_fd=dfd)
            continue
        if not stat.S_ISDIR(st.st_mode):
            raise SetupError("%s/%s exists and is not a directory; not touching it" % (a.dir, d))
        if stat.S_IMODE(st.st_mode) != DIR_OPEN_MODE:
            os.chmod(d, DIR_OPEN_MODE, dir_fd=dfd)
    put_file(a, MARKER, MARKER_TEXT, DECL_MODE)
    put_file(a, ".aos/decl/aos/name", (a.name + "\n").encode(), DECL_MODE)
    put_file(a, ".aos/decl/aos/description", describe(a).encode(), DECL_MODE)
    put_file(a, ".aos/decl/aos/util/suffix/in", SUFFIX_IN.encode(), DECL_MODE)
    put_file(a, ".aos/decl/aos/util/suffix/out", SUFFIX_OUT.encode(), DECL_MODE)
    self_links.install_self(a, put_file, DECL_MODE)
    for d in reversed(DECL_DIRS):
        os.chmod(d, DIR_MODE, dir_fd=dfd)


def check_sock_path(d):
    """The tools connect to DIR/sock by its full path, which a unix socket allows up to SOCK_PATH_MAX bytes."""
    p = os.path.join(os.path.realpath(d), "sock")
    n = len(os.fsencode(p))
    if n > SOCK_PATH_MAX:
        raise SetupError("the socket path %s is %d bytes; a unix socket path can be at most %d bytes, so no tool "
                         "could reach the agent. Use a shorter directory: set XDG_RUNTIME_DIR (or TMPDIR) to a "
                         "shorter path, or give --dir SHORT_DIR" % (p, n, SOCK_PATH_MAX))


def setup_inside(a):
    """A stale sock is removed (we hold the lock: its agent is dead); tools, declarations, pipes, then sock."""
    check_sock_path(a.dir)
    dfd = a.dir_fd
    try:
        st = os.stat("sock", dir_fd=dfd, follow_symlinks=False)
    except FileNotFoundError:
        st = None
    if st is not None:
        if not stat.S_ISSOCK(st.st_mode):
            raise SetupError("%s/sock exists and is not a socket; not touching it" % a.dir)
        os.unlink("sock", dir_fd=dfd)
        log("removed stale socket %s/sock" % a.dir)
    for f in a.fifos:
        f.check()
    install_tools(a)
    install_decl(a)
    for f in a.fifos:
        f.open()
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    old_umask = os.umask(SOCK_UMASK)
    try:
        at_dir(a, lambda: s.bind("sock"))      # created owner-only (0600)
    except BaseException:
        s.close()
        raise
    finally:
        os.umask(old_umask)
    a.sock = s
    a.sock_ino = os.stat("sock", dir_fd=dfd, follow_symlinks=False).st_ino

