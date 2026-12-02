#!/usr/bin/env python3
"""agentd.py - a minimal resident agent: one process working in its cwd (the work area), a per-process directory
(one unix socket, two write-only named pipes, tools), and in the work area .aos/agent/ (marker, links, saves);
the brain is an OpenAI-compatible HTTP endpoint. Everything lives in memory; nothing is written unless asked."""
import argparse
import asyncio
import collections
import ctypes
import datetime
import errno
import fcntl
import ipaddress
import json
import math
import os
import signal
import socket
import ssl
import stat
import subprocess
import sys
import tempfile
import time
import urllib.parse

HERE = os.path.dirname(os.path.realpath(__file__))
TOOL_TEMPLATE = os.path.join(HERE, "bobtool.py")
GUARD = os.path.join(HERE, "shellguard.py")      # runs each shell tool command; see that file
TOOL_NAMES = ("say", "ask", "ctl", "history.out", "state.out")
FIFO_NAMES = ("say.in", "ctl.in")
SAVE_NAME = "saved.jsonl"
MARKER = ".aos/agentd"                    # left by agentd in a directory it set up; later starts require it
MARKER_TEXT = b"This directory was set up by agentd.py (agent-sock-1202) and belongs to a resident agent.\n"
SAVE_FORMAT = 2                           # 2: the header also records the definition ("def")
AGENT_DIR = ".aos/agent"                  # in the work area: marker, links, default save place
AGENTS_DIR = ".aos/agents"                # .aos/agents/NAME: for more agents working in the same folder
RUNNING, PROC_LINK, USE_LINK = "running", "proc", "use"
DEF_DECL = ".aos/decl/aos/agent/def/path"  # in a --def directory: names the definition file (relative)
DEF_KEYS = ("system", "system_file", "model", "llm_url", "name", "autosave")
DEF_FIELDS = ("name", "system", "model", "llm_url", "autosave")   # what a definition (and a save) settles
DEFAULT_NAME = "agent"
MAX_DEF = 1 << 20                         # largest definition or system prompt file read
CTL_WORDS = ("save", "load", "dump", "state", "stop", "cancel", "autosave")
CTL_USAGE = "ctl command must be one of: save [DIR], load [DIR], dump, state, cancel, stop, autosave SECONDS|off"
CTL_NEEDS_REPLY = ("dump", "state")       # refused on ctl.in: a named pipe gives no reply
MAX_LINE = 1 << 20                        # longest request line accepted on the socket or a named pipe
MAX_REPLY = 64 << 20                      # largest HTTP reply body accepted from the model endpoint
FIFO_FLUSH_S = 1.0                        # a pipe line without "\n" is taken as a whole line after this quiet time
CONN_IDLE_S = 30.0                        # a connection that sends no request line in this time is closed
SHELL_GRACE_S = 0.3                       # after the command's shell exits, wait this long for remaining output
STEP_S = 5.0                              # bound for each waiting step of shutdown
GUARD_WAIT_S = 3.0                        # how long the agent waits for the shell guard's clean-up report
AUTOSAVE_MIN_S = 1.0                      # shorter autosave periods are refused
AUTOSAVE_BACKOFF_MAX_S = 600.0            # after failed saves the next try waits up to this long
PR_SET_PDEATHSIG = 1

# permissions (owner only)
DIR_MODE, DIR_OPEN_MODE = 0o500, 0o700    # the agent's directory: read+search; writable only during setup/teardown
TOOL_MODE, DECL_MODE = 0o500, 0o400
SAVE_DIR_MODE, SAVE_MODE = 0o700, 0o400
SOCK_UMASK, FIFO_MODE = 0o177, 0o200
AGENT_DIR_MODE, RUNTIME_MODE, RUNNING_MODE = 0o700, 0o700, 0o600

DEFAULT_SYSTEM = ("You are a helpful agent. You can run shell commands and read, write and edit files "
                  "with the tools given. Answer briefly.")
DESCRIPTION = """\
{name}: a resident agent. This is its per-process directory: the tools and delivery targets named here are in
this directory (the one holding .aos/); tools work from any cwd.
Nothing is written to disk unless you ask: the conversation lives in memory only.
If the agent dies before a save, the whole conversation is gone.
This directory is not writable: only the agent changes it, and only when it starts and stops. In the default
place ($XDG_RUNTIME_DIR/aos/proc/PID) the agent removes it when it stops cleanly.
.aos/agentd marks it as set up by agentd; agentd refuses any other non-empty directory.
The agent's work area is the directory it was started in (cwd in ctl state); the model's tools (shell, read,
write, edit) work there. In the work area, .aos/agent/ (agent_dir in ctl state) holds:
  running        who is working here (JSON: name, pid, proc_start, proc_dir, started_at); locked while the agent
                 lives, removed when it stops cleanly
  proc           link to /proc/PID (the agent's process)
  use            link to this directory: e.g. ./.aos/agent/use/ask "hello" from the work area
  saved.jsonl    only after a save (the default save directory)
A second agent in the same work area uses .aos/agents/NAME/ in the same way (started with --agent-dir).
A turn may call the model any number of times (no limit); ctl state shows the count so far as rounds.
Stop a turn that does not end with ctl cancel.

Tools (run them yourself). Exit codes: 0 ok, 1 the agent said no (e.g. the turn failed), 2 usage
(bad option, nothing to send, text not UTF-8), 3 agent not reachable, 4 connection lost before the answer,
5 local trouble (cannot read stdin, cannot write stdout), 130 interrupted.
  say TEXT       deliver a message; prints its id once accepted
  ask TEXT       deliver a message, wait, print the agent's final answer
  ctl CMD        CMD is one of:
                   save [DIR]        write saved.jsonl into DIR now; without DIR into the default save directory
                                     (the work area's .aos/agent/ unless the agent was started with --save-dir;
                                     save_dir in ctl state).
                                     A missing DIR is made (owner only; its parent must exist). Saving to another
                                     DIR is a copy: autosave still writes to the default one, and only a save to
                                     the default one counts for dirty
                   load [DIR]        replace the conversation in memory with the one saved in DIR (default: the
                                     default save directory), autosave setting included (name, system prompt
                                     and model stay); unsaved turns are discarded. Refused (busy) while a turn
                                     runs or messages are queued.
                                     A bad save changes nothing. After a load from another DIR, dirty is true
                   dump              print the conversation as JSONL on stdout; writes nothing
                   autosave SECONDS  save to the default save directory every SECONDS (at least 1), but only when
                                     there is something new; after a failed save the wait doubles each time, up to
                                     10 minutes
                   autosave off      stop saving by itself
                   state             print one JSON line: stage, rounds, queue, turns, cwd, agent_dir, proc_dir,
                                     save_dir, last_save, autosave, dirty, pipe counters
                   cancel            abort the current turn (the queue goes on); prints "cancelled turn N",
                                     or "turn N is being cancelled" if it has not ended within 5 seconds
                   stop              shut down (aborts the current turn; saves first only if autosave is on)
                 DIR: the rest of the line, spaces included. With the ctl tool a relative DIR is taken from
                 your current directory; on ctl.in and the socket, from the agent's cwd. ~ is not expanded.
                 DIR must not be a symbolic link (as its last part), must be yours and not writable by others.
  history.out    same as ctl dump; e.g. ./history.out >> history.jsonl (cat history.out shows the program)
  state.out      same as ctl state
  TEXT may also come on stdin. Options (-h, -v, --) only before the text.

Write-only delivery targets (named pipes; no reply; one line = one item):
  say.in         echo "hello" > say.in     each line is one message, like say
  ctl.in         echo save > ctl.in        each line is one ctl command; dump and state are refused here
                                           (no reply possible); refusals are counted in ctl state
  Lines longer than 4096 bytes from two writers at once may get mixed; a writer that pauses more than
  1 second in the middle of a line splits it into two messages. A line over 1 MiB is dropped.
  If the agent is not running, a writer either blocks (pipe left by a crash) or gets an error
  (pipe removed on a clean stop; the directory is not writable). Check with ctl state first when it matters.

Delivery target with replies: sock (unix stream socket, owner only). One connection = one request.
  Send one JSON line: {{"op": "say"|"ask", "text": "..."}} or {{"op": "ctl", "cmd": "save"}}.
  Every reply line is a JSON object: "event" = progress, "dump" = one conversation line,
  the last line has "ok" and "status"; then the agent closes the connection.
  A connection that sends nothing for 30 seconds is closed.
  Example: printf '{{"op":"ctl","cmd":"state"}}\\n' | nc -U sock

Saved file (exists only after a save): saved.jsonl in a save directory. First line: settings
{{"aos_agent_save": 2, "next_id", "def": {{"name", "system", "model", "llm_url", "autosave"}}, ...}} (the
definition; never the API key); then one line per message {{"turn", "at", "msg"}} (msg is an OpenAI-shaped chat
message). Started with neither --def nor --load (nor --no-load), the agent reads the default save directory's
file, and the definition in it brings back the same agent. Other save formats are refused.
A turn that failed or was cancelled keeps what it did, followed by a note from agentd saying why it ended.
ctl dump prints the same message lines without the settings line.
"""
SUFFIX_IN = ("In this directory, a name ending in .in is a write-only delivery target: write lines into it "
             "(echo \"hello\" > say.in). Nothing comes back; use a tool or the socket to see results.\n")
SUFFIX_OUT = ("In this directory, a name ending in .out is a tool that prints something when you run it "
              "(./history.out >> history.jsonl). cat shows the program, not the output.\n")
DECL_DIRS = (".aos", ".aos/decl", ".aos/decl/aos", ".aos/decl/aos/util", ".aos/decl/aos/util/suffix")

TOOL_DEFS = [
    {"type": "function", "function": {
        "name": "shell", "description": "Run a shell command (/bin/sh -c) in the agent's working directory. Returns exit code, "
                                        "stdout, stderr. Every process the command starts is killed when the "
                                        "command's shell exits (also ones in the background, in a new session or "
                                        "process group): nothing keeps running after the call. timeout_s: seconds.",
        "parameters": {"type": "object", "properties": {
            "command": {"type": "string"}, "timeout_s": {"type": "number"}}, "required": ["command"]}}},
    {"type": "function", "function": {
        "name": "read", "description": "Read a text file (a relative path is taken from the agent's working directory).",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "write", "description": "Write a whole file (creates or replaces it).",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}}},
    {"type": "function", "function": {
        "name": "edit", "description": "Replace old_string with new_string in a UTF-8 file; old_string must occur "
                                       "exactly once.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "old_string": {"type": "string"}, "new_string": {"type": "string"}},
            "required": ["path", "old_string", "new_string"]}}},
]

_libc = ctypes.CDLL(None, use_errno=True)


def die_with_parent(sig, fd3=None):
    """preexec_fn: the child gets `sig` when the agent dies, even by SIGKILL (Linux PR_SET_PDEATHSIG).
    fd3: also make this fd the child's fd 3 (pass_fds=(3,) keeps it open through exec)."""
    parent = os.getpid()

    def hook():
        _libc.prctl(PR_SET_PDEATHSIG, int(sig), 0, 0, 0)
        if os.getppid() != parent:           # the agent died between fork and prctl
            os._exit(1)
        if fd3 is not None:
            os.dup2(fd3, 3)
    return hook


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")


def log(msg):
    """One line on stderr. Never raises: a closed terminal or a dead pipe reader must not break the agent."""
    try:
        os.write(2, ("agentd[%d]: %s\n" % (os.getpid(), msg)).encode("utf-8", "backslashreplace"))
    except Exception:
        pass


def clean_str(s):
    """Lone surrogates (e.g. from a JSON "\\ud800" escape) cannot be encoded as UTF-8; replace them."""
    try:
        s.encode("utf-8")
        return s
    except UnicodeEncodeError:
        return s.encode("utf-8", "surrogatepass").decode("utf-8", "replace")


def text_of(arg):
    """A command-line string (non-UTF-8 bytes arrive as surrogate escapes) as clean text: one U+FFFD per bad byte."""
    try:
        return os.fsencode(arg).decode("utf-8", "replace")
    except UnicodeError:
        return clean_str(arg)


def clean(obj):
    """clean_str on every string inside obj (keys too)."""
    if isinstance(obj, str):
        return clean_str(obj)
    if isinstance(obj, dict):
        return {clean_str(k) if isinstance(k, str) else k: clean(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [clean(v) for v in obj]
    return obj


def jline(obj):
    """One JSON line as bytes. Never raises."""
    try:
        return (json.dumps(obj, ensure_ascii=False, default=str) + "\n").encode("utf-8")
    except (UnicodeEncodeError, ValueError, TypeError, RecursionError):
        try:
            return (json.dumps(obj, ensure_ascii=True, default=str) + "\n").encode("ascii")
        except Exception:
            return b'{"ok": false, "status": "error", "error": "EncodeError", "msg": "could not encode a reply"}\n'


def short(text, n=200):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[:n] + "..."


def parse_ctl(text):
    """'autosave 30' -> ('autosave', 30.0); 'autosave off' -> ('autosave', None); 'save' -> ('save', None);
    'save my dir' -> ('save', 'my dir'): for save and load the rest of the line (trimmed) is a directory."""
    parts = text.strip().split(None, 1) if isinstance(text, str) else []
    if not parts or parts[0] not in CTL_WORDS:
        raise ValueError(CTL_USAGE)
    word, rest = parts[0], (parts[1].strip() if len(parts) > 1 else "")
    if word in ("save", "load"):
        return word, rest or None
    if word != "autosave":
        if rest:
            raise ValueError("ctl %s takes no argument" % word)
        return word, None
    rest = rest.split()
    if len(rest) != 1:
        raise ValueError("usage: autosave SECONDS|off")
    if rest[0] == "off":
        return word, None
    try:
        secs = float(rest[0])
    except ValueError:
        secs = -1
    if not secs >= AUTOSAVE_MIN_S or secs == float("inf"):
        raise ValueError("autosave needs a number of seconds >= %g, or off" % AUTOSAVE_MIN_S)
    return word, secs


def os_error(e):
    """An OSError as 'file: reason'."""
    return "%s: %s" % (e.filename, e.strerror) if e.filename and e.strerror else str(e)


def open_save_dir(path, shown, create, dir_fd=None, fix_mode=False):
    """Open a save directory. Its last part must not be a symbolic link; it must be ours and not writable by
    group or others (fix_mode: make it 0700 instead; for DIR/save, which agentd owns). create: make it if
    missing, owner only (its parent must exist). Raises SaveError."""
    if create:
        try:
            os.mkdir(path, SAVE_DIR_MODE, dir_fd=dir_fd)
        except FileExistsError:
            pass
        except FileNotFoundError:
            raise SaveError("cannot make %s: its parent directory does not exist" % shown)
        except OSError as e:
            raise SaveError("cannot make %s: %s" % (shown, e.strerror or e))
    try:
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=dir_fd)
    except FileNotFoundError:
        raise SaveError("%s does not exist" % shown)
    except OSError as e:
        try:
            link = stat.S_ISLNK(os.stat(path, dir_fd=dir_fd, follow_symlinks=False).st_mode)
        except OSError:
            link = False
        if link:
            raise SaveError("%s is a symbolic link; give the directory it points to" % shown)
        if e.errno == errno.ENOTDIR:
            raise SaveError("%s is not a directory" % shown)
        raise SaveError("cannot open %s: %s" % (shown, e.strerror or e))
    st = os.fstat(fd)
    problem = None
    if st.st_uid != os.getuid():
        problem = "%s is owned by uid %d, not by you; refusing to use it" % (shown, st.st_uid)
    elif fix_mode and stat.S_IMODE(st.st_mode) != SAVE_DIR_MODE:
        os.fchmod(fd, SAVE_DIR_MODE)
    elif st.st_mode & 0o022:
        problem = "%s is writable by group or others (mode %o); refusing to use it" % (shown, stat.S_IMODE(st.st_mode))
    if problem:
        os.close(fd)
        raise SaveError(problem)
    return fd


def read_save(dir_fd, path):
    """Read saved.jsonl in the open directory dir_fd -> {"records", "turns", "next_id", "autosave", "saved_at"}.
    FileNotFoundError if there is none; SaveError (naming path and line) if it cannot be used."""
    try:
        fd = os.open(SAVE_NAME, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=dir_fd)
    except FileNotFoundError:
        raise
    except OSError as e:
        if e.errno == errno.ELOOP:
            raise SaveError("%s is a symbolic link; not reading it" % path)
        raise SaveError("cannot open %s: %s" % (path, e.strerror or e))
    with os.fdopen(fd, "rb") as f:
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode):
            raise SaveError("%s is not a regular file" % path)
        if st.st_uid != os.getuid():
            raise SaveError("%s is owned by uid %d, not by you; not reading it" % (path, st.st_uid))
        data = f.read()
    records, head, ids = [], None, []
    for n, raw in enumerate(data.splitlines(), 1):
        try:
            obj = json.loads(raw.decode("utf-8"))
            if n == 1:
                if isinstance(obj, dict) and obj.get("aos_agent_save") not in (None, SAVE_FORMAT):
                    raise SaveError("%s is a save of format %r (an older agentd); this agentd reads format %d "
                                    "only" % (path, obj.get("aos_agent_save"), SAVE_FORMAT))
                if not isinstance(obj, dict) or obj.get("aos_agent_save") != SAVE_FORMAT:
                    raise ValueError("first line is not a save header of format %d" % SAVE_FORMAT)
                head = obj
                continue
            tid = obj["turn"]
            if not isinstance(tid, int) or not isinstance(obj.get("msg"), dict):
                raise ValueError("not a {turn, at, msg} line")
        except UnicodeDecodeError:
            raise SaveError("cannot read %s line %d (not UTF-8)" % (path, n))
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError) as e:
            raise SaveError("cannot read %s line %d (%s)" % (path, n, short(e, 120)))
        records.append(clean(obj))
        if not ids or ids[-1] != tid:
            ids.append(tid)
    if head is None:
        raise SaveError("%s is empty" % path)
    nid = head.get("next_id")
    d = head.get("def") if isinstance(head.get("def"), dict) else {}
    a = d.get("autosave")
    autosave = a if isinstance(a, (int, float)) and not isinstance(a, bool) and AUTOSAVE_MIN_S <= a < math.inf else None
    definition = {k: clean_str(d[k]) for k in ("name", "system", "model", "llm_url") if isinstance(d.get(k), str)}
    definition["autosave"] = autosave
    return {"records": records, "turns": len(ids),
            "next_id": max(nid if isinstance(nid, int) else 1, max(ids, default=0) + 1),
            "autosave": autosave, "def": definition, "saved_at": head.get("saved_at")}


def proc_start(pid="self"):
    """A process's start time in clock ticks since boot (/proc/PID/stat field 22), or None."""
    try:
        with open("/proc/%s/stat" % pid, "rb") as f:
            return int(f.read().rsplit(b")", 1)[1].split()[19])
    except (OSError, ValueError, IndexError):
        return None


def read_small(path, what):
    """A regular file's bytes (at most MAX_DEF). Raises SetupError naming what it is."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK)
    except OSError as e:
        raise SetupError("cannot read %s %s: %s" % (what, path, e.strerror or e))
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise SetupError("%s %s is not a regular file" % (what, path))
        data = f.read(MAX_DEF + 1)
    if len(data) > MAX_DEF:
        raise SetupError("%s %s is larger than %d bytes" % (what, path, MAX_DEF))
    return data


def read_definition(path, cwd):
    """--def PATH -> the settings it gives ({key: value} with keys from DEF_FIELDS). PATH is the definition file
    (a JSON object; every key optional), or a directory D whose declaration D/.aos/decl/aos/agent/def/path names
    the definition file relative to D (its first line). A relative PATH is taken from cwd. Raises SetupError."""
    p = os.path.join(cwd, path)
    if os.path.isdir(p):
        decl = os.path.join(p, DEF_DECL)
        if not os.path.lexists(decl):
            raise SetupError("--def %s is a directory without the declaration %s (its first line names the "
                             "definition file, relative to the directory); nothing to go by" % (path, DEF_DECL))
        try:
            rel = read_small(decl, "the declaration").split(b"\n", 1)[0].decode("utf-8").strip()
        except UnicodeDecodeError:
            raise SetupError("the declaration %s is not UTF-8 text" % decl)
        if not rel or "\0" in rel:
            raise SetupError("the declaration %s names no file (its first line is empty)" % decl)
        f = os.path.join(p, rel)
        if os.path.isdir(f):
            raise SetupError("the declaration %s names %s, a directory; it must name the definition file" % (decl, f))
    else:
        f = p
    raw = read_small(f, "the definition file")
    try:
        obj = json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError) as e:
        raise SetupError("the definition file %s is not JSON: %s" % (f, short(e, 120)))
    if not isinstance(obj, dict):
        raise SetupError("the definition file %s must hold a JSON object" % f)
    unknown = sorted(k for k in obj if k not in DEF_KEYS)
    if unknown:
        raise SetupError("the definition file %s has unknown keys %s; known keys: %s"
                         % (f, ", ".join(unknown), ", ".join(DEF_KEYS)))
    for k in ("system", "system_file", "model", "llm_url", "name"):
        if k in obj and not (isinstance(obj[k], str) and obj[k]):
            raise SetupError("in the definition file %s, %s must be a non-empty string" % (f, k))
    if "system" in obj and "system_file" in obj:
        raise SetupError("the definition file %s gives both system and system_file; give one" % f)
    out = {k: obj[k] for k in ("system", "model", "llm_url", "name") if k in obj}
    if "system_file" in obj:
        sf = os.path.join(os.path.dirname(f), obj["system_file"])
        try:
            out["system"] = read_small(sf, "the system prompt file").decode("utf-8")
        except UnicodeDecodeError:
            raise SetupError("the system prompt file %s is not UTF-8 text" % sf)
    if "autosave" in obj:
        a = obj["autosave"]
        if a is None or a is False or a == "off" or (type(a) in (int, float) and a == 0):
            out["autosave"] = 0                      # explicitly off
        elif isinstance(a, (int, float)) and not isinstance(a, bool) and AUTOSAVE_MIN_S <= a < math.inf:
            out["autosave"] = float(a)
        else:
            raise SetupError("in the definition file %s, autosave must be a number of seconds >= %g, or \"off\""
                             % (f, AUTOSAVE_MIN_S))
    return out


def runtime_base():
    """(path, open fd, note) of the directory that holds per-process directories: $XDG_RUNTIME_DIR/aos/proc, or
    $TMPDIR/aos-UID/proc (TMPDIR usually /tmp) when XDG_RUNTIME_DIR is unset or unusable; note says why then.
    Missing levels are made owner-only. Raises SetupError."""
    uid, note = os.getuid(), None
    x = os.environ.get("XDG_RUNTIME_DIR")
    if not x:
        note = "XDG_RUNTIME_DIR is not set"
    elif not os.path.isabs(x):
        note = "XDG_RUNTIME_DIR (%s) is not an absolute path" % x
    else:
        try:
            st = os.stat(x)
            if not stat.S_ISDIR(st.st_mode) or st.st_uid != uid or st.st_mode & 0o022:
                note = "XDG_RUNTIME_DIR (%s) is not a directory of yours that only you can write" % x
        except OSError as e:
            note = "XDG_RUNTIME_DIR (%s): %s" % (x, e.strerror or e)
    if note is None:
        root, levels = x, [("aos", 0o022), ("proc", 0o022)]
    else:                                            # a shared place: the first level must be ours alone
        root, levels = tempfile.gettempdir(), [("aos-%d" % uid, 0o077), ("proc", 0o022)]
    path = root
    try:
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    except OSError as e:
        raise SetupError("cannot open %s: %s" % (root, e.strerror or e))
    for name, bad in levels:
        path = os.path.join(path, name)
        try:
            try:
                os.mkdir(name, RUNTIME_MODE, dir_fd=fd)
            except FileExistsError:
                pass
            nfd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
        except OSError as e:
            os.close(fd)
            raise SetupError("cannot use %s for the per-process directory: %s (a symbolic link or not a directory?)"
                             % (path, e.strerror or e))
        os.close(fd)
        fd = nfd
        st = os.fstat(fd)
        if st.st_uid != uid or st.st_mode & bad:
            os.close(fd)
            raise SetupError("%s is not yours alone (owner uid %d, mode %o); refusing to put the per-process "
                             "directory there" % (path, st.st_uid, stat.S_IMODE(st.st_mode)))
    return path, fd, note


def remove_tree(parent_fd, name):
    """rm -rf of parent_fd/name (a directory; read-only levels are made writable first). No symlink is followed."""
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent_fd)
    try:
        os.fchmod(fd, 0o700)
        for e in os.listdir(fd):
            if stat.S_ISDIR(os.stat(e, dir_fd=fd, follow_symlinks=False).st_mode):
                remove_tree(fd, e)
            else:
                os.unlink(e, dir_fd=fd)
    finally:
        os.close(fd)
    os.rmdir(name, dir_fd=parent_fd)


def release_writers(dir_fd):
    """A writer blocked in open() on a dead agent's named pipe would wait forever once the pipe is removed:
    open each pipe for reading once (and close it), so such a writer's open returns and its write fails (EPIPE)."""
    for name in FIFO_NAMES:
        try:
            if stat.S_ISFIFO(os.stat(name, dir_fd=dir_fd, follow_symlinks=False).st_mode):
                os.chmod(name, 0o600, dir_fd=dir_fd)         # checked: a pipe, not a link
                os.close(os.open(name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=dir_fd))
        except OSError:
            pass


def clean_stale(base_fd, base):
    """Remove per-process directories left by agents that are gone (killed): one is in use exactly while its
    agent holds the lock on it, so an unlocked one is stale (a dead PID, or a PID now used by another process).
    Only names agentd makes (PID, .PID.new); only ones that carry the agentd marker or are empty."""
    try:
        names = os.listdir(base_fd)
    except OSError:
        return
    for name in names:
        tmp = name.startswith(".") and name.endswith(".new") and name[1:-4].isdigit()
        if not (name.isdigit() or tmp):
            continue
        try:
            fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=base_fd)
        except OSError:
            continue
        try:
            if os.fstat(fd).st_uid != os.getuid():
                continue
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                continue                             # a live agent holds it
            pid = int(name[1:-4] if tmp else name)
            if tmp and pid != os.getpid() and os.path.exists("/proc/%d" % pid):
                continue                             # perhaps being made right now (not locked yet)
            try:
                ours = stat.S_ISREG(os.stat(MARKER, dir_fd=fd, follow_symlinks=False).st_mode)
            except OSError:
                ours = False
            ours = ours or not os.listdir(fd)
            if not ours:
                log("leaving %s/%s alone: not locked, but no %s in it" % (base, name, MARKER))
                continue
            release_writers(fd)
            remove_tree(base_fd, name)
            log("removed %s/%s, left by an agent that is gone" % (base, name))
        except OSError as e:
            log("could not remove %s/%s: %s" % (base, name, os_error(e)))
        finally:
            os.close(fd)


def safe_name(name):
    """A name as one path component (for .aos/agents/NAME)."""
    s = name.replace("/", "_").replace("\0", "_")
    return s if s not in ("", ".", "..") else DEFAULT_NAME


class SetupError(Exception):
    pass


class SaveError(Exception):
    """A save directory or save file that cannot be used; the message says why."""


class BrainError(Exception):
    pass


class TurnFailed(Exception):
    def __init__(self, status, msg):
        super().__init__(msg)
        self.status = status


# ---------------------------------------------------------------- brains: async callable(messages, tools) -> message

class HttpError(Exception):
    pass


def quote_target(s):
    """Percent-encode what may not appear raw in an HTTP request target: spaces, control characters, non-ASCII."""
    return "".join(c if 0x21 <= ord(c) < 0x7f else urllib.parse.quote(c, safe="") for c in s)


class HttpBrain:
    """POST {base}/chat/completions (OpenAI shape, not streamed) over asyncio streams in the agent's own thread.
    No thread pool, no child process; cancelling the awaiting task closes the connection at once.
    Proxy variables (HTTP_PROXY, ...) are not used. For https, OpenSSL's default trust store is used; it honours
    SSL_CERT_FILE and SSL_CERT_DIR. The API key is replaced by *** in everything derived from a reply or an error."""

    NOLEN_QUIET_S = 0.2                  # body without a length: after this much quiet, a complete JSON body is done

    def __init__(self, url, model, api_key=None, timeout=300.0):
        url = clean_str(url)
        u = urllib.parse.urlsplit(url)
        if u.scheme not in ("http", "https") or not u.hostname:
            raise ValueError("the model address must look like http://HOST[:PORT]/PATH or https://...; got %r" % url)
        if not u.hostname.isascii():
            raise ValueError("the host name in %r must be ASCII (use its xn-- form)" % url)
        if api_key is not None and not (api_key.isascii() and api_key.isprintable()):
            raise ValueError("OPENAI_API_KEY must be printable ASCII")
        self.https = u.scheme == "https"
        self.host = u.hostname
        try:
            self.port = u.port or (443 if self.https else 80)
        except ValueError:
            raise ValueError("bad port in %r" % url)
        path = u.path.rstrip("/")
        if not path.endswith("/chat/completions"):      # a full address is used as it is
            path += "/chat/completions"
        path = quote_target(path)
        self.target = path + ("?" + quote_target(u.query) if u.query else "")
        self.host_header = u.netloc.rsplit("@", 1)[-1]
        self.label = "%s://%s%s" % (u.scheme, self.host_header, path)
        self.model, self.api_key, self.timeout = model, api_key, timeout
        self.ssl = ssl.create_default_context() if self.https else None
        self.spawned = 0
        self.stats = {"calls": 0, "errors": 0, "last_error": None, "last_seconds": None,
                      "last_finish_reason": None, "last_message_keys": None}

    def describe(self):
        return {"url": self.label, "model": self.model, **self.stats}

    def redact(self, obj):
        """The API key replaced by *** in every string inside obj (keys too)."""
        if not self.api_key:
            return obj
        if isinstance(obj, str):
            return obj.replace(self.api_key, "***")
        if isinstance(obj, dict):
            return {self.redact(k): self.redact(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self.redact(v) for v in obj]
        return obj

    def _show(self, data, n):
        """Bytes from the server, for an error message: decoded, key removed, then shortened."""
        return repr(short(self.redact(data.decode("latin-1")), n))

    async def __call__(self, messages, tools):
        body = {"model": self.model, "messages": messages, "stream": False}
        if tools:
            body["tools"] = tools
        data = jline(body)[:-1]
        self.stats["calls"] += 1
        t0 = time.monotonic()
        try:
            try:
                async with asyncio.timeout(self.timeout):
                    status, headers, raw = await self._post(data)
            except TimeoutError:
                if time.monotonic() - t0 >= self.timeout * 0.99:
                    raise BrainError("no reply from %s within %g s" % (self.label, self.timeout))
                raise BrainError("connecting to %s timed out" % self.label)
            except ConnectionRefusedError:
                raise BrainError("connection refused by %s:%d (is the endpoint running?)" % (self.host, self.port))
            except socket.gaierror as e:
                raise BrainError("cannot resolve %s: %s" % (self.host, e.strerror or e))
            except ssl.SSLError as e:
                raise BrainError("TLS error talking to %s: %s" % (self.label, e.reason or e))
            except asyncio.IncompleteReadError:
                raise BrainError("%s closed the connection in the middle of the reply" % self.label)
            except (HttpError, ValueError, asyncio.LimitOverrunError) as e:
                raise BrainError("bad HTTP reply from %s: %s" % (self.label, e))
            except OSError as e:
                raise BrainError("talking to %s failed: %s" % (self.label, e.strerror or e))
            msg = self._parse(status, headers, raw)
        except BrainError as e:
            text = self.redact(str(e))
            self.stats["errors"] += 1
            self.stats["last_error"] = "%s %s" % (now(), text)
            raise BrainError(text) from None
        finally:
            self.stats["last_seconds"] = round(time.monotonic() - t0, 3)
        return msg

    def _addresses(self):
        try:
            ipaddress.ip_address(self.host)
            return [self.host]
        except ValueError:
            pass
        if self.host == "localhost":
            return ["127.0.0.1", "::1"]
        # Other names: a blocking lookup in the agent's thread (no thread pool). Usually /etc/hosts or a local cache.
        infos = socket.getaddrinfo(self.host, self.port, type=socket.SOCK_STREAM)
        return list(dict.fromkeys(i[4][0] for i in infos))

    async def _post(self, data):
        first = None
        for addr in self._addresses():                   # e.g. localhost: 127.0.0.1, then ::1
            try:
                reader, writer = await asyncio.open_connection(
                    addr, self.port, ssl=self.ssl, server_hostname=self.host if self.ssl else None, limit=1 << 16)
                break
            except ssl.SSLError:
                raise                                    # reached the server; trying another address won't help
            except OSError as e:
                first = first or e
        else:
            raise first or OSError(errno.EHOSTUNREACH, "no address")
        try:
            head = ["POST %s HTTP/1.1" % self.target, "Host: %s" % self.host_header, "User-Agent: agentd",
                    "Content-Type: application/json", "Accept: application/json", "Accept-Encoding: identity",
                    "Connection: close", "Content-Length: %d" % len(data)]
            if self.api_key:
                head.append("Authorization: Bearer %s" % self.api_key)
            writer.write(("\r\n".join(head) + "\r\n\r\n").encode("latin-1") + data)
            await writer.drain()
            while True:
                status, headers = await self._read_head(reader)
                if not (100 <= status < 200):
                    break
            return status, headers, await self._read_body(reader, headers)
        finally:
            writer.transport.abort()

    async def _read_head(self, reader):
        line = await reader.readline()
        if not line:
            raise HttpError("connection closed before a reply")
        parts = line.decode("latin-1").split(None, 2)
        if len(parts) < 2 or not parts[0].startswith("HTTP/") or not parts[1].isdigit():
            raise HttpError("not an HTTP status line: %s" % self._show(line, 80))
        headers, size = {}, 0
        while True:
            h = await reader.readline()
            size += len(h)
            if not h:
                raise HttpError("connection closed inside the headers")
            if h in (b"\r\n", b"\n"):
                break
            if size > 1 << 16 or len(headers) > 200:
                raise HttpError("headers too large")
            k, _, v = h.decode("latin-1").partition(":")
            headers[k.strip().lower()] = v.strip()
        return int(parts[1]), headers

    async def _read_body(self, reader, headers):
        if "chunked" in headers.get("transfer-encoding", "").lower():
            out = bytearray()
            while True:
                line = await reader.readline()
                if not line:
                    raise HttpError("connection closed inside a chunked reply")
                try:
                    n = int(line.split(b";")[0].strip(), 16)
                except ValueError:
                    raise HttpError("bad chunk size line %s" % self._show(line, 40))
                if n == 0:
                    while (await reader.readline()) not in (b"\r\n", b"\n", b""):
                        pass                                     # trailers
                    return bytes(out)
                if len(out) + n > MAX_REPLY:
                    raise HttpError("reply larger than %d bytes" % MAX_REPLY)
                out += await reader.readexactly(n)
                await reader.readexactly(2)
        if "content-length" in headers:
            try:
                n = int(headers["content-length"])
            except ValueError:
                raise HttpError("bad Content-Length %s" % self._show(headers["content-length"].encode("latin-1"), 40))
            if n > MAX_REPLY or n < 0:
                raise HttpError("reply of %d bytes refused" % n)
            return await reader.readexactly(n)
        # No length: the body ends when the server closes. A server that keeps the connection open anyway is not
        # waited for: once the body is a complete JSON document and nothing more came for NOLEN_QUIET_S, it is done.
        out = bytearray()
        while True:
            try:
                if out:
                    chunk = await asyncio.wait_for(reader.read(65536), self.NOLEN_QUIET_S)
                else:
                    chunk = await reader.read(65536)
            except TimeoutError:
                try:
                    json.loads(out.decode("utf-8"))
                    return bytes(out)
                except (ValueError, RecursionError):
                    continue
            if not chunk:
                return bytes(out)
            out += chunk
            if len(out) > MAX_REPLY:
                raise HttpError("reply larger than %d bytes" % MAX_REPLY)

    def _parse(self, status, headers, raw):
        text = self.redact(raw.decode("utf-8", "replace"))
        try:
            obj = json.loads(text)
        except (ValueError, RecursionError):
            obj = None

        def err_detail():
            e = obj.get("error") if isinstance(obj, dict) else None
            if isinstance(e, dict):
                e = e.get("message") or e.get("type") or json.dumps(e)
            return short(self.redact(str(e))) if e else ""
        if 300 <= status < 400:
            where = self.redact(headers.get("location") or "")
            raise BrainError("HTTP %d from %s: redirected to %s; agentd does not follow redirects (give that "
                             "address with --llm-url)" % (status, self.label, short(where, 300) or "(no Location)"))
        if not 200 <= status < 300:
            raise BrainError("HTTP %d from %s: %s" % (status, self.label, err_detail() or short(text) or "(empty)"))
        if not isinstance(obj, dict):
            raise BrainError("reply from %s is not a JSON object: %s" % (self.label, short(text, 100) or "(empty)"))
        choices = obj.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict) \
                or not isinstance(choices[0].get("message"), dict):
            d = err_detail()
            raise BrainError("reply from %s has no choices[0].message%s" % (self.label, ": " + d if d else ""))
        msg = choices[0]["message"]
        self.stats["last_finish_reason"] = self.redact(choices[0].get("finish_reason"))
        self.stats["last_message_keys"] = sorted(self.redact(list(msg)))
        return self.redact(clean(msg))


class FakeBrain:
    """In-process scripted brain for tests. Script items: a message dict, an Exception (raised), or
    callable(messages, tools) -> one of those. Script empty: echo the last user message."""

    def __init__(self, script=None, delay=0.0):
        self.script, self.delay, self.calls, self.spawned = list(script or []), delay, [], 0

    def describe(self):
        return {"fake": True, "calls": len(self.calls)}

    async def __call__(self, messages, tools):
        self.calls.append([dict(m) for m in messages])
        if self.delay:
            await asyncio.sleep(self.delay)
        if not self.script:
            text = next((m["content"] for m in reversed(messages) if m.get("role") == "user"), "")
            return {"role": "assistant", "content": "echo: %s" % text}
        item = self.script.pop(0)
        if callable(item):
            item = item(messages, tools)
        if isinstance(item, BaseException):
            raise item
        return dict(item, role="assistant")


def normalize_reply(reply, tid, rnd):
    """The model's message -> (assistant message to keep, its tool calls). Raises BrainError on shapes we cannot use."""
    if not isinstance(reply, dict):
        raise BrainError("the model's message is not a JSON object")
    content = reply.get("content")
    if isinstance(content, list):                         # content parts: keep the text ones
        content = "".join(p["text"] for p in content if isinstance(p, dict) and isinstance(p.get("text"), str))
    elif content is not None and not isinstance(content, str):
        content = json.dumps(content, ensure_ascii=False)
    if not content and isinstance(reply.get("refusal"), str):
        content = reply["refusal"]
    raw_calls = reply.get("tool_calls")
    calls = []
    if raw_calls not in (None, []):
        if not isinstance(raw_calls, list):
            raise BrainError("the model's tool_calls is not a list")
        for i, c in enumerate(raw_calls):
            fn = c.get("function") if isinstance(c, dict) else None
            if not isinstance(fn, dict) or not isinstance(fn.get("name"), str) or not fn["name"]:
                raise BrainError("the model's tool_calls[%d] has no function name" % i)
            args = fn.get("arguments")
            if args is None:
                args = "{}"
            elif not isinstance(args, str):                # some endpoints send an object, not a JSON string
                args = json.dumps(args, ensure_ascii=False)
            cid = c.get("id") if isinstance(c.get("id"), str) and c.get("id") else "call_%d_%d_%d" % (tid, rnd, i)
            calls.append({"id": cid, "type": "function", "function": {"name": fn["name"], "arguments": args}})
    if not calls and not (content and content.strip()):
        raise BrainError("the model answered with neither text nor tool calls")
    msg = {"role": "assistant", "content": content if content else None}
    if calls:
        msg["tool_calls"] = calls
    return msg, calls


# ---------------------------------------------------------------- write-only named pipes

class FifoIn:
    """A named pipe in the agent's directory that callers write lines into. The agent holds it open O_RDWR,
    so writers never block while it runs and a writer closing never gives the agent an EOF."""

    def __init__(self, agent, name, on_line):
        self.agent, self.name, self.on_line = agent, name, on_line
        self.fd = self.ino = self.flush_handle = None
        self.buf, self.skipping = bytearray(), False
        self.lines = 0
        self.reading = False

    def check(self):
        """Setup-time check: absent, or a named pipe (left by a crashed agent; reused, so blocked writers get through)."""
        try:
            st = os.stat(self.name, dir_fd=self.agent.dir_fd, follow_symlinks=False)
        except FileNotFoundError:
            return
        if not stat.S_ISFIFO(st.st_mode):
            raise SetupError("%s exists and is not a named pipe; not touching it. Move it away and start again."
                             % os.path.join(self.agent.dir, self.name))

    def open(self):
        dfd = self.agent.dir_fd
        try:
            os.mkfifo(self.name, 0o600, dir_fd=dfd)
        except FileExistsError:
            os.chmod(self.name, 0o600, dir_fd=dfd, follow_symlinks=True)   # checked above: a FIFO, not a link
            log("reusing named pipe %s left by an earlier run" % self.name)
        fd = os.open(self.name, os.O_RDWR | os.O_NONBLOCK | os.O_CLOEXEC | os.O_NOFOLLOW, dir_fd=dfd)
        st = os.fstat(fd)
        if not stat.S_ISFIFO(st.st_mode) or st.st_uid != os.getuid():
            os.close(fd)
            raise SetupError("%s is not a named pipe owned by this user; not using it" % self.name)
        os.fchmod(fd, FIFO_MODE)             # callers see write-only; the agent already holds it open
        self.fd, self.ino = fd, st.st_ino

    def start(self, loop):
        loop.add_reader(self.fd, self._readable)
        self.reading = True

    def _readable(self):
        try:
            data = os.read(self.fd, 65536)
        except (BlockingIOError, InterruptedError):
            return
        except OSError as e:
            self.agent.pipe_problem(self.name, "read failed: %s" % e)
            return
        if not data:
            return
        self.buf += data
        while True:
            i = self.buf.find(b"\n")
            if i < 0:
                break
            line = bytes(self.buf[:i])
            del self.buf[:i + 1]
            if self.skipping:                # the tail of an over-long line
                self.skipping = False
                continue
            if len(line) > MAX_LINE:
                self.agent.pipe_problem(self.name, "a line longer than %d bytes was dropped" % MAX_LINE)
                continue
            self._line(line)
        if self.skipping:                    # still inside an over-long line: nothing to keep
            self.buf.clear()
        elif len(self.buf) > MAX_LINE:
            self.buf.clear()
            self.skipping = True
            self.agent.pipe_problem(self.name, "a line longer than %d bytes was dropped" % MAX_LINE)
        if self.flush_handle:
            self.flush_handle.cancel()
            self.flush_handle = None
        if self.buf or self.skipping:        # e.g. printf 'x' > say.in: no newline ever comes
            self.flush_handle = asyncio.get_running_loop().call_later(FIFO_FLUSH_S, self._flush)

    def _flush(self):
        """Quiet for FIFO_FLUSH_S with a partial line: the partial line is a whole line; an over-long one has ended."""
        self.flush_handle = None
        line, skipping = bytes(self.buf), self.skipping
        self.buf.clear()
        self.skipping = False
        if line and not skipping:
            self._line(line)

    def _line(self, raw):
        text = raw.decode("utf-8", "replace").strip()
        if text:
            self.lines += 1
            self.on_line(text)

    def close(self, loop=None):
        """Stop reading and remove the pipe (only the inode we made or adopted)."""
        if self.flush_handle:
            self.flush_handle.cancel()
            self.flush_handle = None
        if self.fd is None:
            return
        if self.reading and loop is not None:
            try:
                loop.remove_reader(self.fd)
            except Exception:
                pass
        try:
            if os.stat(self.name, dir_fd=self.agent.dir_fd, follow_symlinks=False).st_ino == self.ino:
                os.unlink(self.name, dir_fd=self.agent.dir_fd)
        except OSError as e:
            if not isinstance(e, FileNotFoundError):
                log("could not remove %s: %s" % (self.name, e))
        try:
            os.close(self.fd)
        except OSError:
            pass
        self.fd = None


# ---------------------------------------------------------------- the agent

class Job:
    def __init__(self, tid, text, op, writer=None):
        self.id, self.text, self.op, self.writer = tid, text, op, writer
        self.done = asyncio.get_running_loop().create_future()


class Agent:
    def __init__(self, directory, brain, system=None, name=None, shell_timeout=60.0, output_cap=65536,
                 autosave=None, conn_idle=CONN_IDLE_S, save_dir=None, load=None, cwd=None, definition=None,
                 agent_dir=None, model=None, llm_url=None, make_brain=None, ask_user=None):
        """directory: the per-process directory; None = $XDG_RUNTIME_DIR/aos/proc/PID (removed on a clean stop).
        system, name, model, llm_url, autosave: command-line settings; definition: the --def settings (then no
        automatic load). Each setting: these > definition > the save read at start > environment > built-in.
        brain: a brain, or None to make one with make_brain(settings) once the settings are known.
        agent_dir: the work area's directory for this agent (None = CWD/.aos/agent). ask_user(question) -> bool:
        asked whether to use .aos/agents/NAME when another agent works here (None = refuse instead).
        save_dir: the default save directory (None = the agent_dir). load: None = read the default save
        directory's save if there is one (unless definition); False = start empty; a path = read that
        directory's save (it must have one).
        cwd: the work area, where the model's tools work; the process's current directory (only tests give
        another)."""
        self.cwd = os.path.abspath(cwd or os.getcwd())
        self.dir_arg = directory
        self.dir = os.path.abspath(directory) if directory is not None else None
        self.brain, self.make_brain, self.ask_user = brain, make_brain, ask_user
        self.cli = {"system": system, "name": name, "model": model, "llm_url": llm_url, "autosave": autosave}
        self.definition = definition
        self.cfg = None              # the settings in use: {name, system, model, llm_url, autosave}
        self.system = system or DEFAULT_SYSTEM
        self.agent_dir_arg = agent_dir
        self.agent_dir = self.agent_fd = self.running_fd = self.running_ino = self.base_fd = None
        self.published = {}          # link name -> target, for the links this agent made
        self.save_dir_arg = save_dir
        self.load_arg = False if load is None and definition is not None else load
        self.save_dir = None         # absolute path of the default save directory (set up in setup())
        self.last_save = None        # {"file", "at"} of the last successful save, to any directory
        self.rounds = None           # model calls the turn in progress has made so far
        self.shell_timeout, self.output_cap, self.conn_idle = shell_timeout, output_cap, conn_idle
        self.name = text_of(name or (definition or {}).get("name")
                            or (os.path.basename(self.dir) if self.dir else DEFAULT_NAME)).replace("\n", " ")
        self.records = []            # kept turns: {"turn", "at", "msg"} with msg in OpenAI shape
        self.cur = []                # records of the turn in progress
        self.queue = collections.deque()
        self.wake = None
        self.stage, self.tool, self.current, self.since = "idle", None, None, now()
        self.turns, self.next_id, self.spawned, self.failed_turns = 0, 1, 0, 0
        self.started_at = now()
        self.autosave = None
        self.autosave_handle = None
        self.dirty, self.saved_at, self.saves, self.autosaves, self.save_errors = False, None, 0, 0, 0
        self.save_failing = 0        # failed saves in a row; the autosave timer backs off while > 0
        self.pipe = {"refused": 0, "bad": 0, "last_problem": None}
        self.dir_fd = self.save_fd = self.sock = self.server = self.worker_task = self.loop = None
        self.dir_mode0 = None
        self.proc_touched = False    # the per-process directory was changed by this start (so undo that on failure)
        self.dir_read_only = None    # False when chmod did not take effect (some filesystems ignore it)
        self.fifos = [FifoIn(self, "say.in", self._say_line), FifoIn(self, "ctl.in", self._ctl_line)]
        self.sock_ino = None
        self.conns = {}              # handler task -> writer, for every open connection
        self.reading = set()         # writers whose request line has not arrived yet
        self.turn_task, self.abort_reason = None, None
        self.stopping = False
        self.shutdown_task = None
        self.stop_waiters = []       # writers of ctl stop requests, answered at the end of shutdown
        self.stop_result = None
        self.stop_answered = set()   # stop waiters already sent the final line
        self.stopped = None          # future, set when shutdown finished
        self.early = {}              # main() notes here a signal that came before serve() took over the signals

    # ---- setup (synchronous, before serving): the only time besides stopping that the directories change

    def setup(self):
        """Start: take the work area's agent directory (its marker `running`, locked), read the save the start-up
        rules choose, settle the settings and the brain, set up the per-process directory, then write the
        marker's content and the links proc and use. On any failure what was done so far is undone."""
        try:
            self._claim()
            self._open_save_dir()
            got = self._read_start_save()
            self._configure(got)
            self._setup_proc_dir()
            if got is not None:
                self._take(got[0], got[1])
                log("loaded %d turns (%d messages) from %s" % (self.turns, len(self.records), got[2]))
            self.autosave = self.cfg["autosave"]
            self._publish()
        except BaseException:
            self._undo_start()
            raise

    def _undo_start(self):
        self._unpublish()
        self._teardown_proc_dir(mode=self.dir_mode0 if self.dir_mode0 is not None else DIR_MODE)
        self._close_fds()

    def abandon(self):
        """Undo a finished setup without serving: remove the links, the marker, sock and pipes (the default
        per-process directory entirely; a --dir one is left 0500), unlock."""
        self._unpublish()
        self._teardown_proc_dir()
        self._close_fds()

    # -- the work area's agent directory: .aos/agent (or --agent-dir, or .aos/agents/NAME)

    def _claim(self):
        if self.agent_dir_arg is not None:
            who = self._lock_agent_dir(self.agent_dir_arg)
            if who:
                raise SetupError("%s is taken: %s is working there; stop it first, or give another --agent-dir"
                                 % (os.path.join(self.cwd, self.agent_dir_arg), who))
            return
        who = self._lock_agent_dir(AGENT_DIR)
        if not who:
            return
        alt = os.path.join(AGENTS_DIR, safe_name(self.name))
        here = "an agent is already working in %s: %s" % (self.cwd, who)
        if self.ask_user is None:
            raise SetupError("%s. To run another agent in this folder, start it with --agent-dir %s" % (here, alt))
        if not self.ask_user("agentd: %s.\nUse %s/ for this agent instead? [y/N] " % (here, alt)):
            raise SetupError("not started: %s" % here)
        who = self._lock_agent_dir(alt)
        if who:
            raise SetupError("%s is taken too: %s is working there" % (os.path.join(self.cwd, alt), who))

    def _lock_agent_dir(self, rel):
        """Make (0700 levels) and open the agent directory, lock its `running`. None when taken (then this agent
        owns it), else a description of the live agent that holds it."""
        path = os.path.normpath(os.path.join(self.cwd, rel))
        self._make_dirs(path)
        try:
            fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        except OSError as e:
            if os.path.islink(path):
                raise SetupError("%s is a symbolic link; agentd does not follow it (give the directory it points "
                                 "to with --agent-dir)" % path)
            raise SetupError("cannot open %s: %s" % (path, e.strerror or e))
        rfd = None
        try:
            st = os.fstat(fd)
            if st.st_uid != os.getuid():
                raise SetupError("%s is owned by uid %d, not by you; refusing to use it" % (path, st.st_uid))
            if st.st_mode & 0o022:
                raise SetupError("%s is writable by group or others (mode %o); refusing to use it"
                                 % (path, stat.S_IMODE(st.st_mode)))
            for _ in range(10):
                try:
                    rfd = os.open(RUNNING, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK,
                                  RUNNING_MODE, dir_fd=fd)
                except OSError as e:
                    raise SetupError("cannot open %s/%s: %s; not touching it" % (path, RUNNING, e.strerror or e))
                rst = os.fstat(rfd)
                if not stat.S_ISREG(rst.st_mode) or rst.st_uid != os.getuid():
                    raise SetupError("%s/%s is not a regular file of yours; not touching it" % (path, RUNNING))
                try:
                    fcntl.flock(rfd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    who = self._who(rfd)
                    os.close(rfd)
                    os.close(fd)
                    return who
                try:                                 # still the file of that name? (a stopping agent removes it)
                    same = os.path.samestat(rst, os.stat(RUNNING, dir_fd=fd, follow_symlinks=False))
                except FileNotFoundError:
                    same = False
                if same:
                    break
                os.close(rfd)
                rfd = None
            else:
                raise SetupError("%s/%s keeps changing; try again" % (path, RUNNING))
            for link in (PROC_LINK, USE_LINK):
                try:
                    if not stat.S_ISLNK(os.stat(link, dir_fd=fd, follow_symlinks=False).st_mode):
                        raise SetupError("%s/%s exists and is not a symbolic link; not touching it" % (path, link))
                except FileNotFoundError:
                    pass
            if rst.st_size:                          # nobody holds it: its agent is gone (killed)
                log("taking over %s: the agent that wrote %s is gone" % (path, RUNNING))
                os.ftruncate(rfd, 0)
        except BaseException:
            if rfd is not None:
                os.close(rfd)
            os.close(fd)
            raise
        self.agent_dir, self.agent_fd, self.running_fd, self.running_ino = path, fd, rfd, rst.st_ino
        return None

    @staticmethod
    def _who(fd):
        try:
            info = json.loads(os.pread(fd, 65536, 0).decode("utf-8"))
            return "%s (pid %s, since %s)" % (info["name"], info["pid"], info["started_at"])
        except (OSError, ValueError, KeyError, TypeError):
            return "an agent that is still starting (no details yet)"

    @staticmethod
    def _make_dirs(path):
        """mkdir -p; every level made here is owner-only (0700); levels that exist are left as they are."""
        missing, p = [], path
        while not os.path.lexists(p):
            missing.append(p)
            p = os.path.dirname(p)
        for m in reversed(missing):
            try:
                os.mkdir(m, AGENT_DIR_MODE)
            except FileExistsError:
                pass
            except OSError as e:
                raise SetupError("cannot make %s: %s" % (m, e.strerror or e))

    def _publish(self):
        """The marker's content and the links proc -> /proc/PID, use -> the per-process directory (replaced
        atomically, so links left by a killed agent are simply overwritten)."""
        info = {"name": self.name, "pid": os.getpid(), "proc_start": proc_start(), "proc_dir": self.dir,
                "started_at": self.started_at}
        os.ftruncate(self.running_fd, 0)
        os.pwrite(self.running_fd, jline(info), 0)
        for link, target in ((PROC_LINK, "/proc/%d" % os.getpid()), (USE_LINK, self.dir)):
            tmp = ".%s.new" % link
            try:
                os.unlink(tmp, dir_fd=self.agent_fd)
            except FileNotFoundError:
                pass
            os.symlink(target, tmp, dir_fd=self.agent_fd)
            os.replace(tmp, link, src_dir_fd=self.agent_fd, dst_dir_fd=self.agent_fd)
            self.published[link] = target

    def _unpublish(self):
        """Remove the links this agent made and its marker (only if they are still the ones it made). Never raises."""
        if self.agent_fd is None:
            return
        for link, target in list(self.published.items()):
            try:
                if os.readlink(link, dir_fd=self.agent_fd) == target:
                    os.unlink(link, dir_fd=self.agent_fd)
            except OSError:
                pass
        self.published = {}
        if self.running_ino is not None:
            try:
                if os.stat(RUNNING, dir_fd=self.agent_fd, follow_symlinks=False).st_ino == self.running_ino:
                    os.unlink(RUNNING, dir_fd=self.agent_fd)
            except OSError as e:
                if not isinstance(e, FileNotFoundError):
                    log("could not remove %s/%s: %s" % (self.agent_dir, RUNNING, e))
            self.running_ino = None

    # -- saves and settings at start

    def _open_save_dir(self):
        """The default save directory: the agent directory, or --save-dir (made if missing); kept open."""
        if self.save_dir_arg is None:
            self.save_dir, self.save_fd = self.agent_dir, os.dup(self.agent_fd)
            return
        try:
            self.save_dir = self._resolve(self.save_dir_arg)
            self.save_fd = open_save_dir(self.save_dir, self.save_dir, create=True)
        except SaveError as e:
            raise SetupError("--save-dir: %s" % e)

    def _read_start_save(self):
        """The save chosen by --load / --no-load / --def / the default save directory -> (read save, is it the
        default one, shown name), or None."""
        tmp = ".%s.tmp" % SAVE_NAME
        try:
            os.unlink(tmp, dir_fd=self.save_fd)         # a save that crashed half-way; the real file is intact
            log("removed half-written %s" % os.path.join(self.save_dir, tmp))
        except FileNotFoundError:
            pass
        if self.load_arg is False:
            if self.definition is None:
                log("not reading any save (--no-load)")
            elif os.path.lexists(os.path.join(self.save_dir, SAVE_NAME)):
                log("not reading %s: --def starts a new agent (a save replaces it)"
                    % os.path.join(self.save_dir, SAVE_NAME))
            return None
        try:
            fd, default, d, shown = self._open_target(self.load_arg, create=False)
        except SaveError as e:
            raise SetupError("--load: %s" % e)
        try:
            got = read_save(fd, os.path.join(d, SAVE_NAME))
        except FileNotFoundError:
            if self.load_arg is None:
                return None
            raise SetupError("--load: there is no save in %s (no %s)" % (d, SAVE_NAME))
        except SaveError as e:
            raise SetupError("%s; move it away to start empty, or start with --no-load (or --def)" % e)
        finally:
            if fd != self.save_fd:
                os.close(fd)
        return got, default, shown

    def _configure(self, got):
        """Each setting from the first place that gives it: command-line option, --def, the save read at start,
        environment variable, built-in default."""
        env = {"llm_url": os.environ.get("OPENAI_BASE_URL") or None, "model": os.environ.get("AOS_AGENT_MODEL") or None}
        builtin = {"name": os.path.basename(self.dir) if self.dir else DEFAULT_NAME, "system": DEFAULT_SYSTEM}
        layers = (("option", self.cli), ("--def", self.definition or {}), ("save", got[0]["def"] if got else {}),
                  ("environment", env), ("built-in", builtin))
        cfg, came = {}, {}
        for k in DEF_FIELDS:
            cfg[k], came[k] = next(((layer[k], where) for where, layer in layers if layer.get(k) is not None),
                                   (None, None))
        cfg["autosave"] = cfg["autosave"] or None        # 0 = off
        cfg["name"] = text_of(cfg["name"]).replace("\n", " ")    # bad bytes become U+FFFD
        self.cfg, self.name, self.system = cfg, cfg["name"], cfg["system"]
        log("settings: " + ", ".join("%s from %s" % (k, came[k]) for k in DEF_FIELDS if came[k]))
        if self.brain is None:
            self.brain = self.make_brain(cfg)

    # -- the per-process directory

    def _setup_proc_dir(self):
        if self.dir_arg is None:
            self._make_proc_dir()
            fresh, self.dir_mode0 = True, DIR_MODE
        else:
            fresh = self._open_fixed_dir()
        if self.save_dir_arg is not None and os.path.samestat(os.fstat(self.save_fd), os.fstat(self.dir_fd)):
            raise SetupError("--save-dir: %s cannot be the agent's directory itself (it is not writable)" % self.dir)
        self.proc_touched = True
        os.fchmod(self.dir_fd, DIR_OPEN_MODE)                       # writable only while setting up
        if fresh:                                                   # first thing: mark the directory as ours
            os.mkdir(".aos", DIR_OPEN_MODE, dir_fd=self.dir_fd)
            self._put_file(MARKER, MARKER_TEXT, DECL_MODE)
        self._setup_inside()
        os.fchmod(self.dir_fd, DIR_MODE)
        self.dir_read_only = not stat.S_IMODE(os.fstat(self.dir_fd).st_mode) & 0o222
        if not self.dir_read_only:
            log("warning: %s is still writable after chmod %o (the filesystem ignores chmod?); running anyway, "
                "but writing to say.in while the agent is down will make a plain file" % (self.dir, DIR_MODE))

    def _make_proc_dir(self):
        """$XDG_RUNTIME_DIR/aos/proc/PID (or the fallback), new and locked; stale ones are cleaned first. It is
        made as .PID.new and renamed once locked, so a PID-named directory is always locked while in use."""
        base, self.base_fd, note = runtime_base()
        if note:
            log("%s; the per-process directory goes under %s" % (note, base))
        clean_stale(self.base_fd, base)
        name = str(os.getpid())
        tmp = ".%s.new" % name
        try:
            os.mkdir(tmp, DIR_OPEN_MODE, dir_fd=self.base_fd)
            fd = os.open(tmp, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=self.base_fd)
        except OSError as e:
            raise SetupError("cannot make %s: %s" % (os.path.join(base, tmp), e.strerror or e))
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            os.rename(tmp, name, src_dir_fd=self.base_fd, dst_dir_fd=self.base_fd)
        except OSError as e:
            os.close(fd)
            try:
                os.rmdir(tmp, dir_fd=self.base_fd)
            except OSError:
                pass
            raise SetupError("cannot make %s: %s" % (os.path.join(base, name), e.strerror or e))
        self.dir, self.dir_fd = os.path.join(base, name), fd

    def _open_fixed_dir(self):
        """--dir: open (make if missing) and lock it. True when it is new or empty."""
        created = False
        try:
            os.mkdir(self.dir, DIR_OPEN_MODE)        # never follows a symlink: an existing link is EEXIST
            created = True
        except FileExistsError:
            pass
        except FileNotFoundError:
            os.makedirs(os.path.dirname(self.dir), exist_ok=True)
            os.mkdir(self.dir, DIR_OPEN_MODE)
            created = True
        try:
            fd = os.open(self.dir, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        except OSError as e:
            if os.path.islink(self.dir):
                raise SetupError("%s is a symbolic link; give the directory it points to (agentd does not follow "
                                 "a link as the last part of --dir)" % self.dir)
            if e.errno == errno.ENOTDIR:
                raise SetupError("%s exists and is not a directory; not touching it" % self.dir)
            raise
        problem = None
        st = os.fstat(fd)
        if st.st_uid != os.getuid():
            problem = "%s is owned by uid %d, not by you (uid %d); refusing to use it" % (self.dir, st.st_uid,
                                                                                           os.getuid())
        elif st.st_mode & 0o022:
            problem = ("%s is writable by group or others (mode %o); refusing to use it. Fix with chmod go-w."
                       % (self.dir, stat.S_IMODE(st.st_mode)))
        else:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)   # held for the process lifetime; no lock file
            except BlockingIOError:
                self.dir_fd = fd
                problem = "%s is owned by a running agent%s; stop it first with %s/ctl stop" % (
                    self.dir, self._owner_hint(), self.dir)
        if problem is None:
            try:
                fresh = not os.listdir(fd)
                if not fresh and not self._has_marker(fd):
                    problem = ("%s is not empty and was not set up by agentd (no %s in it); not touching it. "
                               "Give a new or empty directory." % (self.dir, MARKER))
            except OSError as e:
                problem = "cannot list %s: %s" % (self.dir, e.strerror or e)
        if problem:
            os.close(fd)
            self.dir_fd = None
            raise SetupError(problem)
        self.dir_fd = fd
        self.dir_mode0 = DIR_MODE if created else stat.S_IMODE(st.st_mode)
        return fresh

    def _teardown_proc_dir(self, loop=None, mode=DIR_MODE):
        """Remove sock and pipes; the default per-process directory is removed entirely, a --dir one is left
        with mode (only if this agent changed it). Never raises."""
        if self.dir_fd is None or not (self.proc_touched or self.dir_arg is None):
            return
        try:
            os.fchmod(self.dir_fd, DIR_OPEN_MODE)
        except OSError as e:
            log("cannot make %s writable to clean up: %s" % (self.dir, e))
        self._remove_runtime_files(loop)
        if self.dir_arg is not None:
            try:
                os.fchmod(self.dir_fd, mode)
            except OSError:
                pass
            return
        name = os.path.basename(self.dir)
        try:
            if os.path.samestat(os.stat(name, dir_fd=self.base_fd, follow_symlinks=False), os.fstat(self.dir_fd)):
                remove_tree(self.base_fd, name)
        except OSError as e:
            log("could not remove %s: %s" % (self.dir, os_error(e)))

    @staticmethod
    def _has_marker(dir_fd):
        """MARKER is a regular file inside a real .aos directory (no symlinks followed)."""
        try:
            fd = os.open(".aos", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=dir_fd)
        except OSError:
            return False
        try:
            st = os.stat(os.path.basename(MARKER), dir_fd=fd, follow_symlinks=False)
            return stat.S_ISREG(st.st_mode)
        except OSError:
            return False
        finally:
            os.close(fd)

    def _setup_inside(self):
        dfd = self.dir_fd
        try:
            st = os.stat("sock", dir_fd=dfd, follow_symlinks=False)
        except FileNotFoundError:
            st = None
        if st is not None:
            if not stat.S_ISSOCK(st.st_mode):
                raise SetupError("%s/sock exists and is not a socket; not touching it" % self.dir)
            os.unlink("sock", dir_fd=dfd)          # we hold the lock: it belongs to a dead agent
            log("removed stale socket %s/sock" % self.dir)
        for f in self.fifos:
            f.check()
        self._install_tools()
        self._install_decl()
        for f in self.fifos:
            f.open()
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        old_umask = os.umask(SOCK_UMASK)
        try:
            self._at_dir(lambda: s.bind("sock"))      # created owner-only (0600)
        except BaseException:
            s.close()
            raise
        finally:
            os.umask(old_umask)
        self.sock = s
        self.sock_ino = os.stat("sock", dir_fd=dfd, follow_symlinks=False).st_ino

    def _close_fds(self):
        for attr in ("save_fd", "dir_fd", "running_fd", "agent_fd", "base_fd"):
            fd = getattr(self, attr)
            if fd is not None:
                try:
                    os.close(fd)
                except OSError:
                    pass
                setattr(self, attr, None)

    def _owner_hint(self):
        try:
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            with s:
                s.settimeout(2)
                self._at_dir(lambda: s.connect("sock"))
                s.sendall(jline({"op": "ctl", "cmd": "state"}))
                return " (pid %s)" % json.loads(s.makefile("rb").readline()).get("pid")
        except (OSError, ValueError, AttributeError):
            return ""

    def _at_dir(self, fn):
        # bind/connect by a relative name inside the dir: unix socket paths are limited to 107 bytes
        old = os.open(".", os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC)
        try:
            os.fchdir(self.dir_fd)
            return fn()
        finally:
            os.fchdir(old)
            os.close(old)

    def _put_file(self, rel, data, mode):
        """Put a file at rel (inside the dir) with this content and mode, only if it differs. Setup time only."""
        dfd = self.dir_fd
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

    def _install_tools(self):
        with open(TOOL_TEMPLATE, "rb") as f:
            template = f.read()
        exe = sys.executable
        if exe and os.path.isabs(exe) and not any(c.isspace() for c in exe):
            # -I: the tool never imports from the agent's directory and ignores PYTHON* variables
            template = template.replace(b"#!/usr/bin/env python3\n", b"#!%s -I\n" % exe.encode(), 1)
        for name in TOOL_NAMES:
            data = template.replace(b'TOOL = "say"', b'TOOL = "%s"' % name.encode(), 1)
            data = data.replace(b"# say - tool", b"# %s - tool" % name.encode(), 1)
            data = data.replace(b"MAX_LINE = 1048576", b"MAX_LINE = %d" % MAX_LINE, 1)
            self._put_file(name, data, TOOL_MODE)

    def _install_decl(self):
        dfd = self.dir_fd
        for d in DECL_DIRS:
            try:
                st = os.stat(d, dir_fd=dfd, follow_symlinks=False)
            except FileNotFoundError:
                os.mkdir(d, DIR_OPEN_MODE, dir_fd=dfd)
                continue
            if not stat.S_ISDIR(st.st_mode):
                raise SetupError("%s/%s exists and is not a directory; not touching it" % (self.dir, d))
            if stat.S_IMODE(st.st_mode) != DIR_OPEN_MODE:
                os.chmod(d, DIR_OPEN_MODE, dir_fd=dfd)
        self._put_file(MARKER, MARKER_TEXT, DECL_MODE)
        self._put_file(".aos/decl/aos/name", (self.name + "\n").encode(), DECL_MODE)
        self._put_file(".aos/decl/aos/description",
                       DESCRIPTION.format(name=self.name).encode(), DECL_MODE)
        self._put_file(".aos/decl/aos/util/suffix/in", SUFFIX_IN.encode(), DECL_MODE)
        self._put_file(".aos/decl/aos/util/suffix/out", SUFFIX_OUT.encode(), DECL_MODE)
        for d in reversed(DECL_DIRS):
            os.chmod(d, DIR_MODE, dir_fd=dfd)

    def _resolve(self, path):
        """A directory given to save, load, --save-dir or --load: relative ones are taken from the agent's cwd."""
        if not isinstance(path, str) or not path or "\0" in path:
            raise SaveError("a directory name must be a non-empty string without NUL characters")
        return path if os.path.isabs(path) else os.path.join(self.cwd, path)

    def _shown(self, directory, default):
        """The save file's name in replies: the agent directory's one relative to the work area, others absolute."""
        f = os.path.join(directory, SAVE_NAME)
        if default and self.save_dir_arg is None and os.path.commonpath([f, self.cwd]) == self.cwd:
            return os.path.relpath(f, self.cwd)
        return f

    def _open_target(self, path, create):
        """(fd, is the default save directory, absolute directory, shown file name) for save/load DIR.
        path None = the default save directory. The caller closes fd unless it is the default one."""
        if path is None:
            return self.save_fd, True, self.save_dir, self._shown(self.save_dir, True)
        d = self._resolve(path)
        fd = open_save_dir(d, d, create=create)
        if os.path.samestat(os.fstat(fd), os.fstat(self.save_fd)):    # another name for the default one
            os.close(fd)
            return self.save_fd, True, self.save_dir, self._shown(self.save_dir, True)
        return fd, False, d, self._shown(d, False)

    def _take(self, got, default):
        """Put a read save in place of the conversation in memory."""
        self.records, self.turns = got["records"], got["turns"]
        self.next_id = max(self.next_id, got["next_id"])
        self.autosave = got["autosave"]
        if default:
            self.dirty, self.saved_at = False, got["saved_at"]
        else:
            self.dirty = True                            # not in the default save directory yet

    def load(self, path=None):
        """ctl load [DIR]: replace the conversation with a saved one. Only between turns with nothing queued."""
        if self.current is not None or self.queue:
            return {"ok": False, "status": "busy", "error": "Busy",
                    "msg": "a turn is running or messages are queued (current %s, queued %d); load only when idle "
                           "(wait, or ctl cancel)" % (self.current.id if self.current else None, len(self.queue))}
        fd = None
        try:
            fd, default, d, shown = self._open_target(path, create=False)
            got = read_save(fd, os.path.join(d, SAVE_NAME))
        except FileNotFoundError:
            return {"ok": False, "status": "load_failed", "error": "LoadFailed",
                    "msg": "there is no save in %s (no %s); nothing changed" % (d, SAVE_NAME)}
        except (SaveError, OSError) as e:
            return {"ok": False, "status": "load_failed", "error": "LoadFailed",
                    "msg": "%s; nothing changed" % (e if isinstance(e, SaveError) else os_error(e))}
        finally:
            if fd is not None and fd != self.save_fd:
                os.close(fd)
        replaced, discarded = self.turns, self.dirty
        self._cancel_autosave()
        self.save_failing = 0
        self._take(got, default)
        self._arm_autosave()
        log("loaded %d turns (%d messages) from %s; %d turns replaced" % (self.turns, len(self.records), shown,
                                                                         replaced))
        return {"ok": True, "status": "loaded", "file": shown, "turns": self.turns, "messages": len(self.records),
                "replaced_turns": replaced, "discarded_unsaved": discarded, "autosave": self.autosave,
                "dirty": self.dirty,
                "text": "loaded %d turns from %s; replaced the %d turns that were in memory%s; autosave %s%s"
                        % (self.turns, shown, replaced, " (unsaved ones discarded)" if discarded else "",
                           "every %g s" % self.autosave if self.autosave else "off",
                           "" if default else "; not in the default save directory yet (dirty)")}

    # ---- saving

    def save(self, path=None):
        """Write saved.jsonl into the default save directory (path None) or into path: temp file, fsync, rename,
        fsync the directory. A crash leaves the old file intact. Only a save to the default one clears dirty."""
        fd, default, d, shown = self._open_target(path, create=True)
        try:
            tmp = ".%s.tmp" % SAVE_NAME
            head = {"aos_agent_save": SAVE_FORMAT, "saved_at": now(), "next_id": self.next_id, "turns": self.turns,
                    "def": {"name": self.name, "system": self.system, "model": self.cfg["model"],
                            "llm_url": self.cfg["llm_url"], "autosave": self.autosave}}   # never the API key
            data = b"".join(jline(r) for r in [head] + self.records)
            try:
                os.unlink(tmp, dir_fd=fd)
            except FileNotFoundError:
                pass
            wfd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=fd)
            try:
                view = memoryview(data)
                while view:
                    view = view[os.write(wfd, view):]
                os.fsync(wfd)
                os.fchmod(wfd, SAVE_MODE)
            finally:
                os.close(wfd)
            os.rename(tmp, SAVE_NAME, src_dir_fd=fd, dst_dir_fd=fd)
            os.fsync(fd)
        finally:
            if fd != self.save_fd:
                os.close(fd)
        self.saves += 1
        self.last_save = {"file": shown, "at": head["saved_at"]}
        if default:
            self.dirty, self.saved_at = False, head["saved_at"]
            self.save_failing = 0
            self._cancel_autosave()
        return {"ok": True, "status": "saved", "file": shown, "turns": self.turns, "bytes": len(data),
                "dirty": self.dirty,
                "text": "saved %d turns to %s (%d bytes)%s" % (self.turns, shown, len(data), "" if default else
                                                               "; a copy: the default save directory is unchanged")}

    def _try_save(self, why, path=None):
        try:
            return self.save(path)
        except Exception as e:
            self.save_errors += 1
            if path is None:                             # the default save directory: autosave backs off
                self.save_failing += 1
                self._arm_autosave()                     # still dirty: try again later, waiting longer each time
            msg = os_error(e) if isinstance(e, OSError) else str(e)
            log("%s failed: %s%s" % (why, msg, "; next autosave try in %g s" % self._autosave_delay()
                                     if path is None and self.autosave_handle is not None else ""))
            return {"ok": False, "status": "save_failed", "error": "SaveFailed", "msg": msg}

    def _mark_dirty(self):
        self.dirty = True
        self._arm_autosave()

    def _autosave_delay(self):
        """The autosave period; after failed saves it doubles each time, up to AUTOSAVE_BACKOFF_MAX_S."""
        if not self.save_failing:
            return self.autosave
        return max(self.autosave, min(self.autosave * 2 ** min(self.save_failing, 30), AUTOSAVE_BACKOFF_MAX_S))

    def _arm_autosave(self):
        # One timer, only while autosave is on and there is something unsaved; idle and clean = no timer at all.
        if self.autosave and self.dirty and self.autosave_handle is None and not self.stopping and self.loop:
            self.autosave_handle = self.loop.call_later(self._autosave_delay(), self._autosave_fire)

    def _cancel_autosave(self):
        if self.autosave_handle is not None:
            self.autosave_handle.cancel()
            self.autosave_handle = None

    def _autosave_fire(self):
        self.autosave_handle = None
        if self.dirty and self._try_save("autosave").get("ok"):
            self.autosaves += 1

    def set_autosave(self, secs):
        self._cancel_autosave()
        self.autosave = secs
        self._arm_autosave()
        return {"ok": True, "status": "ok", "autosave": secs,
                "text": "autosave every %g s (only when there is something new)" % secs if secs else "autosave off"}

    # ---- serving

    async def serve(self):
        self.loop = loop = asyncio.get_running_loop()
        self.wake, self.stopped = asyncio.Event(), loop.create_future()
        for f in self.fifos:
            f.start(loop)
        self.server = await asyncio.start_unix_server(self._handle, sock=self.sock, limit=MAX_LINE, backlog=511)
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            try:
                loop.add_signal_handler(sig, self._on_signal, sig)
            except (ValueError, RuntimeError):        # not the main thread (in-process tests)
                pass
        self.worker_task = asyncio.ensure_future(self._worker())
        self._arm_autosave()
        if self.early.get("signal"):                 # came between setup and here
            self.begin_stop(self.early["signal"])
        log("serving %s/sock (pid %d, cwd %s, agent dir %s, save dir %s, autosave %s)"
            % (self.dir, os.getpid(), self.cwd, self.agent_dir, self.save_dir, self.autosave or "off"))
        await self.stopped

    def _on_signal(self, sig):
        name = signal.Signals(sig).name
        if self.shutdown_task is not None:
            log("%s while stopping; already on the way out" % name)
            return
        self.begin_stop(name)

    def begin_stop(self, reason):
        if self.shutdown_task is None:
            self.shutdown_task = asyncio.ensure_future(self._shutdown(reason))
        return self.shutdown_task

    async def _send(self, writer, obj, timeout=STEP_S * 4):
        try:
            writer.write(jline(obj))
            await asyncio.wait_for(writer.drain(), timeout)
        except (ConnectionError, RuntimeError, TimeoutError, OSError):
            pass

    def _event(self, job, obj):
        if job.writer is not None:
            asyncio.ensure_future(self._send(job.writer, dict(obj, id=job.id)))

    async def _handle(self, reader, writer):
        task = asyncio.current_task()
        self.conns[task] = writer
        self.reading.add(writer)
        try:
            await self._handle_one(reader, writer)
        except Exception as e:                        # never let one connection's trouble go further
            log("connection handler: %r" % e)
        finally:
            self.conns.pop(task, None)
            self.reading.discard(writer)
            try:
                writer.close()
            except Exception:
                pass

    async def _handle_one(self, reader, writer):
        def bad(msg):
            return self._send(writer, {"ok": False, "status": "error", "error": "BadRequest", "msg": msg})
        try:
            line = await asyncio.wait_for(reader.readline(), self.conn_idle)
            self.reading.discard(writer)
        except TimeoutError:
            return await bad("no request line within %g s; closing" % self.conn_idle)
        except (ValueError, asyncio.LimitOverrunError):
            return await bad("request line longer than %d bytes" % MAX_LINE)
        except ConnectionError:
            return
        if not line.strip():
            return await bad("empty request; send one JSON line like {\"op\": \"ctl\", \"cmd\": \"state\"}")
        try:
            req = json.loads(line)
        except (ValueError, RecursionError) as e:
            return await bad("request is not JSON: %s" % short(e, 120))
        if not isinstance(req, dict) or req.get("op") not in ("say", "ask", "ctl"):
            return await bad("request must be a JSON object with \"op\": one of say, ask, ctl")
        op = req["op"]
        if op == "ctl":
            try:
                word, arg = parse_ctl(req.get("cmd"))
            except ValueError as e:
                return await bad(str(e))
            return await self._ctl(word, arg, writer)
        if self.stopping:
            return await self._send(writer, self._stopping_reply())
        text = req.get("text")
        if not isinstance(text, str) or not text.strip():
            return await bad("\"text\" must be a non-empty string")
        job, position = self._enqueue(clean_str(text), op, writer if op == "ask" else None)
        if op == "say":
            return await self._send(writer, {"ok": True, "status": "queued", "id": job.id, "position": position})
        await self._send(writer, {"event": "queued", "id": job.id, "position": position})
        await self._send(writer, await job.done)

    def _stopping_reply(self):
        return {"ok": False, "status": "stopping", "error": "Stopping", "msg": "the agent is shutting down"}

    def _enqueue(self, text, op, writer=None):
        job = Job(self.next_id, text, op, writer)
        self.next_id += 1
        self.queue.append(job)
        self.wake.set()
        return job, len(self.queue) - 1 + (self.current is not None)

    async def _ctl(self, word, arg, writer):
        if word == "state":
            return await self._send(writer, self.snapshot())
        if word == "dump":
            records = list(self.records)
            try:
                for r in records:
                    writer.write(jline({"dump": r}))
                    if writer.transport.get_write_buffer_size() > 1 << 20:
                        await asyncio.wait_for(writer.drain(), STEP_S * 4)
            except (ConnectionError, RuntimeError, TimeoutError, OSError):
                return
            return await self._send(writer, {"ok": True, "status": "done", "lines": len(records)})
        if word == "stop":
            if self.stop_result is not None:              # shutdown already finished: answer at once
                return await self._send(writer, self.stop_result, timeout=2)
            self.stop_waiters.append(writer)
            task = self.begin_stop("ctl stop")
            await asyncio.wait({task}, timeout=STEP_S * 6)  # the reply is sent by _shutdown
            if writer not in self.stop_answered and self.stop_result is not None:   # came in too late for it
                await self._send(writer, self.stop_result, timeout=2)
            return
        if self.stopping:
            return await self._send(writer, self._stopping_reply())
        if word == "save":
            return await self._send(writer, self._try_save("save", arg))
        if word == "load":
            return await self._send(writer, self.load(arg))
        if word == "cancel":
            return await self._send(writer, await self.cancel_turn())
        return await self._send(writer, self.set_autosave(arg))

    async def cancel_turn(self):
        job = self.current
        if job is None or self.turn_task is None or self.turn_task.done():
            return {"ok": True, "status": "idle", "cancelled": None, "text": "no turn in progress; nothing cancelled"}
        self.abort_reason = "cancelled"
        self.turn_task.cancel()
        try:
            res = await asyncio.wait_for(asyncio.shield(job.done), STEP_S)
        except TimeoutError:
            return {"ok": True, "status": "cancelling", "cancelled": job.id,
                    "text": "turn %d is being cancelled" % job.id}
        return {"ok": True, "status": "cancelled", "cancelled": job.id, "turn_status": res.get("status"),
                "text": "cancelled turn %d" % job.id if res.get("status") == "cancelled"
                else "turn %d ended (%s) before the cancel took effect" % (job.id, res.get("status"))}

    # ---- named pipe lines

    def pipe_problem(self, name, msg):
        self.pipe["bad"] += 1
        self.pipe["last_problem"] = "%s %s: %s" % (now(), name, msg)
        log("%s: %s" % (name, msg))

    def _say_line(self, text):
        if self.stopping:
            return self.pipe_problem("say.in", "dropped a message: the agent is shutting down")
        self._enqueue(text, "say")

    def _ctl_line(self, text):
        try:
            word, arg = parse_ctl(text)
        except ValueError as e:
            return self.pipe_problem("ctl.in", "%r: %s" % (text[:200], e))
        if word in CTL_NEEDS_REPLY:
            self.pipe["refused"] += 1
            self.pipe["last_problem"] = "%s ctl.in: refused %r: a named pipe cannot carry a reply; use ctl %s" % (
                now(), word, word)
            log("ctl.in: refused %r (needs a reply)" % word)
            return
        if self.stopping:
            return
        if word == "stop":
            self.begin_stop("ctl.in stop")
        elif word == "save":
            self._try_save("save from ctl.in", arg)
        elif word == "load":
            res = self.load(arg)
            if not res["ok"]:
                self.pipe_problem("ctl.in", "load: %s" % res["msg"])
        elif word == "cancel":
            asyncio.ensure_future(self.cancel_turn())
        else:
            self.set_autosave(arg)

    def snapshot(self):
        return {"ok": True, "status": "ok", "name": self.name, "pid": os.getpid(), "stage": self.stage,
                "tool": self.tool, "current": self.current.id if self.current else None, "since": self.since,
                "queue": len(self.queue), "waiting": sum(1 for j in self._jobs() if j.writer is not None),
                "rounds": self.rounds, "turns": self.turns, "failed_turns": self.failed_turns,
                "messages": len(self.records), "cwd": self.cwd, "agent_dir": self.agent_dir, "proc_dir": self.dir,
                "save_dir": self.save_dir,
                "last_save": self.last_save,
                "next_id": self.next_id, "spawned": self.spawned + getattr(self.brain, "spawned", 0),
                "started_at": self.started_at, "autosave": self.autosave, "dirty": self.dirty,
                "saved_at": self.saved_at, "saves": self.saves, "autosaves": self.autosaves,
                "save_errors": self.save_errors, "dir_read_only": self.dir_read_only,
                "pipes": {"say.in": self.fifos[0].lines, "ctl.in": self.fifos[1].lines, **self.pipe},
                "brain": self.brain.describe() if hasattr(self.brain, "describe") else None}

    def _jobs(self):
        return ([self.current] if self.current else []) + list(self.queue)

    def _set_stage(self, stage, tool=None):
        self.stage, self.tool, self.since = stage, tool, now()

    async def _worker(self):
        while not self.stopping:
            if not self.queue:
                self.wake.clear()
                await self.wake.wait()
                continue
            job = self.current = self.queue.popleft()
            self.abort_reason = None
            self.rounds = 0
            self._event(job, {"event": "started"})
            self._record(job.id, {"role": "user", "content": job.text})
            self.turn_task = asyncio.ensure_future(self._turn(job))
            result = None
            try:
                answer = await self.turn_task
                result = {"ok": True, "status": "done", "id": job.id, "answer": answer}
                self._keep_turn()
            except asyncio.CancelledError:
                me = asyncio.current_task()
                status = self.abort_reason or "stopped"
                result = self._fail(job, status, "the turn was %s before it finished" % status)
                if me.cancelling():                   # the worker itself is being cancelled: pass it on
                    self.turn_task.cancel()
                    raise
            except TurnFailed as e:
                result = self._fail(job, e.status, str(e))
            except Exception as e:                    # a bug: fail this turn, keep serving
                result = self._fail(job, "internal_error", "%s: %s" % (type(e).__name__, e))
            finally:
                self.cur, self.current, self.turn_task, self.rounds = [], None, None, None
                self._set_stage("idle")
                if result is not None and not job.done.done():
                    job.done.set_result(result)

    def _fail(self, job, status, msg):
        log("turn %d %s: %s" % (job.id, status, msg))
        self.failed_turns += 1
        self._keep_turn(note="[agentd] Turn %d ended without an answer: %s: %s. The messages above in this turn "
                             "are what happened before that."
                             % (job.id, status, short(msg, 300)))
        return {"ok": False, "status": status, "error": "TurnFailed", "id": job.id, "msg": msg}

    def _keep_turn(self, note=None):
        """Move the turn in progress into the conversation. A failed turn keeps what it did: tool calls that got
        no result get one saying so (the endpoint requires it), then a note says why the turn ended."""
        if not self.cur:
            return
        tid = self.cur[0]["turn"]
        if note is not None:
            # Tool results are recorded in call order right after their assistant message, so the calls after
            # the first `answered` ones got none (matched by position: two calls may carry the same id).
            i = next((i for i in range(len(self.cur) - 1, -1, -1) if self.cur[i]["msg"].get("role") == "assistant"),
                     None)
            if i is not None:
                answered = sum(1 for r in self.cur[i + 1:] if r["msg"].get("role") == "tool")
                for c in (self.cur[i]["msg"].get("tool_calls") or [])[answered:]:
                    self._record(tid, {"role": "tool", "tool_call_id": c["id"],
                                       "content": "error: no result: the turn ended before this call "
                                                  "finished (it may have started)"})
            self._record(tid, {"role": "assistant", "content": note})
        self.records.extend(self.cur)
        self.cur = []
        self.turns += 1
        self._mark_dirty()

    def _record(self, tid, msg):
        self.cur.append({"turn": tid, "at": now(), "msg": msg})

    async def _turn(self, job):
        """Ask the model, run the tools it asks for, again, until it answers without tools. No limit on the
        number of rounds: a turn that never ends is stopped with ctl cancel (or ctl stop)."""
        rnd = 0
        while True:
            self.rounds = rnd + 1
            self._set_stage("thinking")
            messages = [{"role": "system", "content": self.system}] + [r["msg"] for r in self.records + self.cur]
            try:
                msg, calls = normalize_reply(clean(await self.brain(messages, TOOL_DEFS)), job.id, rnd)
            except BrainError as e:
                raise TurnFailed("brain_error", str(e))
            self._record(job.id, msg)
            if not calls:
                return msg["content"]
            for call in calls:
                name = call["function"]["name"]
                self._set_stage("tool", name)
                self._event(job, {"event": "tool", "name": name})
                result = await self._run_tool(name, call["function"]["arguments"])
                self._record(job.id, {"role": "tool", "tool_call_id": call["id"], "content": clean_str(result)})
            rnd += 1

    # ---- model tools; results are strings, errors start with "error: "

    async def _run_tool(self, name, raw):
        if isinstance(raw, str) and not raw.strip():
            raw = "{}"
        try:
            args = json.loads(raw) if isinstance(raw, str) else raw
        except (ValueError, RecursionError):
            return "error: arguments are not JSON"
        if not isinstance(args, dict):
            return "error: arguments must be a JSON object"
        args = clean(args)
        try:
            if name == "shell":
                return await self._shell(args)
            if name in ("read", "write", "edit"):
                return getattr(self, "_" + name)(args)
            return "error: no such tool %r (have shell, read, write, edit)" % name
        except KeyError as e:
            return "error: %s needs the argument %s" % (name, e)
        except TypeError as e:
            return "error: bad arguments for %s: %s" % (name, e)
        except UnicodeDecodeError:
            return "error: %s: the file is not UTF-8 text; edit only works on UTF-8 files (use write or shell)" \
                % args.get("path")
        except OSError as e:
            return "error: %s: %s" % (e.filename or name, e.strerror or e)
        except Exception as e:                        # whatever it is, the model hears about it; the turn goes on
            return "error: %s failed: %s: %s" % (name, type(e).__name__, e)

    def _path(self, args):
        p = args["path"]
        if not isinstance(p, str) or not p:
            raise TypeError("path must be a non-empty string")
        return os.path.join(self.cwd, p)

    def _open_regular(self, path, flags, mode=0o644):
        fd = os.open(path, flags | os.O_NONBLOCK | os.O_CLOEXEC, mode)   # a FIFO must not block the agent
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            os.close(fd)
            raise OSError(errno.EINVAL, "not a regular file", path)
        os.set_blocking(fd, True)
        return fd

    def _read_bytes(self, path, cap):
        with os.fdopen(self._open_regular(path, os.O_RDONLY), "rb") as f:
            return f.read(cap + 1)

    def _read(self, args):
        data = self._read_bytes(self._path(args), self.output_cap)
        text = data[:self.output_cap].decode("utf-8", "replace")
        return text + ("\n[truncated at %d bytes]" % self.output_cap if len(data) > self.output_cap else "")

    def _write_text(self, path, text):
        data = text.encode("utf-8", "surrogatepass")
        with os.fdopen(self._open_regular(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC), "wb") as f:
            f.write(data)
        return len(data)

    def _write(self, args):
        if not isinstance(args["content"], str):
            raise TypeError("content must be a string")
        return "wrote %d bytes to %s" % (self._write_text(self._path(args), args["content"]), args["path"])

    def _edit(self, args):
        path, old, new = self._path(args), args["old_string"], args["new_string"]
        if not isinstance(old, str) or not isinstance(new, str) or not old:
            raise TypeError("old_string must be a non-empty string and new_string a string")
        data = self._read_bytes(path, 16 << 20)
        if len(data) > 16 << 20:
            return "error: %s is larger than 16 MiB" % args["path"]
        text = data.decode("utf-8")
        n = text.count(old)
        if n != 1:
            return "error: old_string found %d times in %s (must be exactly once)" % (n, args["path"])
        self._write_text(path, text.replace(old, new, 1))
        return "edited %s" % args["path"]

    def _shell_timeout(self, t):
        """timeout_s from the model: a number or a numeric string; NaN, <= 0 or absent -> the default; at most
        --shell-timeout. Anything else raises TypeError (the model gets an error result)."""
        if t is None:
            return self.shell_timeout
        if isinstance(t, str):
            try:
                t = float(t.strip())
            except ValueError:
                raise TypeError("timeout_s must be a number of seconds, got %r" % short(t, 40))
        elif isinstance(t, bool) or not isinstance(t, (int, float)):
            raise TypeError("timeout_s must be a number of seconds, got %s" % type(t).__name__)
        if not (math.isfinite(t) and t > 0):
            return self.shell_timeout
        return min(float(t), self.shell_timeout)

    async def _shell(self, args):
        """Run the command under shellguard.py (a child subreaper in its own session). The guard reports the
        command's exit code on a status pipe; when the command's shell has exited (plus SHELL_GRACE_S for output
        still held by what it left behind), on timeout, on cancel or stop, the agent sends the guard SIGTERM and
        the guard kills every descendant and reports how many it killed and how many it could not."""
        cmd = args["command"]
        if not isinstance(cmd, str) or not cmd.strip():
            raise TypeError("command must be a non-empty string")
        if "\0" in cmd:
            raise TypeError("command contains a NUL character")
        timeout = self._shell_timeout(args.get("timeout_s"))
        loop = asyncio.get_running_loop()
        status_r, status_w = os.pipe()               # the guard's fd 3: "exit CODE", then "done KILLED ALIVE G"
        try:
            p = subprocess.Popen([sys.executable, "-I", "-S", GUARD, cmd], cwd=self.cwd,
                                 stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 start_new_session=True, close_fds=True, pass_fds=(3,),
                                 preexec_fn=die_with_parent(signal.SIGTERM, fd3=status_w))
        except BaseException:
            os.close(status_r)
            raise
        finally:
            os.close(status_w)
        self.spawned += 1
        fds = [p.stdout.fileno(), p.stderr.fileno()]
        bufs, cut, open_fds = [bytearray(), bytearray()], [False, False], set(fds)
        exited, eof, closed = loop.create_future(), loop.create_future(), loop.create_future()
        status = bytearray()

        def take(i):
            fd = fds[i]
            while True:
                try:
                    chunk = os.read(fd, 65536)
                except (BlockingIOError, InterruptedError):
                    return
                except OSError:
                    chunk = b""
                if not chunk:
                    loop.remove_reader(fd)
                    open_fds.discard(fd)
                    if not open_fds and not eof.done():
                        eof.set_result(None)
                    return
                room = self.output_cap - len(bufs[i])
                bufs[i] += chunk[:max(room, 0)]
                cut[i] = cut[i] or len(chunk) > room
                if len(chunk) < 65536:
                    return

        def on_status():
            try:
                chunk = os.read(status_r, 256)
            except (BlockingIOError, InterruptedError):
                return
            except OSError:
                chunk = b""
            status.extend(chunk[:4096 - len(status)])
            if (not chunk or b"exit " in status) and not exited.done():
                exited.set_result(None)
            if not chunk:                             # the guard is gone
                loop.remove_reader(status_r)
                if not closed.done():
                    closed.set_result(None)

        for i, fd in enumerate(fds):
            os.set_blocking(fd, False)
            loop.add_reader(fd, take, i)
        os.set_blocking(status_r, False)
        loop.add_reader(status_r, on_status)
        timed_out = False
        try:
            done, _ = await asyncio.wait({exited}, timeout=timeout)
            timed_out = not done
            if not timed_out and not eof.done():      # what the command left behind may still hold the pipes
                await asyncio.wait({eof}, timeout=SHELL_GRACE_S)
        finally:
            # Always end with the guard's clean-up. It stays alive until here, so an agent killed by SIGKILL at
            # any moment still takes everything the command started with it (the guard gets SIGTERM then).
            try:
                os.kill(p.pid, signal.SIGTERM)
            except OSError:
                pass
            try:
                if not closed.done():
                    await asyncio.wait({closed}, timeout=GUARD_WAIT_S)
            except asyncio.CancelledError:            # cancelled again while waiting: do not wait any more
                self._shell_hard_end(p, fds, open_fds, status_r, take, loop)
                raise
            self._shell_hard_end(p, fds, open_fds, status_r, take, loop)
        words = {}
        for line in status.decode("ascii", "replace").splitlines():
            parts = line.split()
            if parts:
                words[parts[0]] = parts[1:]
        code = None
        if "exit" in words and not timed_out:
            try:
                code = int(words["exit"][0])
            except (ValueError, IndexError):
                pass
        try:
            killed, alive, guarded = (int(x) for x in words["done"][:3])
        except (KeyError, ValueError):
            killed = alive = guarded = None
        if killed is None:                            # no clean-up by the guard: at least its process group
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except OSError:
                pass
        out = {"exit_code": code,
               "stdout": bufs[0].decode("utf-8", "replace"), "stderr": bufs[1].decode("utf-8", "replace")}
        if killed is None:
            out["warning"] = ("the tool's process guard ended without cleaning up (did the command kill it?); "
                              "processes the command started may still be running")
            if timed_out:
                out["timed_out"] = "no result within %g s; the command may still be running" % timeout
        else:
            if timed_out:
                out["timed_out"] = ("killed after %g s" % timeout if not alive else
                                    "stopped after %g s; see not_killed" % timeout)
            elif "exit" not in words:                 # the guard got a signal before the shell exited
                out["killed"] = ("the command did not finish: the tool's process guard got a signal (from the "
                                 "command itself?) and killed %d process(es)" % killed)
            elif killed:
                out["background"] = ("%d process(es) the command left running were killed when its shell exited"
                                     % killed)
            if alive:
                out["not_killed"] = ("%d process(es) the command started could not be killed and may still be "
                                     "running" % alive)
            if not guarded:
                out["warning"] = ("the process guard could not become a subreaper; processes the command started "
                                  "in the background may still be running")
        if cut[0] or cut[1]:
            out["truncated"] = "output cut at %d bytes per stream" % self.output_cap
        return json.dumps(out, ensure_ascii=False)

    def _shell_hard_end(self, p, fds, open_fds, status_r, take, loop):
        """Collect what is left in the pipes, close them, reap the guard. If the guard has not reported by now,
        kill it and its process group (best effort; its adopted processes may then escape)."""
        if p.poll() is None:
            try:
                p.wait(timeout=0.5)                   # after its report the guard exits at once
            except subprocess.TimeoutExpired:
                log("shell guard %d did not finish its clean-up; killing it" % p.pid)
                for kill in (lambda: os.killpg(p.pid, signal.SIGKILL), lambda: os.kill(p.pid, signal.SIGKILL)):
                    try:
                        kill()
                    except OSError:
                        pass
                try:
                    p.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    pass
        for i, fd in enumerate(fds):
            if fd in open_fds:
                take(i)                               # what is already in the pipe
                try:
                    loop.remove_reader(fd)
                except Exception:
                    pass
        for f in (p.stdout, p.stderr):
            try:
                f.close()
            except OSError:
                pass
        try:
            loop.remove_reader(status_r)
        except Exception:
            pass
        try:
            os.close(status_r)
        except OSError:
            pass

    # ---- shutdown: always completes; every wait is bounded

    def _remove_runtime_files(self, loop):
        """Remove sock and the pipes (only the inodes we made). Never raises."""
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
        if self.sock_ino is not None and self.dir_fd is not None:
            try:
                if os.stat("sock", dir_fd=self.dir_fd, follow_symlinks=False).st_ino == self.sock_ino:
                    os.unlink("sock", dir_fd=self.dir_fd)
            except OSError as e:
                if not isinstance(e, FileNotFoundError):
                    log("could not remove sock: %s" % e)
        for f in self.fifos:
            try:
                f.close(loop)
            except Exception as e:
                log("closing %s: %r" % (f.name, e))

    async def _shutdown(self, reason):
        self.stopping = True
        dropped, saved = [], False
        try:
            log("shutting down (%s)" % reason)
            try:
                self.server.close()
            except Exception as e:
                log("closing the server: %r" % e)
            self._teardown_proc_dir(self.loop)       # the default per-process directory goes entirely
            while self.queue:
                job = self.queue.popleft()
                dropped.append(job.id)
                if not job.done.done():
                    job.done.set_result({"ok": False, "status": "stopped", "error": "Stopped", "id": job.id,
                                         "msg": "the agent stopped before this message's turn began"})
            if self.turn_task is not None and not self.turn_task.done():
                self.abort_reason = "stopped"
                self.turn_task.cancel()
            self.wake.set()
            if self.worker_task is not None:
                await asyncio.wait({self.worker_task}, timeout=STEP_S)
                if not self.worker_task.done():
                    log("the current turn did not end in %g s; cancelling harder" % STEP_S)
                    self.worker_task.cancel()
                    await asyncio.wait({self.worker_task}, timeout=STEP_S)
            self._cancel_autosave()
            if self.autosave and self.dirty:          # autosave on: do not lose the last period on a clean stop
                saved = bool(self._try_save("final autosave").get("ok"))
                self._cancel_autosave()
            for w in list(self.reading):              # connected but never sent a request
                try:
                    w.close()
                except Exception:
                    pass
            others = [t for t, w in self.conns.items() if w not in self.stop_waiters
                      and t is not asyncio.current_task()]
            if others:                                # waiting asks write their "stopped" line and close
                await asyncio.wait(others, timeout=2)
            for t, w in list(self.conns.items()):
                if w not in self.stop_waiters:
                    try:
                        w.close()
                    except Exception:
                        pass
        except BaseException as e:
            log("shutdown step failed: %r; finishing anyway" % e)
        finally:
            self._unpublish()                         # running, proc, use; before ctl stop gets its answer
            self.stop_result = {"ok": True, "status": "stopped", "dropped": dropped, "saved": saved}
            try:
                for w in self.stop_waiters:              # also the ones added while this loop runs
                    if w not in self.stop_answered:
                        self.stop_answered.add(w)
                        await self._send(w, self.stop_result, timeout=2)
            except BaseException:
                pass
            self._close_fds()                         # releases the locks
            if not self.stopped.done():
                self.stopped.set_result(None)


def take_api_key():
    """Read OPENAI_API_KEY once and remove it from this process's environment, so no child (the shell tool's
    commands) inherits it. Its bytes in the environment block the kernel shows as /proc/PID/environ are overwritten
    with '*' first (that block is not changed by unsetenv)."""
    key = os.environ.get("OPENAI_API_KEY")
    if key is None:
        return None
    try:
        env = ctypes.POINTER(ctypes.c_void_p).in_dll(_libc, "environ")
        prefix = b"OPENAI_API_KEY="
        i = 0
        while env[i]:
            entry = ctypes.string_at(env[i])
            if entry.startswith(prefix):
                ctypes.memset(env[i] + len(prefix), ord("*"), len(entry) - len(prefix))
            i += 1
    except (ValueError, AttributeError, OSError):
        pass
    os.environ.pop("OPENAI_API_KEY", None)
    return key or None


def brain_maker(a, key):
    """make_brain(settings) for Agent: the brain once the settings (address, model) are known."""
    def make(cfg):
        if a.brain == "echo":
            return FakeBrain()
        url, model = cfg["llm_url"], cfg["model"]
        missing = []
        if not url:
            missing.append("the model's address (give --llm-url URL or set OPENAI_BASE_URL, e.g. "
                           "http://localhost:4000/v1)")
        if not model:
            missing.append("the model's name (give --model NAME or set AOS_AGENT_MODEL)")
        if missing:
            raise SetupError("missing " + " and ".join(missing) + " (or put them in a --def file, or start where "
                             "a save has them); or use --brain echo to try it without a model")
        try:
            return HttpBrain(url, model, key, a.llm_timeout)
        except ValueError as e:
            raise SetupError(str(e))
    return make


def ask_terminal(question):
    """Ask on the terminal (stderr, stdin); True for y or yes."""
    sys.stderr.write(question)
    sys.stderr.flush()
    return sys.stdin.readline().strip().lower() in ("y", "yes")


def autosave_arg(s):
    if s == "off":
        return 0
    try:
        return parse_ctl("autosave " + s)[1]
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e))


def positive(s):
    try:
        v = float(s)
    except ValueError:
        v = -1
    if not (v > 0 and math.isfinite(v)):
        raise argparse.ArgumentTypeError("needs a number of seconds > 0")
    return v


class Interrupted(BaseException):
    pass


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run a resident agent working in the current directory (its work "
                                             "area; the model's tools work there). Its per-process directory holds "
                                             "the tools say/ask/ctl/history.out/state.out, the socket sock and the "
                                             "write-only pipes say.in and ctl.in; the work area's .aos/agent/ holds "
                                             "running, proc -> /proc/PID, use -> the per-process directory, and the "
                                             "save. Start: neither --def nor --load = read .aos/agent's save if "
                                             "there is one; --def = a new agent; --load = that save. Writes "
                                             "nothing to disk while working unless asked (ctl save, autosave). "
                                             "Runs in the foreground. Needs Python >= 3.11 on Linux.",
                                 epilog="Environment: OPENAI_BASE_URL, OPENAI_API_KEY, AOS_AGENT_MODEL (options win); "
                                        "the key is removed from the environment at start, so commands run by the "
                                        "shell tool do not get it. Proxy variables (HTTP_PROXY, HTTPS_PROXY, "
                                        "NO_PROXY, ...) are not used. For https, OpenSSL honours SSL_CERT_FILE "
                                        "and SSL_CERT_DIR.")
    ap.add_argument("--dir", help="a fixed per-process directory instead of $XDG_RUNTIME_DIR/aos/proc/PID: new or "
                                  "empty the first time (then it gets a marker, .aos/agentd); not a symlink; "
                                  "owner-only; kept (read-only) after a stop")
    ap.add_argument("--def", dest="definition", metavar="PATH",
                    help="the definition: a JSON file (keys system or system_file, model, llm_url, name, autosave; "
                         "all optional), or a directory whose " + DEF_DECL + " names that file; starts a new "
                         "agent unless --load is given too")
    ap.add_argument("--agent-dir", metavar="DIR", help="the work area's directory for this agent (default .aos/agent; "
                                                       "e.g. .aos/agents/NAME for a second agent in the same folder)")
    ap.add_argument("--name", help="the agent's name (default: from --def or the save, else --dir's base name, else "
                                   "agent)")
    ap.add_argument("--brain", choices=("http", "echo"), default="http",
                    help="http = an OpenAI-compatible endpoint; echo = in-process fake that echoes (for trying it)")
    ap.add_argument("--llm-url", help="base URL of the endpoint; POSTs to URL/chat/completions, or to URL itself "
                                      "if it ends in /chat/completions (default: $OPENAI_BASE_URL; no built-in "
                                      "default)")
    ap.add_argument("--model", help="model name (default: $AOS_AGENT_MODEL; no built-in default)")
    ap.add_argument("--llm-timeout", type=positive, default=300.0,
                    help="seconds one model call may take in total (default 300)")
    ap.add_argument("--system", metavar="FILE", help="file with the system prompt")
    ap.add_argument("--autosave", type=autosave_arg, metavar="SECONDS|off",
                    help="save every SECONDS (>= %g) when there is something new (default: from --def or the "
                         "save file, else off)" % AUTOSAVE_MIN_S)
    ap.add_argument("--save-dir", metavar="DIR", help="the default save directory: autosave, ctl save/load without "
                                                      "DIR and the read at start use it; made (owner only) if "
                                                      "missing; a relative DIR is taken from the current directory "
                                                      "(default: the agent directory, .aos/agent)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--load", metavar="DIR", help="at start, read the save in DIR (it must have one) instead of the "
                                                 "default save directory's")
    g.add_argument("--no-load", action="store_true", help="start with an empty conversation even if there is a save")
    ap.add_argument("--shell-timeout", type=positive, default=60, help="seconds a shell command may run (default 60)")
    ap.add_argument("--output-cap", type=int, default=65536, help="bytes kept per tool output stream (default 65536)")
    a = ap.parse_args(argv)
    if sys.version_info < (3, 11):
        sys.stderr.write("agentd: error: needs Python 3.11 or newer (this is %d.%d)\n" % sys.version_info[:2])
        return 1
    # Until serve() takes over the signals: during setup a signal aborts it (setup cleans up after itself);
    # between setup and serving it is remembered and serve() starts the shutdown at once.
    phase = {"setup": True, "signal": None}

    def early(sig, frame):
        if phase["signal"] is None:
            phase["signal"] = signal.Signals(sig).name
            if phase["setup"]:
                raise Interrupted(phase["signal"])
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, early)
    agent = None
    try:
        key = take_api_key()                     # also with --brain echo: the shell tool never sees it
        system = None
        if a.system:
            with open(a.system, encoding="utf-8") as f:
                system = f.read()
        definition = read_definition(a.definition, os.getcwd()) if a.definition else None
        agent = Agent(a.dir, None, system, a.name, a.shell_timeout, a.output_cap, a.autosave,
                      save_dir=a.save_dir, load=False if a.no_load else a.load, definition=definition,
                      agent_dir=a.agent_dir, model=a.model, llm_url=a.llm_url, make_brain=brain_maker(a, key),
                      ask_user=ask_terminal if os.isatty(0) and os.isatty(2) else None)
        agent.early = phase
        agent.setup()
        phase["setup"] = False
    except (SetupError, OSError, UnicodeError, Interrupted) as e:
        if agent is not None and agent.running_fd is not None:   # the signal came just after setup finished
            agent.abandon()
        try:
            if isinstance(e, Interrupted):
                sys.stderr.write("agentd: stopped by %s while starting; nothing left running\n" % e)
            else:
                sys.stderr.write("agentd: error: %s\n" % e)
        except Exception:
            pass
        return 1
    asyncio.run(agent.serve())
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):   # stopped already; a late signal changes nothing
        signal.signal(sig, signal.SIG_IGN)
    log("stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
