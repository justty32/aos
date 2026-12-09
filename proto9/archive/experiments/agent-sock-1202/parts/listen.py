"""listen: print the agent's answers. Without options: wait for the newest queued or running message and print
its answer (nothing queued: the latest answer). --id N: that message's answer. --last K: the last K turns as
blocks. --follow: then a block for every turn that ends, until the caller hangs up or the agent stops."""
import asyncio

from core.call import Exit, Help
from parts._listen_util import send_block, turn_of, until

USAGE = """\
usage: listen [--id N] [--timeout-s S] [--json]
       listen [--last K] [--follow] [--timeout-s S] [--json]
Print the agent's answers.
  (no option)    wait for the answer to the newest queued or running message and print it;
                 with nothing queued, print the latest answer
  --id N         wait for the answer to message N (the number say prints); an ended one at once.
                 A turn that failed or was cancelled: prints why, exit 1
  --last K       print the last K turns, one block each: "== #N", the message with "> " before
                 each line, then the answer
  --follow       (after --last K, if given) print a block for every turn that ends from now on,
                 until you stop it (Ctrl-C) or the agent stops
  --timeout-s S  waiting longer than S seconds: exit 1 (with --follow: stop following, exit 0)
  --json         one JSON line per turn instead: {"id", "status", "text", "answer"} (+ "msg" when it failed)"""
ABOUT = """\
listen         wait for the newest message's answer and print it (--id N: message N's;
               --last K: the last K turns; --follow: every turn as it ends)"""


def parse(call):
    """-> {"id", "last", "follow", "timeout"}. Exit(2) on a usage error."""
    o = {"id": None, "last": None, "follow": False, "timeout": None, "json": False}
    args = list(call.args)

    def usage(msg):
        return Exit(2, "%s\n%s" % (msg, USAGE))
    while args:
        a = args.pop(0)
        name, eq, val = a.partition("=")
        if a in ("-h", "--help"):
            raise Help(USAGE)
        if a in ("--follow", "--json"):
            o[a[2:]] = True
            continue
        if name not in ("--id", "--last", "--timeout-s"):
            raise usage("unknown argument %s" % a if not a.startswith("-") else "unknown option %s" % a)
        if not eq:
            if not args:
                raise usage("%s needs a value" % name)
            val = args.pop(0)
        try:
            v = float(val) if name == "--timeout-s" else int(val)
        except ValueError:
            raise usage("%s needs a number, not %r" % (name, val))
        if (v < 0 if name == "--timeout-s" else v < 1) or v != v or v == float("inf"):
            raise usage("%s must be %s" % (name, "0 or more seconds" if name == "--timeout-s" else "1 or more"))
        o[{"--id": "id", "--last": "last", "--timeout-s": "timeout"}[name]] = v
    if o["id"] is not None and (o["last"] is not None or o["follow"]):
        raise usage("--id goes alone (with --timeout-s)")
    return o


def latest_ended(agent):
    """The id of the latest ended turn, or None."""
    ids = [next(reversed(agent.loop.results), None)] + [agent.conv.records[-1]["turn"] if agent.conv.records
                                                         else None]
    ids = [i for i in ids if i is not None]
    return max(ids) if ids else None


def print_result(agent, call, res, as_json):
    """One ended turn's result: the answer on stdout (--json: the turn's JSON line), or why there is none (exit 1)."""
    tid = res.get("id")
    if as_json and tid is not None:
        send_block(call, turn_of(agent, tid, res), True)
    elif res.get("ok"):
        send_block(call, {"answer": res.get("answer")}, False, answer_only=True)
    return call.result(dict(res))


async def one(agent, call, tid, timeout, as_json):
    """Wait for turn tid (queued or running) and print its result."""
    job = agent.loop.job(tid)
    if job is None:
        res = agent.loop.result(tid)
        if res is None:
            raise Exit(1, "no message #%d (say prints the numbers; the next one is #%d)" % (tid, agent.loop.next_id),
                       {"ok": False, "status": "error", "error": "Unknown", "id": tid, "msg": "no message #%d" % tid})
        return print_result(agent, call, res, as_json)
    got = await until(agent, call, [job.done], timeout, "listen")
    if got == "gone":
        return 1
    if got == "timeout":
        raise Exit(1, "no answer yet to #%d after %g s" % (tid, timeout),
                   {"ok": False, "status": "timeout", "error": "Timeout", "id": tid,
                    "msg": "no answer yet after %g s" % timeout})
    return print_result(agent, call, job.done.result(), as_json)


class Follower:
    """The turns that end while a listen --follow runs, in order."""

    def __init__(self, agent, as_json):
        self.agent, self.ended, self.as_json = agent, asyncio.Queue(), as_json
        self.stopped = asyncio.get_running_loop().create_future()

    def on_end(self, data):
        self.ended.put_nowait(dict(data))

    def on_stop(self, data):
        if not self.stopped.done():
            self.stopped.set_result(None)

    def __enter__(self):
        self.agent.bus.on("turn_end", self.on_end)
        self.agent.bus.on("stop", self.on_stop)
        return self

    def __exit__(self, *exc):
        self.agent.bus.off("turn_end", self.on_end)
        self.agent.bus.off("stop", self.on_stop)

    def block(self, d):
        res = {"ok": d.get("status") == "done", "status": d.get("status"), "answer": d.get("answer")}
        return turn_of(self.agent, d["id"], res)

    async def run(self, call, timeout):
        """-> how it ended: "stopped", "gone", "timeout"."""
        loop = asyncio.get_running_loop()
        end = None if timeout is None else loop.time() + timeout
        shown = 0
        while True:
            while not self.ended.empty():
                send_block(call, self.block(self.ended.get_nowait()), self.as_json)
                shown += 1
                await call.flush()
            if self.stopped.done() or self.agent.life.stopping:
                return "stopped", shown
            nxt = asyncio.ensure_future(self.ended.get())
            left = None if end is None else max(0.0, end - loop.time())
            try:
                got = await until(self.agent, call, [nxt, self.stopped], left, "listen")
            finally:
                if not nxt.done():
                    nxt.cancel()
            if got is nxt:
                self.ended.put_nowait(nxt.result())       # shown (in order) at the top of the loop
                continue
            if got in ("gone", "timeout"):
                return got, shown


async def listen(agent, call):
    o = parse(call)
    if o["id"] is not None:
        return await one(agent, call, o["id"], o["timeout"], o["json"])
    if o["last"] is None and not o["follow"]:
        jobs = agent.loop.jobs()
        if jobs:
            return await one(agent, call, jobs[-1].id, o["timeout"], o["json"])
        tid = latest_ended(agent)
        if tid is None:
            raise Exit(1, "no answers yet (nothing said, nothing queued)",
                       {"ok": False, "status": "error", "error": "Nothing", "msg": "no answers yet"})
        return print_result(agent, call, agent.loop.result(tid) or {
            "ok": True, "status": "ended", "id": tid, "answer": agent.conv.answer_of(tid)}, o["json"])
    with Follower(agent, o["json"]) as f:                       # listening before the old ones print: no turn is missed
        shown = 0
        if o["last"]:
            for t in agent.conv.turns()[-o["last"]:]:
                send_block(call, turn_of(agent, t["turn"]), o["json"])
                shown += 1
                await call.flush()
        if not o["follow"]:
            return call.result({"ok": True, "status": "done", "turns": shown})
        how, more = await f.run(call, o["timeout"])
    if how == "gone":
        return 0
    return call.result({"ok": True, "status": how, "turns": shown + more})


def attach(agent):
    agent.reg.command("listen", listen, usage=USAGE, about=ABOUT, away={"--last": "read", "*": None})
