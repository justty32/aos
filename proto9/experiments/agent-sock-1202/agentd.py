#!/usr/bin/env python3
"""agentd.py - a minimal resident agent: one process, one directory, one unix socket, two write-only named pipes.
Everything lives in memory; nothing is written to disk unless asked (ctl save, or autosave)."""
import argparse
import asyncio
import ctypes
import datetime
import errno
import fcntl
import json
import os
import signal
import socket
import stat
import sys
import collections

HERE = os.path.dirname(os.path.realpath(__file__))
TOOL_TEMPLATE = os.path.join(HERE, "bobtool.py")
TOOL_NAMES = ("say", "ask", "ctl", "history.out", "state.out")
FIFO_NAMES = ("say.in", "ctl.in")
SAVE_NAME = "saved.jsonl"
SAVE_FORMAT = 1
CTL_WORDS = ("save", "dump", "state", "stop", "autosave")
CTL_NEEDS_REPLY = ("dump", "state")     # refused on ctl.in: a named pipe gives no reply
MAX_LINE = 1 << 20                      # longest request line accepted on the socket or a named pipe
FIFO_FLUSH_S = 1.0                      # a pipe line without "\n" is taken as a whole line after this quiet time
PR_SET_PDEATHSIG = 1
DEFAULT_SYSTEM = ("You are a helpful agent. You can run shell commands and read, write and edit files "
                  "with the tools given. Answer briefly.")
DESCRIPTION = """\
{name}: a resident agent. Everything named here is in this directory (the one holding .aos/); tools work from any cwd.
Nothing is written to disk unless you ask: the conversation lives in memory only.
If the agent dies before a save, the whole conversation is gone.

Tools (run them yourself; exit 0 ok, 1 the agent said no, 2 usage, 3 not running, 4 connection lost):
  say TEXT       deliver a message; prints its id once accepted
  ask TEXT       deliver a message, wait, print the agent's final answer
  ctl CMD        CMD is one of:
                   save              write {save} now (read back when the agent starts again)
                   dump              print the conversation as JSONL on stdout; writes nothing
                   autosave SECONDS  save every SECONDS, but only when there is something new
                   autosave off      stop saving by itself
                   state             print one JSON line: stage, queue, turns, autosave, dirty, pipe counters
                   stop              shut down (aborts the current turn; saves first only if autosave is on)
  history.out    same as ctl dump; e.g. bob/history.out >> history.jsonl
  state.out      same as ctl state
  TEXT may also come on stdin.

Write-only delivery targets (named pipes; no reply; one line = one item):
  say.in         echo "hello" > say.in     each line is one message, like say
  ctl.in         echo save > ctl.in        each line is one ctl command; dump and state are refused here
                                           (no reply possible); refusals are counted in ctl state
  If the agent is not running, a writer either blocks (pipe left by a crash) or creates a plain file
  (pipe removed on a clean stop). Check with ctl state first when it matters.

Delivery target with replies: sock (unix stream socket, owner only). One connection = one request.
  Send one JSON line: {{"op": "say"|"ask", "text": "..."}} or {{"op": "ctl", "cmd": "save"}}.
  Every reply line is a JSON object: "event" = progress, "dump" = one conversation line,
  the last line has "ok" and "status"; then the agent closes the connection.
  Example: printf '{{"op":"ctl","cmd":"state"}}\\n' | nc -U sock

Saved file (exists only after a save): {save}. First line: settings {{"aos_agent_save": 1, "next_id", "autosave", ...}};
then one line per message {{"turn", "at", "msg"}} (msg is an OpenAI-shaped chat message), completed turns only.
ctl dump prints the same message lines without the settings line.
"""

TOOL_DEFS = [
    {"type": "function", "function": {
        "name": "shell", "description": "Run a shell command (/bin/sh -c) in the workspace. Returns exit code, stdout, stderr.",
        "parameters": {"type": "object", "properties": {
            "command": {"type": "string"}, "timeout_s": {"type": "number"}}, "required": ["command"]}}},
    {"type": "function", "function": {
        "name": "read", "description": "Read a text file (path relative to the workspace).",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "write", "description": "Write a whole file (creates or replaces it).",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}}},
    {"type": "function", "function": {
        "name": "edit", "description": "Replace old_string with new_string in a file; old_string must occur exactly once.",
        "parameters": {"type": "object", "properties": {
            "path": {"type": "string"}, "old_string": {"type": "string"}, "new_string": {"type": "string"}},
            "required": ["path", "old_string", "new_string"]}}},
]

# The shell tool's command runs under this guard: when the guard gets SIGTERM (sent by the kernel when the agent
# dies, see die_with_parent) it kills its whole process group, so background children of the command die too.
SHELL_GUARD = 'trap "kill -KILL 0" TERM HUP; /bin/sh -c "$1" & wait $!'

_libc = ctypes.CDLL(None, use_errno=True)


def die_with_parent(sig):
    """preexec_fn: the child gets `sig` when the agent dies, even by SIGKILL (Linux PR_SET_PDEATHSIG)."""
    parent = os.getpid()

    def hook():
        _libc.prctl(PR_SET_PDEATHSIG, int(sig), 0, 0, 0)
        if os.getppid() != parent:           # the agent died between fork and prctl
            os._exit(1)
    return hook


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")


def log(msg):
    sys.stderr.write("agentd[%d]: %s\n" % (os.getpid(), msg))
    sys.stderr.flush()


def jline(obj):
    return (json.dumps(obj, ensure_ascii=False) + "\n").encode()


def parse_ctl(text):
    """'autosave 30' -> ('autosave', 30.0); 'autosave off' -> ('autosave', None); 'save' -> ('save', None)."""
    words = text.split() if isinstance(text, str) else []
    if not words or words[0] not in CTL_WORDS:
        raise ValueError("ctl command must be one of: save, dump, state, stop, autosave SECONDS|off")
    word, rest = words[0], words[1:]
    if word != "autosave":
        if rest:
            raise ValueError("ctl %s takes no argument" % word)
        return word, None
    if len(rest) != 1:
        raise ValueError("usage: autosave SECONDS|off")
    if rest[0] == "off":
        return word, None
    try:
        secs = float(rest[0])
    except ValueError:
        secs = -1
    if not secs > 0 or secs == float("inf"):
        raise ValueError("autosave needs a number of seconds > 0, or off")
    return word, secs


class SetupError(Exception):
    pass


class BrainError(Exception):
    pass


class TurnFailed(Exception):
    def __init__(self, status, msg):
        super().__init__(msg)
        self.status = status


# ---------------------------------------------------------------- brains: async callable(messages, tools) -> message

class AosLlmBrain:
    """Ask the llm kernel through `aos-llm ask` (body on stdin, assistant message on stdout), as a child process."""

    def __init__(self, aos_llm="aos-llm", kernel=None, endpoint=None):
        self.aos_llm, self.kernel, self.endpoint = aos_llm, kernel, endpoint
        self.spawned = 0

    async def __call__(self, messages, tools):
        body = {"request": {"messages": messages}}
        if tools:
            body["request"]["tools"] = tools
        if self.endpoint:
            body["endpoint"] = self.endpoint
        env = dict(os.environ)
        if self.kernel:
            env["AOS_LLM_KERNEL"] = self.kernel
        try:
            proc = await asyncio.create_subprocess_exec(
                self.aos_llm, "ask", stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE, env=env,
                preexec_fn=die_with_parent(signal.SIGTERM))    # SIGTERM: aos-llm withdraws its letter
        except OSError as e:
            raise BrainError("cannot start %s: %s" % (self.aos_llm, e.strerror))
        self.spawned += 1
        try:
            out, err = await proc.communicate(json.dumps(body, ensure_ascii=False).encode())
        except asyncio.CancelledError:
            proc.terminate()
            try:
                await asyncio.wait_for(proc.wait(), 5)
            except TimeoutError:
                proc.kill()
                await proc.wait()
            raise
        if proc.returncode != 0:
            lines = err.decode(errors="replace").strip().splitlines()
            raise BrainError(lines[-1] if lines else "aos-llm exited %d" % proc.returncode)
        try:
            msg = json.loads(out)
        except ValueError:
            msg = None
        if not isinstance(msg, dict):
            raise BrainError("aos-llm printed something that is not a JSON object")
        return msg


class FakeBrain:
    """In-process scripted brain for tests. Script items: a message dict, an Exception (raised), or
    callable(messages, tools) -> one of those. Script empty: echo the last user message."""

    def __init__(self, script=None, delay=0.0):
        self.script, self.delay, self.calls, self.spawned = list(script or []), delay, [], 0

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
        if isinstance(item, Exception):
            raise item
        return dict(item, role="assistant")


# ---------------------------------------------------------------- write-only named pipes

class FifoIn:
    """A named pipe in the agent's directory that callers write lines into. The agent holds it open O_RDWR,
    so writers never block while it runs and a writer closing never gives the agent an EOF."""

    def __init__(self, agent, name, on_line):
        self.agent, self.name, self.on_line = agent, name, on_line
        self.path = os.path.join(agent.dir, name)
        self.fd = self.ino = self.flush_handle = None
        self.buf, self.skipping = bytearray(), False
        self.lines = 0

    def check(self):
        """Setup-time check: absent, or a named pipe (left by a crashed agent; reused, so blocked writers get through)."""
        try:
            st = os.lstat(self.path)
        except FileNotFoundError:
            return
        if not stat.S_ISFIFO(st.st_mode):
            raise SetupError("%s exists and is not a named pipe (maybe someone wrote to it while the agent was "
                             "stopped); not touching it. Move it away and start again." % self.path)

    def open(self):
        if os.path.lexists(self.path):
            os.chmod(self.path, 0o600)
            log("reusing named pipe %s left by an earlier run" % self.path)
        else:
            os.mkfifo(self.path, 0o600)
        self.fd = os.open(self.path, os.O_RDWR | os.O_NONBLOCK | os.O_CLOEXEC)
        os.chmod(self.path, 0o200)           # callers see write-only; the agent already holds it open
        self.ino = os.fstat(self.fd).st_ino
        asyncio.get_running_loop().add_reader(self.fd, self._readable)

    def _readable(self):
        try:
            data = os.read(self.fd, 65536)
        except (BlockingIOError, InterruptedError):
            return
        self.buf += data
        while True:
            i = self.buf.find(b"\n")
            if i < 0:
                break
            line = bytes(self.buf[:i])
            del self.buf[:i + 1]
            if self.skipping:                # tail of an over-long line
                self.skipping = False
                continue
            if len(line) > MAX_LINE:
                self.agent.pipe_problem(self.name, "a line longer than %d bytes was dropped" % MAX_LINE)
                continue
            self._line(line)
        if len(self.buf) > MAX_LINE:
            self.buf.clear()
            self.skipping = True
            self.agent.pipe_problem(self.name, "a line longer than %d bytes was dropped" % MAX_LINE)
        if self.flush_handle:
            self.flush_handle.cancel()
            self.flush_handle = None
        if self.buf:                         # e.g. printf 'x' > say.in: no newline ever comes
            self.flush_handle = asyncio.get_running_loop().call_later(FIFO_FLUSH_S, self._flush)

    def _flush(self):
        self.flush_handle = None
        line, skipping = bytes(self.buf), self.skipping
        self.buf.clear()
        self.skipping = False
        if line and not skipping:
            self._line(line)

    def _line(self, raw):
        text = raw.decode(errors="replace").strip()
        if text:
            self.lines += 1
            self.on_line(text)

    def close(self):
        if self.flush_handle:
            self.flush_handle.cancel()
        if self.fd is None:
            return
        try:
            asyncio.get_running_loop().remove_reader(self.fd)
        except RuntimeError:
            pass
        try:
            if os.lstat(self.path).st_ino == self.ino:
                os.unlink(self.path)
        except FileNotFoundError:
            pass
        os.close(self.fd)
        self.fd = None


# ---------------------------------------------------------------- the agent

class Job:
    def __init__(self, tid, text, op, writer=None):
        self.id, self.text, self.op, self.writer = tid, text, op, writer
        self.done = asyncio.get_running_loop().create_future()


class Agent:
    def __init__(self, directory, brain, ws=None, system=DEFAULT_SYSTEM, name=None, max_rounds=8,
                 shell_timeout=60.0, output_cap=65536, autosave=None):
        self.dir = os.path.abspath(directory)
        self.brain, self.ws = brain, os.path.abspath(ws or os.getcwd())
        self.system, self.max_rounds = system, max_rounds
        self.shell_timeout, self.output_cap = shell_timeout, output_cap
        self.name = name or os.path.basename(self.dir)
        self.sock_path = os.path.join(self.dir, "sock")
        self.save_path = os.path.join(self.dir, SAVE_NAME)
        self.records = []            # completed turns: {"turn", "at", "msg"} with msg in OpenAI shape
        self.cur = []                # records of the turn in progress
        self.queue = collections.deque()
        self.wake = None
        self.stage, self.tool, self.current, self.since = "idle", None, None, now()
        self.turns, self.next_id, self.spawned = 0, 1, 0
        self.started_at = now()
        self.autosave_arg = autosave             # None = take it from the save file, else off; 0 = off
        self.autosave = None
        self.autosave_handle = None
        self.dirty, self.saved_at, self.saves, self.autosaves, self.save_errors = False, None, 0, 0, 0
        self.pipe = {"refused": 0, "bad": 0, "last_problem": None}
        self.dir_fd = self.server = self.worker_task = self.loop = None
        self.fifos = [FifoIn(self, "say.in", self._say_line), FifoIn(self, "ctl.in", self._ctl_line)]
        self.sock_ino = None
        self.conns = {}              # handler task -> writer, for every open connection
        self.reading = set()         # writers whose request line has not arrived yet
        self.stopping = False
        self.stopped = None          # future, set when shutdown finished

    # ---- setup (synchronous, before serving); after this, the directory is only written on save

    def setup(self):
        os.makedirs(self.dir, exist_ok=True)
        self.dir_fd = os.open(self.dir, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(self.dir_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)   # held for the process lifetime; no lock file
        except BlockingIOError:
            raise SetupError("%s is owned by a running agent%s; stop it first with %s/ctl stop"
                             % (self.dir, self._owner_hint(), self.dir))
        try:
            st = os.lstat(self.sock_path)
        except FileNotFoundError:
            st = None
        if st is not None:
            if not stat.S_ISSOCK(st.st_mode):
                raise SetupError("%s exists and is not a socket; not touching it" % self.sock_path)
            os.unlink(self.sock_path)
            log("removed stale socket %s" % self.sock_path)
        for f in self.fifos:
            f.check()
        self._load_save()
        if self.autosave_arg is not None:
            self.autosave = self.autosave_arg or None
        self._install_tools()
        self._install_decl()

    def _owner_hint(self):
        try:
            s = self._client_socket()
            s.settimeout(2)
            s.sendall(jline({"op": "ctl", "cmd": "state"}))
            return " (pid %s)" % json.loads(s.makefile("rb").readline()).get("pid")
        except (OSError, ValueError, AttributeError):
            return ""

    def _client_socket(self):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self._at_dir(lambda: s.connect("sock"))
        return s

    def _at_dir(self, fn):
        # bind/connect by a relative name inside the dir: unix socket paths are limited to 107 bytes
        old = os.open(".", os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fchdir(self.dir_fd)
            return fn()
        finally:
            os.fchdir(old)
            os.close(old)

    def _put_file(self, path, data, mode):
        try:
            with open(path, "rb") as f:
                if f.read() == data and stat.S_IMODE(os.fstat(f.fileno()).st_mode) == mode:
                    return
        except OSError:
            pass
        tmp = os.path.join(os.path.dirname(path), ".%s.new" % os.path.basename(path))
        with open(tmp, "wb") as f:
            f.write(data)
        os.chmod(tmp, mode)
        os.replace(tmp, path)

    def _install_tools(self):
        with open(TOOL_TEMPLATE, "rb") as f:
            template = f.read()
        for name in TOOL_NAMES:
            data = template.replace(b'TOOL = "say"', b'TOOL = "%s"' % name.encode(), 1)
            data = data.replace(b"# say - tool", b"# %s - tool" % name.encode(), 1)
            self._put_file(os.path.join(self.dir, name), data, 0o555)

    def _install_decl(self):
        d = os.path.join(self.dir, ".aos", "decl", "aos")
        os.makedirs(d, exist_ok=True)
        self._put_file(os.path.join(d, "name"), (self.name + "\n").encode(), 0o444)
        self._put_file(os.path.join(d, "description"),
                       DESCRIPTION.format(name=self.name, save=SAVE_NAME).encode(), 0o444)

    def _load_save(self):
        tmp = os.path.join(self.dir, ".%s.tmp" % SAVE_NAME)
        if os.path.lexists(tmp):                         # a save that crashed half-way; the real file is intact
            os.unlink(tmp)
            log("removed half-written %s" % tmp)
        try:
            f = open(self.save_path, encoding="utf-8")
        except FileNotFoundError:
            return
        records, head, ids = [], None, []
        with f:
            for n, line in enumerate(f, 1):
                try:
                    obj = json.loads(line)
                    if n == 1:
                        if obj.get("aos_agent_save") != SAVE_FORMAT:
                            raise ValueError("first line is not a save header of format %d" % SAVE_FORMAT)
                        head = obj
                        continue
                    tid = obj["turn"]
                    if not isinstance(tid, int) or not isinstance(obj.get("msg"), dict):
                        raise ValueError("not a {turn, at, msg} line")
                except (ValueError, KeyError, TypeError, AttributeError) as e:
                    raise SetupError("cannot read %s line %d (%s); move it away to start empty"
                                     % (self.save_path, n, e))
                records.append(obj)
                if not ids or ids[-1] != tid:
                    ids.append(tid)
        if head is None:
            raise SetupError("%s is empty; move it away to start empty" % self.save_path)
        self.records, self.turns = records, len(ids)
        nid = head.get("next_id")
        self.next_id = max(nid if isinstance(nid, int) else 1, max(ids, default=0) + 1)
        a = head.get("autosave")
        self.autosave = a if isinstance(a, (int, float)) and a > 0 else None
        self.saved_at = head.get("saved_at")
        log("loaded %d turns (%d messages) from %s" % (self.turns, len(records), self.save_path))

    # ---- saving

    def save(self):
        """Write the save file: temp file, fsync, rename, fsync the directory. A crash leaves the old file intact."""
        tmp = os.path.join(self.dir, ".%s.tmp" % SAVE_NAME)
        head = {"aos_agent_save": SAVE_FORMAT, "name": self.name, "saved_at": now(), "next_id": self.next_id,
                "turns": self.turns, "autosave": self.autosave}
        data = b"".join(jline(r) for r in [head] + self.records)
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
        try:
            view = memoryview(data)
            while view:
                view = view[os.write(fd, view):]
            os.fsync(fd)
            os.fchmod(fd, 0o444)                         # to look at
        finally:
            os.close(fd)
        os.rename(tmp, self.save_path)
        os.fsync(self.dir_fd)
        self.dirty, self.saved_at = False, head["saved_at"]
        self.saves += 1
        self._cancel_autosave()
        return {"ok": True, "status": "saved", "file": SAVE_NAME, "turns": self.turns, "bytes": len(data),
                "text": "saved %d turns to %s (%d bytes)" % (self.turns, SAVE_NAME, len(data))}

    def _try_save(self, why):
        try:
            return self.save()
        except OSError as e:
            self.save_errors += 1
            log("%s failed: %s" % (why, e))
            self._arm_autosave()                         # still dirty: try again after one period
            return {"ok": False, "status": "save_failed", "error": "SaveFailed", "msg": str(e)}

    def _mark_dirty(self):
        self.dirty = True
        self._arm_autosave()

    def _arm_autosave(self):
        # One timer, only while autosave is on and there is something unsaved; idle and clean = no timer at all.
        if self.autosave and self.dirty and self.autosave_handle is None and not self.stopping and self.loop:
            self.autosave_handle = self.loop.call_later(self.autosave, self._autosave_fire)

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
            f.open()
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        old_umask = os.umask(0o177)
        try:
            self._at_dir(lambda: s.bind("sock"))      # created owner-only (0600)
        finally:
            os.umask(old_umask)
        self.sock_ino = os.stat(self.sock_path).st_ino
        self.server = await asyncio.start_unix_server(self._handle, sock=s, limit=MAX_LINE)
        for sig in (signal.SIGTERM, signal.SIGINT):
            try:
                loop.add_signal_handler(sig, lambda: asyncio.ensure_future(self.shutdown("signal")))
            except (ValueError, RuntimeError):        # not the main thread (in-process tests)
                pass
        self.worker_task = asyncio.ensure_future(self._worker())
        log("serving %s (pid %d, workspace %s, autosave %s)"
            % (self.sock_path, os.getpid(), self.ws, self.autosave or "off"))
        await self.stopped

    async def _send(self, writer, obj):
        try:
            writer.write(jline(obj))
            await writer.drain()
        except (ConnectionError, RuntimeError):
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
        finally:
            self.conns.pop(task, None)
            self.reading.discard(writer)
            try:
                writer.close()
            except RuntimeError:
                pass

    async def _handle_one(self, reader, writer):
        def bad(msg):
            return self._send(writer, {"ok": False, "status": "error", "error": "BadRequest", "msg": msg})
        try:
            line = await reader.readline()
            self.reading.discard(writer)
        except (ValueError, asyncio.LimitOverrunError):
            return await bad("request line longer than %d bytes" % MAX_LINE)
        except ConnectionError:
            return
        if not line.strip():
            return await bad("empty request; send one JSON line like {\"op\": \"ctl\", \"cmd\": \"state\"}")
        try:
            req = json.loads(line)
        except ValueError as e:
            return await bad("request is not JSON: %s" % e)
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
        job, position = self._enqueue(text, op, writer if op == "ask" else None)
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
                        await writer.drain()
            except (ConnectionError, RuntimeError):
                return
            return await self._send(writer, {"ok": True, "status": "done", "lines": len(records)})
        if self.stopping:
            if word == "stop":
                return await self.shutdown("stop request", writer)
            return await self._send(writer, self._stopping_reply())
        if word == "stop":
            return await self.shutdown("stop request", writer)
        if word == "save":
            return await self._send(writer, self._try_save("save"))
        return await self._send(writer, self.set_autosave(arg))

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
            asyncio.ensure_future(self.shutdown("ctl.in stop"))
        elif word == "save":
            self._try_save("save from ctl.in")
        else:
            self.set_autosave(arg)

    def snapshot(self):
        return {"ok": True, "status": "ok", "name": self.name, "pid": os.getpid(), "stage": self.stage,
                "tool": self.tool, "current": self.current.id if self.current else None, "since": self.since,
                "queue": len(self.queue), "waiting": sum(1 for j in self._jobs() if j.writer is not None),
                "turns": self.turns, "messages": len(self.records), "next_id": self.next_id,
                "spawned": self.spawned + self.brain.spawned, "started_at": self.started_at,
                "autosave": self.autosave, "dirty": self.dirty, "saved_at": self.saved_at, "saves": self.saves,
                "autosaves": self.autosaves, "save_errors": self.save_errors,
                "pipes": {"say.in": self.fifos[0].lines, "ctl.in": self.fifos[1].lines, **self.pipe}}

    def _jobs(self):
        return ([self.current] if self.current else []) + list(self.queue)

    def _set_stage(self, stage, tool=None):
        self.stage, self.tool, self.since = stage, tool, now()

    async def _worker(self):
        while True:
            while not self.queue:
                self.wake.clear()
                await self.wake.wait()
            job = self.current = self.queue.popleft()
            try:
                answer = await self._turn(job)
                result = {"ok": True, "status": "done", "id": job.id, "answer": answer}
                self.records.extend(self.cur)
                self.turns += 1
                self._mark_dirty()
            except TurnFailed as e:
                result = {"ok": False, "status": e.status, "error": "TurnFailed", "id": job.id, "msg": str(e)}
                log("turn %d failed: %s" % (job.id, e))
            except Exception as e:                    # a bug or a broken model reply: fail this turn, keep serving
                result = {"ok": False, "status": "internal_error", "error": type(e).__name__, "id": job.id,
                          "msg": str(e)}
                log("turn %d crashed: %r" % (job.id, e))
            except asyncio.CancelledError:
                job.done.set_result({"ok": False, "status": "stopped", "error": "Stopped", "id": job.id,
                                     "msg": "the agent stopped before finishing this turn"})
                raise
            finally:
                self.cur, self.current = [], None
                self._set_stage("idle")
            job.done.set_result(result)

    def _record(self, tid, msg):
        self.cur.append({"turn": tid, "at": now(), "msg": msg})

    async def _turn(self, job):
        self._event(job, {"event": "started"})
        self._record(job.id, {"role": "user", "content": job.text})
        for _ in range(self.max_rounds):
            self._set_stage("thinking")
            messages = [{"role": "system", "content": self.system}] + [r["msg"] for r in self.records + self.cur]
            try:
                reply = await self.brain(messages, TOOL_DEFS)
            except BrainError as e:
                raise TurnFailed("brain_error", str(e))
            msg = {"role": "assistant", "content": reply.get("content")}
            calls = reply.get("tool_calls") or []
            if calls:
                msg["tool_calls"] = calls
            self._record(job.id, msg)
            if not calls:
                return msg["content"] or ""
            for call in calls:
                fn = (call or {}).get("function") or {}
                name = fn.get("name")
                self._set_stage("tool", name)
                self._event(job, {"event": "tool", "name": name})
                result = await self._run_tool(name, fn.get("arguments"))
                self._record(job.id, {"role": "tool", "tool_call_id": (call or {}).get("id"), "content": result})
        raise TurnFailed("round_cap", "model still asked for tools after %d rounds" % self.max_rounds)

    # ---- model tools; results are strings, errors start with "error: "

    async def _run_tool(self, name, raw):
        try:
            args = json.loads(raw) if isinstance(raw, str) else (raw or {})
        except ValueError:
            return "error: arguments are not JSON"
        if not isinstance(args, dict):
            return "error: arguments must be a JSON object"
        try:
            if name == "shell":
                return await self._shell(args)
            if name in ("read", "write", "edit"):
                return getattr(self, "_" + name)(args)
            return "error: no such tool %r (have shell, read, write, edit)" % name
        except (KeyError, TypeError) as e:
            return "error: bad arguments for %s: %s" % (name, e)
        except OSError as e:
            return "error: %s: %s" % (e.filename or name, e.strerror)

    def _path(self, args):
        p = args["path"]
        if not isinstance(p, str) or not p:
            raise TypeError("path must be a non-empty string")
        return os.path.join(self.ws, p)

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
        text = data[:self.output_cap].decode(errors="replace")
        return text + ("\n[truncated at %d bytes]" % self.output_cap if len(data) > self.output_cap else "")

    def _write_text(self, path, text):
        data = text.encode()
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
        text = data.decode()
        n = text.count(old)
        if n != 1:
            return "error: old_string found %d times in %s (must be exactly once)" % (n, args["path"])
        self._write_text(path, text.replace(old, new, 1))
        return "edited %s" % args["path"]

    async def _shell(self, args):
        cmd = args["command"]
        if not isinstance(cmd, str) or not cmd.strip():
            raise TypeError("command must be a non-empty string")
        timeout = args.get("timeout_s", self.shell_timeout)
        timeout = min(float(timeout), self.shell_timeout) if isinstance(timeout, (int, float)) else self.shell_timeout
        proc = await asyncio.create_subprocess_exec(
            "/bin/sh", "-c", SHELL_GUARD, "agentd-shell", cmd, cwd=self.ws, stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, start_new_session=True,
            preexec_fn=die_with_parent(signal.SIGTERM))
        self.spawned += 1
        bufs, cut = [bytearray(), bytearray()], [False, False]

        async def drain(stream, i):
            while chunk := await stream.read(65536):
                room = self.output_cap - len(bufs[i])
                bufs[i] += chunk[:max(room, 0)]
                cut[i] = cut[i] or len(chunk) > room

        timed_out = False
        try:
            await asyncio.wait_for(asyncio.gather(drain(proc.stdout, 0), drain(proc.stderr, 1), proc.wait()), timeout)
        except TimeoutError:
            timed_out = True
        finally:                                      # timeout or stop: kill the whole process group
            if proc.returncode is None or timed_out:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                await proc.wait()
        out = {"exit_code": None if timed_out else proc.returncode,
               "stdout": bufs[0].decode(errors="replace"), "stderr": bufs[1].decode(errors="replace")}
        if timed_out:
            out["timed_out"] = "killed after %g s" % timeout
        if cut[0] or cut[1]:
            out["truncated"] = "output cut at %d bytes per stream" % self.output_cap
        return json.dumps(out, ensure_ascii=False)

    # ---- shutdown

    async def shutdown(self, reason, requester=None):
        if self.stopping:
            if requester is not None:
                await self.stopped
                await self._send(requester, {"ok": True, "status": "stopped", "dropped": [], "saved": False})
            return
        self.stopping = True
        log("shutting down (%s)" % reason)
        self.server.close()
        try:
            if os.stat(self.sock_path).st_ino == self.sock_ino:
                os.unlink(self.sock_path)
        except FileNotFoundError:
            pass
        for f in self.fifos:
            f.close()
        dropped = []
        while self.queue:
            job = self.queue.popleft()
            dropped.append(job.id)
            job.done.set_result({"ok": False, "status": "stopped", "error": "Stopped", "id": job.id,
                                 "msg": "the agent stopped before this message's turn began"})
        self.worker_task.cancel()
        try:
            await self.worker_task
        except asyncio.CancelledError:
            pass
        self._cancel_autosave()
        saved = False
        if self.autosave and self.dirty:              # autosave on: do not lose the last period on a clean stop
            saved = bool(self._try_save("final autosave").get("ok"))
            self._cancel_autosave()
        for w in list(self.reading):                 # connected but never sent a request
            w.close()
        others = [t for t in self.conns if t is not asyncio.current_task()]
        if others:                                    # waiting asks write their "stopped" line and close
            await asyncio.wait(others, timeout=2)
        for t, w in list(self.conns.items()):
            if t is not asyncio.current_task():
                w.close()
        if requester is not None:
            await self._send(requester, {"ok": True, "status": "stopped", "dropped": dropped, "saved": saved})
        os.close(self.dir_fd)                         # releases the directory lock
        self.stopped.set_result(None)


def build_brain(a):
    if a.brain == "echo":
        return FakeBrain()
    kernel = a.kernel or os.environ.get("AOS_LLM_KERNEL")
    return AosLlmBrain(a.aos_llm, os.path.abspath(kernel) if kernel else None, a.endpoint)


def autosave_arg(s):
    if s == "off":
        return 0
    try:
        return parse_ctl("autosave " + s)[1]
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run a resident agent in DIR: tools say/ask/ctl/history.out/state.out, "
                                             "socket DIR/sock, write-only pipes DIR/say.in and DIR/ctl.in. Writes "
                                             "nothing to disk unless asked (ctl save, autosave). Runs in the "
                                             "foreground.")
    ap.add_argument("--dir", required=True, help="the agent's directory (created if missing)")
    ap.add_argument("--name", help="name written to DIR/.aos/decl/aos/name (default: DIR's base name)")
    ap.add_argument("--ws", help="workspace for the model's tools (default: current directory)")
    ap.add_argument("--brain", choices=("aos-llm", "echo"), default="aos-llm",
                    help="aos-llm = ask the llm kernel; echo = in-process fake that echoes (for trying it out)")
    ap.add_argument("--endpoint", help="llm kernel endpoint code (default: the kernel's default)")
    ap.add_argument("--aos-llm", default="aos-llm", help="path of aos-llm (default: found on PATH)")
    ap.add_argument("--kernel", help="llm kernel stack (default: $AOS_LLM_KERNEL)")
    ap.add_argument("--system", help="file with the system prompt")
    ap.add_argument("--autosave", type=autosave_arg, metavar="SECONDS|off",
                    help="save every SECONDS when there is something new (default: as in the save file, else off)")
    ap.add_argument("--max-rounds", type=int, default=8, help="model calls per turn at most (default 8)")
    ap.add_argument("--shell-timeout", type=float, default=60, help="seconds a shell command may run (default 60)")
    ap.add_argument("--output-cap", type=int, default=65536, help="bytes kept per tool output stream (default 65536)")
    a = ap.parse_args(argv)
    try:
        system = DEFAULT_SYSTEM
        if a.system:
            with open(a.system, encoding="utf-8") as f:
                system = f.read()
        agent = Agent(a.dir, build_brain(a), a.ws, system, a.name, a.max_rounds, a.shell_timeout, a.output_cap,
                      a.autosave)
        agent.setup()
    except (SetupError, OSError) as e:
        sys.stderr.write("agentd: error: %s\n" % e)
        return 1
    asyncio.run(agent.serve())
    log("stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
