#!/usr/bin/env python3
"""agentd.py - a minimal resident agent: one process, one directory, one unix socket; state in memory, history append-only."""
import argparse
import asyncio
import collections
import datetime
import errno
import fcntl
import json
import os
import signal
import socket
import stat
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
TOOL_TEMPLATE = os.path.join(HERE, "bobtool.py")
TOOL_NAMES = ("say", "ask", "state", "stop")
MAX_LINE = 1 << 20                      # longest request line accepted on the socket
DEFAULT_SYSTEM = ("You are a helpful agent. You can run shell commands and read, write and edit files "
                  "with the tools given. Answer briefly.")
DESCRIPTION = """\
{name}: a resident agent; talk to it with the tools in this directory (the one holding .aos/).
Tools (run them yourself, from any cwd; exit 0 ok, 1 the agent said no, 2 usage, 3 not running, 4 connection lost):
  say TEXT     deliver a message, return once accepted; prints the message id
  ask TEXT     deliver a message, wait for the agent's final answer, print it
  state        print one JSON line: stage (idle/thinking/tool), queue length, turns, since when
  stop         ask the agent to shut down (aborts the current turn)
  TEXT may also come on stdin.
Delivery target: sock (unix stream socket, owner only). One connection = one request.
  Send one JSON line: {{"op": "say"|"ask"|"state"|"stop", "text": "..."}}.
  Every reply line is a JSON object; lines with "event" are progress; the last line has "ok" and "status".
  Example: printf '{{"op":"state"}}\\n' | nc -U sock
To look at: history.jsonl, append-only, one line per message: {{"turn", "at", "msg"}} or {{"turn", "at", "event"}}.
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


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")


def log(msg):
    sys.stderr.write("agentd[%d]: %s\n" % (os.getpid(), msg))
    sys.stderr.flush()


def jline(obj):
    return (json.dumps(obj, ensure_ascii=False) + "\n").encode()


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
                stderr=asyncio.subprocess.PIPE, env=env)
        except OSError as e:
            raise BrainError("cannot start %s: %s" % (self.aos_llm, e.strerror))
        self.spawned += 1
        try:
            out, err = await proc.communicate(json.dumps(body, ensure_ascii=False).encode())
        except asyncio.CancelledError:
            proc.terminate()                     # aos-llm withdraws its letter on SIGTERM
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


# ---------------------------------------------------------------- the agent

class Job:
    def __init__(self, tid, text, op, writer=None):
        self.id, self.text, self.op, self.writer = tid, text, op, writer
        self.done = asyncio.get_running_loop().create_future()


class Agent:
    def __init__(self, directory, brain, ws=None, system=DEFAULT_SYSTEM, name=None, max_rounds=8,
                 shell_timeout=60.0, output_cap=65536):
        self.dir = os.path.abspath(directory)
        self.brain, self.ws = brain, os.path.abspath(ws or os.getcwd())
        self.system, self.max_rounds = system, max_rounds
        self.shell_timeout, self.output_cap = shell_timeout, output_cap
        self.name = name or os.path.basename(self.dir)
        self.sock_path = os.path.join(self.dir, "sock")
        self.hist_path = os.path.join(self.dir, "history.jsonl")
        self.done_msgs = []          # messages of completed turns, OpenAI shape
        self.cur_msgs = []           # messages of the turn in progress
        self.queue = collections.deque()
        self.wake = None
        self.stage, self.tool, self.current, self.since = "idle", None, None, now()
        self.turns, self.next_id, self.spawned = 0, 1, 0
        self.started_at = now()
        self.dir_fd = self.hist_fd = self.server = self.worker_task = None
        self.sock_ino = None
        self.conns = {}              # handler task -> writer, for every open connection
        self.reading = set()         # writers whose request line has not arrived yet
        self.stopping = False
        self.stopped = None          # future, set when shutdown finished

    # ---- setup (synchronous, before serving)

    def setup(self):
        os.makedirs(self.dir, exist_ok=True)
        self.dir_fd = os.open(self.dir, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(self.dir_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)   # held for the process lifetime; no lock file
        except BlockingIOError:
            raise SetupError("%s is owned by a running agent%s; stop it first with %s/stop"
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
        self._install_tools()
        self._install_decl()
        self._load_history()
        self._open_history()

    def _owner_hint(self):
        try:
            s = self._client_socket()
            s.settimeout(2)
            s.sendall(jline({"op": "state"}))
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
        for op in TOOL_NAMES:
            data = template.replace(b'OP = "say"', b'OP = "%s"' % op.encode(), 1)
            data = data.replace(b"say - tool", b"%s - tool" % op.encode(), 1)
            self._put_file(os.path.join(self.dir, op), data, 0o555)

    def _install_decl(self):
        d = os.path.join(self.dir, ".aos", "decl", "aos")
        os.makedirs(d, exist_ok=True)
        self._put_file(os.path.join(d, "name"), (self.name + "\n").encode(), 0o444)
        self._put_file(os.path.join(d, "description"),
                       DESCRIPTION.format(name=self.name).encode(), 0o444)

    def _load_history(self):
        turns, order, bad = {}, [], 0
        try:
            f = open(self.hist_path, encoding="utf-8", errors="replace")
        except FileNotFoundError:
            return
        with f:
            for line in f:
                try:
                    rec = json.loads(line)
                    tid = int(rec["turn"])
                except (ValueError, KeyError, TypeError):
                    bad += 1
                    continue
                if tid not in turns:
                    turns[tid] = {"msgs": [], "ok": True}
                    order.append(tid)
                if "event" in rec:
                    turns[tid]["ok"] = False
                elif isinstance(rec.get("msg"), dict):
                    turns[tid]["msgs"].append(rec["msg"])
        for tid in order:
            t = turns[tid]
            last = t["msgs"][-1] if t["msgs"] else {}
            if t["ok"] and last.get("role") == "assistant" and not last.get("tool_calls"):
                self.done_msgs.extend(t["msgs"])
                self.turns += 1
        self.next_id = max(order, default=0) + 1
        log("loaded %d complete turns from history (%d incomplete or aborted, %d bad lines)"
            % (self.turns, len(order) - self.turns, bad))

    def _open_history(self):
        # Keep one append fd for the whole run and make the file read-only: it is "to look at" for everyone.
        if os.path.exists(self.hist_path):
            os.chmod(self.hist_path, 0o644)
        self.hist_fd = os.open(self.hist_path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_CLOEXEC, 0o644)
        os.chmod(self.hist_path, 0o444)

    def _append(self, tid, **fields):
        os.write(self.hist_fd, jline(dict({"turn": tid, "at": now()}, **fields)))

    # ---- serving

    async def serve(self):
        loop = asyncio.get_running_loop()
        self.wake, self.stopped = asyncio.Event(), loop.create_future()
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
        log("serving %s (pid %d, workspace %s)" % (self.sock_path, os.getpid(), self.ws))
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
            return await bad("empty request; send one JSON line like {\"op\": \"state\"}")
        try:
            req = json.loads(line)
        except ValueError as e:
            return await bad("request is not JSON: %s" % e)
        if not isinstance(req, dict) or req.get("op") not in TOOL_NAMES:
            return await bad("request must be a JSON object with \"op\": one of say, ask, state, stop")
        op = req["op"]
        if op == "state":
            return await self._send(writer, self.snapshot())
        if self.stopping:
            return await self._send(writer, {"ok": False, "status": "stopping", "error": "Stopping",
                                             "msg": "the agent is shutting down"})
        if op == "stop":
            await self.shutdown("stop request", writer)
            return
        text = req.get("text")
        if not isinstance(text, str) or not text.strip():
            return await bad("\"text\" must be a non-empty string")
        job = Job(self.next_id, text, op, writer if op == "ask" else None)
        self.next_id += 1
        self.queue.append(job)
        self.wake.set()
        position = len(self.queue) - 1 + (self.current is not None)
        if op == "say":
            return await self._send(writer, {"ok": True, "status": "queued", "id": job.id, "position": position})
        await self._send(writer, {"event": "queued", "id": job.id, "position": position})
        await self._send(writer, await job.done)

    def snapshot(self):
        return {"ok": True, "status": "ok", "name": self.name, "pid": os.getpid(), "stage": self.stage,
                "tool": self.tool, "current": self.current.id if self.current else None, "since": self.since,
                "queue": len(self.queue), "waiting": sum(1 for j in self._jobs() if j.writer is not None),
                "turns": self.turns, "spawned": self.spawned + self.brain.spawned, "started_at": self.started_at}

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
                self.done_msgs.extend(self.cur_msgs)
                self.turns += 1
            except TurnFailed as e:
                result = {"ok": False, "status": e.status, "error": "TurnFailed", "id": job.id, "msg": str(e)}
                self._append(job.id, event="aborted", status=e.status, error=str(e))
                log("turn %d failed: %s" % (job.id, e))
            except Exception as e:                    # a bug or a broken model reply: fail this turn, keep serving
                result = {"ok": False, "status": "internal_error", "error": type(e).__name__, "id": job.id,
                          "msg": str(e)}
                log("turn %d crashed: %r" % (job.id, e))
                try:
                    self._append(job.id, event="aborted", status="internal_error", error=repr(e))
                except OSError:
                    pass
            except asyncio.CancelledError:
                if self.cur_msgs:
                    self._append(job.id, event="aborted", status="stopped", error="agent stopped mid-turn")
                job.done.set_result({"ok": False, "status": "stopped", "error": "Stopped", "id": job.id,
                                     "msg": "the agent stopped before finishing this turn"})
                raise
            finally:
                self.cur_msgs, self.current = [], None
                self._set_stage("idle")
            job.done.set_result(result)

    def _record(self, tid, msg):
        self.cur_msgs.append(msg)
        self._append(tid, msg=msg)

    async def _turn(self, job):
        self._event(job, {"event": "started"})
        self._record(job.id, {"role": "user", "content": job.text})
        for _ in range(self.max_rounds):
            self._set_stage("thinking")
            messages = [{"role": "system", "content": self.system}] + self.done_msgs + self.cur_msgs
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
            "/bin/sh", "-c", cmd, cwd=self.ws, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE, start_new_session=True)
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
                await self._send(requester, {"ok": True, "status": "stopped", "dropped": []})
            return
        self.stopping = True
        log("shutting down (%s)" % reason)
        self.server.close()
        try:
            if os.stat(self.sock_path).st_ino == self.sock_ino:
                os.unlink(self.sock_path)
        except FileNotFoundError:
            pass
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
        for w in list(self.reading):                 # connected but never sent a request
            w.close()
        others = [t for t in self.conns if t is not asyncio.current_task()]
        if others:                                    # waiting asks write their "stopped" line and close
            await asyncio.wait(others, timeout=2)
        for t, w in list(self.conns.items()):
            if t is not asyncio.current_task():
                w.close()
        if requester is not None:
            await self._send(requester, {"ok": True, "status": "stopped", "dropped": dropped})
        os.close(self.hist_fd)
        os.close(self.dir_fd)                         # releases the directory lock
        self.stopped.set_result(None)


def build_brain(a):
    if a.brain == "echo":
        return FakeBrain()
    kernel = a.kernel or os.environ.get("AOS_LLM_KERNEL")
    return AosLlmBrain(a.aos_llm, os.path.abspath(kernel) if kernel else None, a.endpoint)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run a resident agent in DIR: tools say/ask/state/stop, "
                                             "socket DIR/sock, history DIR/history.jsonl. Runs in the foreground.")
    ap.add_argument("--dir", required=True, help="the agent's directory (created if missing)")
    ap.add_argument("--name", help="name written to DIR/.aos/decl/aos/name (default: DIR's base name)")
    ap.add_argument("--ws", help="workspace for the model's tools (default: current directory)")
    ap.add_argument("--brain", choices=("aos-llm", "echo"), default="aos-llm",
                    help="aos-llm = ask the llm kernel; echo = in-process fake that echoes (for trying it out)")
    ap.add_argument("--endpoint", help="llm kernel endpoint code (default: the kernel's default)")
    ap.add_argument("--aos-llm", default="aos-llm", help="path of aos-llm (default: found on PATH)")
    ap.add_argument("--kernel", help="llm kernel stack (default: $AOS_LLM_KERNEL)")
    ap.add_argument("--system", help="file with the system prompt")
    ap.add_argument("--max-rounds", type=int, default=8, help="model calls per turn at most (default 8)")
    ap.add_argument("--shell-timeout", type=float, default=60, help="seconds a shell command may run (default 60)")
    ap.add_argument("--output-cap", type=int, default=65536, help="bytes kept per tool output stream (default 65536)")
    a = ap.parse_args(argv)
    try:
        system = DEFAULT_SYSTEM
        if a.system:
            with open(a.system, encoding="utf-8") as f:
                system = f.read()
        agent = Agent(a.dir, build_brain(a), a.ws, system, a.name, a.max_rounds, a.shell_timeout, a.output_cap)
        agent.setup()
    except (SetupError, OSError) as e:
        sys.stderr.write("agentd: error: %s\n" % e)
        return 1
    asyncio.run(agent.serve())
    log("stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
