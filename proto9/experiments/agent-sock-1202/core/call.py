"""One request as a command sees it: async def run(agent, call) -> exit code.
Three ways in: a tool (client.py) or a program on sock with {"op", "args", "stdin", "cwd"} ("generic"); the older
socket forms {"op", "text"} / {"op", "cmd"} ("legacy"); a line of NAME.in ("piped"). out/err only reach a generic
caller; send() reaches every socket caller; nothing reaches a pipe writer."""
import asyncio
import json
import os

from core.text import jline

MAX_LINE = 1 << 20                        # longest request line accepted on the socket or a named pipe


class Exit(Exception):
    """raise Exit(code, msg) in a command: the caller gets 'TOOL: error: msg' and exit code `code`.
    fields: the last line's other fields (default: ok false, status error)."""

    def __init__(self, code, msg=None, fields=None):
        super().__init__(msg)
        self.code, self.msg = code, msg
        self.fields = fields if fields is not None else {
            "ok": False, "status": "error", "error": "Usage" if code == 2 else "Failed", "msg": msg}


class Help(Exception):
    """-h/--help: the text is printed on stdout, exit 0."""


def bad(msg):
    """The agent's 'bad request' (exit 1)."""
    return Exit(1, "BadRequest: %s" % msg, {"ok": False, "status": "error", "error": "BadRequest", "msg": msg})


class Call:
    def __init__(self, name, args=(), stdin=None, cwd=None, writer=None, legacy=False, piped=False,
                 lazy_stdin=False, line=None):
        self.name = name             # the tool name ("ctl" for every ctl subcommand)
        self.cmd = None              # the registered Command (set before run)
        self.args = list(args)       # arguments; for a subcommand without the subcommand's own name
        self.stdin = stdin           # text from the caller's stdin, or None (see read_stdin)
        self.cwd = cwd               # the caller's directory (absolute), or None when unknown
        self.away = False            # True when answered from a save while the agent is not running (later)
        self.legacy, self.piped = legacy, piped
        self.line_text = line        # piped: the line as written
        self.final = None            # fields of the last line (see result, Exit)
        self.finished = False        # the last line was sent
        self.errors = []             # every err text, also for callers who do not see it (pipes)
        self._writer, self._lazy = writer, lazy_stdin
        self._msgs = asyncio.Queue()
        self.gone = asyncio.get_running_loop().create_future()   # done when the caller hung up
        if piped:
            self.gone.set_result(None)

    @property
    def writer(self):
        return self._writer

    @property
    def generic(self):
        return not (self.legacy or self.piped)

    # ---- for commands
    def path(self, p):
        """p as an absolute path: a relative p is taken from the caller's directory."""
        if os.path.isabs(p):
            return p
        if self.cwd is None:
            raise Exit(5, "cannot find the current directory to resolve %s" % p)
        return os.path.join(self.cwd, p)

    def out(self, text):
        self.send({}, out=text)

    def err(self, text):
        self.send({}, err=text)

    def send(self, obj, out=None, err=None):
        """One JSON line to a socket caller. out/err ride along for a generic caller (the tool prints them)."""
        line = dict(obj)
        if err:
            self.errors.append(err)
        if self.generic:
            if out:
                line["out"] = out
            if err:
                line["err"] = err
        if line and self._writer is not None:
            try:
                self._writer.write(jline(line))
            except Exception:
                pass

    async def flush(self, over=1 << 20, timeout=20.0):
        """Wait for the caller to take what was sent, when more than `over` bytes wait (bounded)."""
        t = getattr(self._writer, "transport", None)
        if t is not None and t.get_write_buffer_size() > over:
            await asyncio.wait_for(self._writer.drain(), timeout)

    async def line(self, prompt):
        """Ask the caller for one line (the tool reads it from its terminal or stdin). None: no more."""
        if not self.generic or self._writer is None:
            return None
        self.send({"prompt": prompt})
        m = await self._next()
        return m.get("line") if isinstance(m, dict) and isinstance(m.get("line"), str) else None

    async def read_stdin(self):
        """The caller's stdin as text (asked for only now; a tool on a terminal gives None). Exit(2) if it is
        not UTF-8."""
        if self._lazy:
            self._lazy = False
            self.send({"read_stdin": True})
            m = await self._next()
            if isinstance(m, dict) and m.get("error"):
                raise bad(m["error"])
            self.stdin = m.get("stdin") if isinstance(m, dict) and isinstance(m.get("stdin"), str) else None
        if self.stdin is not None:
            try:
                self.stdin.encode("utf-8")
            except UnicodeEncodeError:
                raise Exit(2, "stdin is not valid UTF-8 text")
        return self.stdin

    def options(self, allowed=()):
        """Leading options (only before other arguments): -h/--help print the usage (exit 0), -- ends them,
        the `allowed` ones are returned, any other is a usage error (exit 2). -> (set of options, other args)."""
        args, flags = list(self.args), set()
        usage = (self.cmd.usage if self.cmd else "") or "usage: %s" % self.name
        while args and args[0].startswith("-") and args[0] != "-":
            a = args.pop(0)
            if a == "--":
                break
            if a in ("-h", "--help"):
                raise Help(usage)
            if a not in allowed:
                raise Exit(2, "unknown option %s (put -- before text that starts with -)\n%s" % (a, usage))
            flags.add(a)
        return flags, args

    def result(self, fields):
        """The last line's fields; when not ok, err gets 'TOOL: error: STATUS: MSG'. -> the exit code (0 or 1)."""
        self.final = fields
        if fields.get("ok"):
            return 0
        label = fields.get("error") if fields.get("status") == "error" else fields.get("status")
        self.err("%s: error: %s: %s\n" % (self.name, label, fields.get("msg") or fields.get("error")))
        return 1

    def fail(self, exc):
        """An Exit as the reply. -> its code."""
        self.final = exc.fields
        if exc.msg:
            self.err("%s: error: %s\n" % (self.name, exc.msg))
        return exc.code

    # ---- for core
    async def finish(self, code, timeout=20.0):
        """Send the last line (once)."""
        if self.finished:
            return
        self.finished = True
        fields = dict(self.final) if self.final is not None else {"ok": code == 0,
                                                                  "status": "ok" if code == 0 else "error"}
        if self.generic:
            fields.setdefault("ok", code == 0)
            fields["exit"] = code
        if self._writer is None:
            return
        try:
            self._writer.write(jline(fields))
            await asyncio.wait_for(self._writer.drain(), timeout)
        except (ConnectionError, RuntimeError, TimeoutError, OSError):
            pass

    async def listen(self, reader):
        """Read the caller's later lines ({"line"}, {"eof"}, {"stdin"}) until it hangs up; then gone is done."""
        try:
            while True:
                try:
                    raw = await reader.readline()
                except (ValueError, asyncio.LimitOverrunError):
                    await self._msgs.put({"error": "request line longer than %d bytes" % MAX_LINE})
                    break
                if not raw:
                    break
                try:
                    m = json.loads(raw)
                except (ValueError, RecursionError):
                    continue
                if isinstance(m, dict):
                    await self._msgs.put(m)
        except (ConnectionError, OSError):
            pass
        finally:
            if not self.gone.done():
                self.gone.set_result(None)
            self._msgs.put_nowait(None)

    async def _next(self):
        if self._msgs.empty() and self.gone.done():
            return None
        return await self._msgs.get()
