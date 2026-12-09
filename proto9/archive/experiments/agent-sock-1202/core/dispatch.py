"""From a call to its command and back: find the command (a subcommand by its first argument), -h/--help,
options before a subcommand, the shutdown check, run it, send the last line. Used by the socket and the pipes."""
import asyncio

from core.call import Call, Exit, Help, bad
from core.text import log, now, short

STOPPING = {"ok": False, "status": "stopping", "error": "Stopping", "msg": "the agent is shutting down"}


def usage_of(reg, top, full=True):
    """What -h prints for a tool (full=False: a group's one-line synopsis only)."""
    subs = reg.subs(top)
    if not subs:
        c = reg.find(top)
        return (c.usage or "usage: %s" % top) if c else "usage: %s" % top
    lines = ["usage: %s %s" % (top, " | ".join(c.usage or c.sub for c in subs))]
    if not full:
        return lines[0] + "\n(%s -h tells more)" % top
    lines += ["  " + line for c in subs for line in (c.about or "").strip("\n").split("\n") if c.about]
    return "\n".join(lines)


def find(agent, call):
    """-> the Command; call.args lose the subcommand's name. Raises Help, Exit."""
    reg, top = agent.reg, call.name
    subs = reg.subs(top)
    if not subs:
        c = reg.find(top)
        if c is None:
            raise bad("request must be a JSON object with \"op\": one of %s" % ", ".join(reg.tops()))
        if call.generic and call.args[:1] in (["-h"], ["--help"]):
            raise Help(usage_of(reg, top))
        return c
    usage, short_usage = usage_of(reg, top), usage_of(reg, top, full=False)
    args = list(call.args)
    dflt = reg.default_sub(top)                       # the first argument is no subcommand (an option too):
    if dflt is not None and args[:1] not in (["-h"], ["--help"]) and (   # all of them go to the default one
            not args or reg.find("%s %s" % (top, args[0])) is None):
        return dflt                                   # history = history ls; history -n 5 = history ls -n 5
    while call.generic and args and args[0].startswith("-") and args[0] != "-":   # options before the word
        a = args.pop(0)
        if a == "--":
            break
        if a in ("-h", "--help"):
            raise Help(usage)
        raise Exit(2, "unknown option %s (put -- before text that starts with -)\n%s" % (a, short_usage))
    one_of = "%s command must be one of: %s" % (top, reg.group_usage(top))
    if not args:
        if call.generic:
            raise Exit(2, "no command\n" + short_usage)
        raise bad(one_of)
    c = reg.find("%s %s" % (top, args[0]))
    if c is None:
        raise bad(one_of)
    call.args = args[1:]
    if call.generic and call.args[:1] in (["-h"], ["--help"]):
        raise Help("usage: %s %s\n%s" % (top, c.usage or c.sub, (c.about or "").strip("\n")))
    return c


async def run(agent, call):
    """Run the call's command and send the last line. -> the exit code."""
    try:
        try:
            c = call.cmd = call.cmd or find(agent, call)
            if call.generic:
                for x in call.args:
                    try:
                        x.encode("utf-8")
                    except UnicodeEncodeError:
                        raise Exit(2, "an argument is not valid UTF-8 text")
            if agent.life.stopping and not c.stopping:
                code = call.result(dict(STOPPING))
            else:
                code = await c.run(agent, call)
                code = 0 if code is None else code
        except Help as h:
            call.out(str(h) + "\n")
            call.final, code = {"ok": True, "status": "usage"}, 0
        except Exit as e:
            code = call.fail(e)
    except asyncio.CancelledError:
        raise
    except Exception as e:                        # a bug in a command: say so, keep serving
        c = call.cmd                              # no arguments, no message: they may hold a key
        log("command %s failed: %s" % (c.name if c else call.name, type(e).__name__))
        code = call.result({"ok": False, "status": "error", "error": "InternalError",
                            "msg": "%s: %s" % (type(e).__name__, short(e, 300))})
    await call.finish(code)
    return code


class Pipes:
    """The counters of the named pipes (ctl state: pipes)."""

    def __init__(self):
        self.refused, self.bad, self.last_problem = 0, 0, None

    def problem(self, name, msg):
        self.bad += 1
        self.last_problem = "%s %s: %s" % (now(), name, msg)
        log("%s: %s" % (name, msg))

    def refuse(self, name, top, word):
        self.refused += 1
        self.last_problem = "%s %s: refused %r: a named pipe cannot carry a reply; use %s %s" % (
            now(), name, word, top, word)
        log("%s: refused %r (needs a reply)" % (name, word))

    def state(self, fifos):
        return {**{f.name: f.lines for f in fifos}, "refused": self.refused, "bad": self.bad,
                "last_problem": self.last_problem}


def pipe_line(agent, top, text):
    """A line from TOP.in: for a group, its first word picks the subcommand and the rest (if any) is one
    argument; otherwise the line is the call's stdin. Problems are counted in the state's pipes."""
    name, pipes = top + ".in", agent.pipes
    if agent.reg.subs(top):
        parts = text.strip().split(None, 1)
        args = parts[:1] + ([parts[1].strip()] if len(parts) > 1 and parts[1].strip() else [])
        call = Call(top, args, cwd=agent.cwd, piped=True, line=text)
        try:
            c = call.cmd = find(agent, call)
        except Exit as e:
            return pipes.problem(name, "%r: %s" % (text[:200], e.fields.get("msg") or e.msg))
        if not c.pipe:
            return pipes.refuse(name, top, c.sub)
    else:
        call = Call(top, [], stdin=text, cwd=agent.cwd, piped=True, line=text)
    if agent.life.stopping:
        return pipes.problem(name, "dropped %r: the agent is shutting down" % short(text, 60))
    asyncio.ensure_future(_piped(agent, call, name))


async def _piped(agent, call, name):
    code = await run(agent, call)
    if code:
        f = call.final or {}
        what = call.cmd.sub or call.cmd.top if call.cmd else call.name
        agent.pipes.problem(name, "%s: %s" % (what, f.get("msg") or "".join(call.errors).strip()))
