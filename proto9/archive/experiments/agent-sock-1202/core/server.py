"""The socket: take connections, read one request line, make a Call, hand it to core/dispatch.py.
One connection = one request; the reply lines go back on the same connection, then it is closed."""
import asyncio
import json
import os
import sys

from core import dispatch
from core.call import MAX_LINE, Call
from core.text import clean_str, jline, log, short

CONN_IDLE_S = 30.0                        # a connection that sends no request line in this time is closed
# Python >= 3.13 removes a unix server's socket file on close by default, by the name getsockname() gives. That
# name is the relative "sock" (bound in the agent's directory), so it would remove ./sock in the work area (the
# process's cwd): review 4, M1. The agent removes its own sock itself, by inode (core/place_proc.py).
NO_CLEANUP = {"cleanup_socket": False} if sys.version_info >= (3, 13) else {}


class Server:
    def __init__(self, agent, conn_idle=CONN_IDLE_S):
        self.agent, self.conn_idle = agent, conn_idle
        self.server = None
        self.conns = {}              # handler task -> writer, for every open connection
        self.reading = set()         # writers whose request line has not arrived yet

    async def start(self, sock):
        self.server = await asyncio.start_unix_server(self.handle, sock=sock, limit=MAX_LINE, backlog=511,
                                                         **NO_CLEANUP)

    def close(self):
        if self.server is not None:
            self.server.close()

    async def handle(self, reader, writer):
        task = asyncio.current_task()
        self.conns[task] = writer
        self.reading.add(writer)
        try:
            await self.handle_one(reader, writer)
        except Exception as e:                        # never let one connection's trouble go further
            log("connection handler: %r" % e)
        finally:
            self.conns.pop(task, None)
            self.reading.discard(writer)
            try:
                writer.close()
            except Exception:
                pass

    async def handle_one(self, reader, writer):
        def bad(msg):
            return send(writer, {"ok": False, "status": "error", "error": "BadRequest", "msg": msg})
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
            return await bad("empty request; send one JSON line like {\"op\": TOOL, \"args\": [...]}")
        try:
            req = json.loads(line)
        except (ValueError, RecursionError) as e:
            return await bad("request is not JSON: %s" % short(e, 120))
        tops = self.agent.reg.tops()
        if not isinstance(req, dict) or req.get("op") not in tops:
            return await bad("request must be a JSON object with \"op\": one of %s" % ", ".join(tops))
        call = make_call(self.agent, req, writer)
        if isinstance(call, str):
            return await bad(call)
        await self.request(call, reader)

    async def request(self, call, reader=None):
        """Run a call made from a request; reader: the connection, read for the caller's later lines."""
        listening = asyncio.ensure_future(call.listen(reader)) if reader is not None else None
        try:
            await dispatch.run(self.agent, call)
        finally:
            if listening is not None:
                listening.cancel()


def make_call(agent, req, writer):
    """A Call from a request object, or the reason (a string) it is a bad request."""
    op = req["op"]
    if "args" in req:                                     # {"op", "args", "stdin", "cwd"}
        args, stdin, cwd = req["args"], req.get("stdin"), req.get("cwd", agent.cwd)
        if not isinstance(args, list) or not all(isinstance(x, str) for x in args):
            return "\"args\" must be a list of strings"
        if stdin is not None and not isinstance(stdin, str):
            return "\"stdin\" must be a string or null"
        if cwd is not None and not (isinstance(cwd, str) and os.path.isabs(cwd) and "\0" not in cwd):
            return "\"cwd\" must be an absolute path or null"
        return Call(op, args, stdin, cwd, writer, lazy_stdin=stdin is None and req.get("lazy_stdin") is True)
    text, cmd = req.get("text"), req.get("cmd")           # older: {"op", "text"} / {"op", "cmd"}
    args = []
    if isinstance(cmd, str):
        parts = cmd.strip().split(None, 1)
        args = parts[:1] + ([parts[1].strip()] if len(parts) > 1 and parts[1].strip() else [])
    stdin = clean_str(text) if isinstance(text, str) else None
    return Call(op, args, stdin, agent.cwd, writer, legacy=True)


async def send(writer, obj, timeout=20.0):
    try:
        writer.write(jline(obj))
        await asyncio.wait_for(writer.drain(), timeout)
    except (ConnectionError, RuntimeError, TimeoutError, OSError):
        pass
