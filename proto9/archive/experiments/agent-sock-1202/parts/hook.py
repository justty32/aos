"""hook: run a program when something happens (an event of core/events.py). The program runs in the agent's work
area with one JSON line on stdin ({"event", "hook", "agent", "at", "data"}), a time limit and capped output, under
shellguard.py, so nothing it starts outlives it. Only tool_before hooks can block: a non-zero exit (or a time-out,
or a program that cannot run) stops that tool call and the model gets a line naming the hook with its stdout.
Hooks of events inside a turn (turn_start, brain_before, brain_after, tool_before, tool_after) are waited for;
ctl cancel and ctl stop kill them; stop hooks too (at most 2 s each while stopping). Hooks of the other events
run one at a time in the background, in order; ctl stop kills the one running and drops the ones waiting."""
import asyncio
import collections
import json
import os
import re
import shutil

from core.call import Exit
from core.events import EVENTS
from core.text import log, now, short
from parts import _hookrun
from parts._tools_run import loose_program

IN_TURN = ("turn_start", "brain_before", "brain_after", "tool_before", "tool_after")
WAITED = IN_TURN + ("stop",)              # the step waits for these; the others run in the background lane
TIMEOUT_S, MAX_TIMEOUT_S = 10.0, 3600.0   # default and largest time limit per run
STOPPING_TIMEOUT_S = 2.0                  # while the agent shuts down no hook gets longer than this
CAP = 65536                               # bytes of stdout and of stderr kept per run
MAX_PENDING = 100                         # background runs waiting; more are dropped (counted)
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
USAGE = {"ls": "ls [-l | --json]", "get": "get NAME", "rm": "rm NAME", "reset": "reset",
         "add": "add --event EVENT [-n NAME] [--timeout-s S] PROGRAM [ARG...]"}
ABOUT = {
    "ls": "ls [-l | --json]  the hooks (also: hook alone); -l adds counters; --json one JSON list",
    "get": "get NAME          one hook as JSON: event, program, counters, last run",
    "add": ("add --event EVENT [-n NAME] [--timeout-s S] PROGRAM [ARG...]\n"
            "                  run PROGRAM in the work area when EVENT happens; one JSON line on stdin\n"
            "                  ({\"event\", \"hook\", \"agent\", \"at\", \"data\"}); default limit %g s. A tool_before\n"
            "                  hook that exits non-zero blocks the tool call (the model gets its stdout)\n"
            "                  events: %s" % (TIMEOUT_S, ", ".join(list(EVENTS)[:6]) + ",\n                  "
                                          + ", ".join(list(EVENTS)[6:]))),
    "rm": "rm NAME           remove a hook",
    "reset": "reset             remove every hook",
}


def bad_argv(argv):
    """True unless argv is a list of strings without NUL (review 4, L1: such a hook cannot start). Checked by add
    and by load (a save file's hooks)."""
    return not isinstance(argv, list) or not all(isinstance(x, str) and "\0" not in x for x in argv)


class Hook:
    def __init__(self, name, event, argv, timeout_s):
        self.name, self.event, self.argv, self.timeout_s = name, event, list(argv), float(timeout_s)
        self.runs = self.failures = self.blocked = self.timeouts = 0
        self.running, self.last = False, None

    def config(self):
        return {"name": self.name, "event": self.event, "argv": self.argv, "timeout_s": self.timeout_s}

    def info(self):
        return dict(self.config(), runs=self.runs, failures=self.failures, blocked=self.blocked,
                    timeouts=self.timeouts, running=self.running, last=self.last)

    def line(self, long=False):
        s = "%-16s %-12s %s" % (self.name, self.event, " ".join(self.argv))
        if long:
            last = self.last or {}
            s += "\n    runs %d, failures %d, blocked %d, timeouts %d, last %s ms %s" % (
                self.runs, self.failures, self.blocked, self.timeouts, last.get("ms", "-"),
                last.get("problem") or ("ok" if last else "-"))
        return s


class Hooks:
    def __init__(self, agent):
        self.agent, self.hooks = agent, collections.OrderedDict()
        self.lane, self.lane_task = collections.deque(), None
        self.dropped = 0

    # ---- running
    def listener(self, event):
        def on(data):
            hooks = [h for h in self.hooks.values() if h.event == event]
            if not hooks:
                return None
            if event in WAITED:
                return self.fire(event, hooks, data)
            if len(self.lane) >= MAX_PENDING:
                self.dropped += 1
                log("hook: %d runs waiting; dropped the %s hooks" % (len(self.lane), event))
                return None
            self.lane.append((event, hooks, data))
            if self.lane_task is None or self.lane_task.done():
                self.lane_task = asyncio.ensure_future(self.drain())
            return None
        on.__qualname__ = "hook.%s" % event
        return on

    async def drain(self):
        while self.lane:
            event, hooks, data = self.lane.popleft()
            try:
                await self.fire(event, hooks, data)
            except asyncio.CancelledError:
                self.lane.clear()
                raise
            except Exception as e:
                log("hook: %s: %r" % (event, e))

    async def fire(self, event, hooks, data):
        for h in hooks:
            res = await self.run_one(h, event, data)
            if event == "tool_before" and res["problem"]:
                h.blocked += 1
                text = (res["stdout"].strip() or res["stderr"].strip() or "(no output)")
                return {"block": "error: blocked by hook %s (%s): %s" % (h.name, res["problem"], short(text, 2000))}
        return None

    async def run_one(self, h, event, data):
        a = self.agent
        line = json.dumps({"event": event, "hook": h.name, "agent": a.name, "at": now(), "data": data},
                          ensure_ascii=False, default=str) + "\n"
        timeout = min(h.timeout_s, STOPPING_TIMEOUT_S) if a.life.stopping else h.timeout_s
        env = _hookrun.environment({"AOS_HOOK_EVENT": event, "AOS_HOOK_NAME": h.name})
        h.running = True
        try:
            res = await _hookrun.run(h.argv, a.cwd, line, timeout, CAP, env)
        except asyncio.CancelledError:
            h.failures += 1
            h.last = {"at": now(), "event": event, "problem": "killed (the turn was cancelled or the agent stopped)"}
            raise
        except Exception as e:                    # any failure to start is a problem: a tool_before hook blocks
            why = e.strerror if isinstance(e, OSError) and e.strerror else short(str(e) or type(e).__name__, 200)
            res = {"exit": None, "timed_out": False, "stdout": "", "stderr": "", "ms": 0,
                   "problem": "cannot start: %s" % why}
        finally:
            h.running = False
        h.runs += 1
        h.timeouts += res["timed_out"]
        h.failures += bool(res["problem"])
        h.last = {"at": now(), "event": event, "ms": res["ms"], "exit": res["exit"], "problem": res["problem"],
                  "stdout": short(res["stdout"], 200), "stderr": short(res["stderr"], 200)}
        if res["problem"] and event != "tool_before":
            log("hook %s (%s): %s: %s" % (h.name, event, res["problem"], short(res["stderr"].strip(), 200)))
        return res

    async def on_stop(self, data):
        """Before the stop hooks: kill what the background lane runs and drop what waits there."""
        t = self.lane_task
        if t is not None and not t.done():
            t.cancel()                            # its running hook is killed by the guard
            await asyncio.wait({t}, timeout=_hookrun.GUARD_WAIT_S + 1)
        self.lane.clear()

    # ---- commands
    def get(self, call, name):
        h = self.hooks.get(name)
        if h is None:
            raise Exit(1, "no hook %r (hooks: %s)" % (name, ", ".join(self.hooks) or "none"))
        return h

    async def ls(self, agent, call):
        flags, args = call.options(("-l", "--json"))
        if args or len(flags) > 1:
            raise Exit(2, "usage: hook " + USAGE["ls"])
        infos = [h.info() for h in self.hooks.values()]
        if "--json" in flags:
            call.out(json.dumps(infos, ensure_ascii=False) + "\n")
        else:
            call.out("".join(h.line("-l" in flags) + "\n" for h in self.hooks.values()) or "no hooks\n")
        return call.result({"ok": True, "status": "ok", "hooks": infos})

    async def show(self, agent, call):
        _, args = call.options()
        if len(args) != 1:
            raise Exit(2, "usage: hook " + USAGE["get"])
        info = self.get(call, args[0]).info()
        call.out(json.dumps(info, ensure_ascii=False, indent=2) + "\n")
        return call.result({"ok": True, "status": "ok", "hook": info})

    async def add(self, agent, call):
        args, event, name, timeout = list(call.args), None, None, TIMEOUT_S
        usage = "usage: hook " + USAGE["add"]
        while args and args[0].startswith("-"):
            a = args.pop(0)
            if a == "--":
                break
            key, eq, val = a.partition("=")
            if key not in ("--event", "-n", "--name", "--timeout-s"):
                raise Exit(2, "unknown option %s\n%s" % (a, usage))
            if not eq:
                if not args:
                    raise Exit(2, "%s needs a value\n%s" % (key, usage))
                val = args.pop(0)
            if key == "--event":
                event = val
            elif key == "--timeout-s":
                try:
                    timeout = float(val)
                except ValueError:
                    timeout = -1
                if not 0 < timeout <= MAX_TIMEOUT_S:
                    raise Exit(2, "--timeout-s must be a number of seconds, more than 0, at most %g" % MAX_TIMEOUT_S)
            else:
                name = val
        if event is None or not args:
            raise Exit(2, "--event and a program are needed\n" + usage)
        if event not in EVENTS:
            raise Exit(2, "no event %r; events: %s" % (event, ", ".join(EVENTS)))
        if bad_argv(args):
            raise Exit(2, "the program or an argument contains a NUL character\n" + usage)
        prog = args[0]
        if "/" in prog:
            prog = os.path.normpath(call.path(prog))
        else:
            prog = shutil.which(prog) or prog
            if not os.path.isabs(prog):
                raise Exit(1, "%s: not found in PATH (give a path, e.g. ./%s)" % (prog, prog))
        if not os.path.isfile(prog) or not os.access(prog, os.X_OK):
            raise Exit(1, "%s: %s" % (prog, "not an executable file" if os.path.exists(prog) else "no such file"))
        if name is None:
            base = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(prog))[:40] or "hook"
            name, n = "%s-%s" % (event, base), 2
            while name in self.hooks:
                name, n = "%s-%s-%d" % (event, base, n), n + 1
        elif not NAME_RE.match(name):
            raise Exit(2, "bad hook name %r (letters, digits, . _ -; at most 64)" % name)
        elif name in self.hooks:
            raise Exit(1, "hook %r exists; hook rm %s first" % (name, name))
        call.err(loose_program(prog) or "")
        h = self.hooks[name] = Hook(name, event, [prog] + args[1:], timeout)
        self.changed()
        call.out("added %s\n" % h.line())
        return call.result({"ok": True, "status": "added", "hook": h.config()})

    async def rm(self, agent, call):
        _, args = call.options()
        if len(args) != 1:
            raise Exit(2, "usage: hook " + USAGE["rm"])
        del self.hooks[self.get(call, args[0]).name]
        self.changed()
        call.out("removed %s\n" % args[0])
        return call.result({"ok": True, "status": "removed", "name": args[0]})

    async def reset(self, agent, call):
        _, args = call.options()
        if args:
            raise Exit(2, "usage: hook reset")
        n = len(self.hooks)
        self.hooks.clear()
        if n:
            self.changed()
        call.out("removed %d hook(s)\n" % n)
        return call.result({"ok": True, "status": "reset", "removed": n})

    # ---- state and save
    def changed(self):
        self.agent.store.mark_dirty()

    def state(self):
        return {"hooks": [h.info() for h in self.hooks.values()], "waiting": len(self.lane), "dropped": self.dropped}

    def dump(self):
        return [h.config() for h in self.hooks.values()] or None

    def load(self, value):
        self.hooks.clear()
        for c in value or []:
            try:
                if bad_argv(c["argv"]):
                    raise ValueError("argv must be a list of strings without NUL: %r" % (c["argv"],))
                h = Hook(c["name"], c["event"], c["argv"], c.get("timeout_s", TIMEOUT_S))
                if h.event not in EVENTS or not h.argv or not NAME_RE.match(h.name):
                    raise ValueError(h.event)
            except (KeyError, TypeError, ValueError) as e:
                log("hook: skipped a saved hook: %r" % (e,))
                continue
            if not os.access(h.argv[0], os.X_OK):
                log("hook %s: %s is not there or not executable (kept; its runs will fail)" % (h.name, h.argv[0]))
            self.hooks[h.name] = h


def attach(agent):
    hk = Hooks(agent)
    for sub, run, away in (("ls", hk.ls, "read"), ("get", hk.show, "read"), ("add", hk.add, "spool"),
                           ("rm", hk.rm, "spool"), ("reset", hk.reset, "spool")):
        agent.reg.command("hook " + sub, run, usage=USAGE[sub], about=ABOUT[sub], away=away, default=sub == "ls")
    agent.bus.on("stop", hk.on_stop)             # first: the lane goes before the stop hooks run
    for event in EVENTS:
        agent.bus.on(event, hk.listener(event))
    agent.reg.state("hooks", hk.state)
    agent.reg.saved("hook", hk.dump, hk.load)
    return hk
