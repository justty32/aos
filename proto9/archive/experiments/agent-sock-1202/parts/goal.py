"""goal: one goal for the agent. When a turn ends well, nothing else is queued and the goal is still active, the
agent gets a reminder ("[goal] ...") as its next message, up to a limit (then the goal pauses). Setting or
resuming a goal while the agent is idle starts it at once. The model has a tool goal to read it and mark it done
(and to set, pause, resume it; it cannot reset the reminder count or raise the limit: only commands can)."""
import json

from core.call import Exit
from core.text import log, now, short

LIMIT, MAX_LIMIT = 10, 1000               # reminders before the goal pauses itself
STATES = ("active", "paused", "done", "abandoned")
HOW_TO_END = ('When it is done, call the tool goal with {"op": "done"}; if it cannot be done, '
              '{"op": "done", "abandoned": true, "reason": "why"}.')
USAGE = {"get": "get [--json]", "set": "set [--limit N] TEXT... | set [--limit N] -",
         "done": "done [--abandoned] [REASON...]", "pause": "pause [REASON...]", "resume": "resume",
         "clear": "clear"}
ABOUT = {
    "get": "get [--json]      the goal and where it stands (also: goal alone); exit 1 if there is none",
    "set": ("set [--limit N] TEXT...\n"
            "                  give the agent a goal (replaces the one there is; - or no TEXT: stdin).\n"
            "                  When a turn ends and nothing is queued, the agent is reminded of it, at most N\n"
            "                  times (default %d; then the goal pauses). Set while idle: it starts at once" % LIMIT),
    "done": ("done [--abandoned] [REASON...]\n"
             "                  mark the goal done (or abandoned): no more reminders"),
    "pause": "pause [REASON...] no reminders until resume",
    "resume": "resume            reminders again, counted from 0; starts at once if the agent is idle",
    "clear": "clear             forget the goal",
}
DEFINITION = {"type": "function", "function": {
    "name": "goal",
    "description": "Your goal (set by a person or by you). op get: read it. op done: mark it done when it is done "
                   "(abandoned true + reason if it cannot be done); you are reminded of an active goal each time "
                   "you stop. op set: a new goal (text; it keeps the reminders so far and cannot raise the limit). "
                   "op pause / resume: stop / restart the reminders (resume does not reset their count).",
    "parameters": {"type": "object", "properties": {
        "op": {"type": "string", "enum": ["get", "set", "done", "pause", "resume"]},
        "text": {"type": "string"}, "reason": {"type": "string"}, "abandoned": {"type": "boolean"},
        "limit": {"type": "integer"}}, "required": ["op"]}}}


class Goal:
    def __init__(self, agent):
        self.agent, self.g = agent, None

    # ---- the goal itself (commands and the model's tool both come here)
    def set(self, text, limit, by):
        text = (text or "").strip()
        if not text:
            raise ValueError("the goal text is empty")
        reminders, top = 0, MAX_LIMIT
        if by == "model":                         # the model cannot buy itself more reminders (review 4, M2):
            prev = self.g or {}                   # its new goal keeps the count, and at most the limit, there was
            reminders, top = prev.get("reminders", 0), prev.get("limit", LIMIT)
            if limit is None:
                limit = top
            elif isinstance(limit, int) and not isinstance(limit, bool):
                limit = min(limit, top)
        if limit is None:
            limit = LIMIT
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= MAX_LIMIT:
            raise ValueError("limit must be a whole number from 1 to %d" % MAX_LIMIT)
        t = now()
        self.g = {"text": text, "status": "active", "reason": None, "reminders": reminders, "limit": limit,
                  "set_at": t, "set_by": by, "changed_at": t, "changed_by": by}
        return self.changed(start=True)

    def mark(self, status, reason, by):
        if self.g is None:
            raise LookupError("there is no goal")
        if status == "active" and by != "model":  # a person's resume counts from 0; the model's does not (M2)
            self.g["reminders"] = 0
        self.g.update(status=status, reason=(reason or "").strip() or None, changed_at=now(), changed_by=by)
        return self.changed(start=status == "active")

    def changed(self, start=False):
        self.agent.store.mark_dirty()
        lp = self.agent.loop
        if start and lp.wake is not None and not (lp.busy() or lp.paused or self.agent.life.stopping):
            self.agent.loop.enqueue("[goal] New goal: %s\nWork on it now. %s" % (self.g["text"], HOW_TO_END),
                                    "goal")
            return "started"
        return None

    def describe(self):
        g = self.g
        if g is None:
            return "no goal\n"
        s = "goal: %s\nstatus: %s" % (g["text"], g["status"])
        if g["reason"]:
            s += " (%s)" % g["reason"]
        s += "\nreminders: %d of %d\nset at %s by %s" % (g["reminders"], g["limit"], g["set_at"], g["set_by"])
        if g["changed_at"] != g["set_at"]:
            s += "; changed at %s by %s" % (g["changed_at"], g["changed_by"])
        return s + "\n"

    # ---- reminding
    def on_idle(self, data):
        g, a = self.g, self.agent
        if g is None or g["status"] != "active" or data.get("status") != "done":
            return                                # a failed or cancelled turn: no reminder (no idle spinning)
        if a.loop.paused or a.life.stopping or a.loop.busy():
            return
        if g["reminders"] >= g["limit"]:
            self.mark("paused", "reminded %d times without it being done" % g["limit"], "goal")
            log("goal: paused after %d reminders (goal resume to go on): %s" % (g["limit"], short(g["text"], 80)))
            return
        g["reminders"] += 1
        a.store.mark_dirty()
        a.loop.enqueue("[goal] Reminder %d of %d: your goal is not done yet.\nGoal: %s\nKeep working on it. %s"
                       % (g["reminders"], g["limit"], g["text"], HOW_TO_END), "goal")

    # ---- commands
    async def get(self, agent, call):
        flags, args = call.options(("--json",))
        if args:
            raise Exit(2, "usage: goal " + USAGE["get"])
        if "--json" in flags:
            call.out(json.dumps(self.g, ensure_ascii=False) + "\n")
        elif self.g is not None:
            call.out(self.describe())
        if self.g is None:                        # stderr: goal: error: none: there is no goal; exit 1
            return call.result({"ok": False, "status": "none", "msg": "there is no goal", "goal": None})
        return call.result({"ok": True, "status": self.g["status"], "goal": self.g})

    async def cmd_set(self, agent, call):
        args, limit = list(call.args), None
        while args and args[0].startswith("-") and args[0] != "-":
            a = args.pop(0)
            if a == "--":
                break
            key, eq, val = a.partition("=")
            if key != "--limit":
                raise Exit(2, "unknown option %s (put -- before text that starts with -)\nusage: goal %s"
                           % (a, USAGE["set"]))
            if not eq:
                val = args.pop(0) if args else ""
            try:
                limit = int(val)
            except ValueError:
                raise Exit(2, "--limit needs a whole number")
        text = " ".join(args) if args and args != ["-"] else await call.read_stdin()
        try:
            started = self.set(text, limit, "command")
        except ValueError as e:
            raise Exit(2, str(e))
        call.out("goal set%s: %s\n" % (" (started)" if started else "", short(self.g["text"], 200)))
        return call.result({"ok": True, "status": "set", "started": bool(started), "goal": self.g})

    def marker(self, status, takes_reason=True, flags=()):
        async def run(agent, call):
            got, args = call.options(flags)
            if args and not takes_reason:
                raise Exit(2, "usage: goal " + call.cmd.sub)
            st = "abandoned" if "--abandoned" in got else status
            try:
                started = self.mark(st, " ".join(args), "command")
            except LookupError as e:
                raise Exit(1, str(e))
            call.out("goal %s%s\n" % (st, " (started)" if started else ""))
            return call.result({"ok": True, "status": st, "started": bool(started), "goal": self.g})
        return run

    async def clear(self, agent, call):
        _, args = call.options()
        if args:
            raise Exit(2, "usage: goal clear")
        had, self.g = self.g, None
        if had:
            agent.store.mark_dirty()
        call.out("goal cleared\n" if had else "no goal\n")
        return call.result({"ok": True, "status": "cleared", "had": had is not None})

    # ---- the model's tool
    async def tool(self, agent, args):
        op = args["op"]
        if op == "get":
            return self.describe().strip()
        if op == "set":
            self.set(args.get("text"), args.get("limit"), "model")
        elif op in ("done", "pause", "resume"):
            st = {"done": "abandoned" if args.get("abandoned") else "done", "pause": "paused", "resume": "active"}[op]
            try:
                self.mark(st, args.get("reason"), "model")
            except LookupError:
                return "error: there is no goal"
        else:
            return "error: op must be one of get, set, done, pause, resume"
        return "ok: " + self.describe().strip().replace("\n", "; ")

    # ---- save
    def load(self, v):
        ok = isinstance(v, dict) and isinstance(v.get("text"), str) and v.get("status") in STATES
        if v is not None and not ok:
            log("goal: the saved goal is not readable; ignored")
        self.g = dict(v) if ok else None


def attach(agent):
    gl = Goal(agent)
    for sub, run, away in (("get", gl.get, "read"), ("set", gl.cmd_set, "spool"),
                           ("done", gl.marker("done", flags=("--abandoned",)), "spool"),
                           ("pause", gl.marker("paused"), "spool"), ("resume", gl.marker("active", False), "spool"),
                           ("clear", gl.clear, "spool")):
        agent.reg.command("goal " + sub, run, usage=USAGE[sub], about=ABOUT[sub], away=away, default=sub == "get")
    agent.reg.model_tool(DEFINITION, gl.tool)
    agent.bus.on("idle", gl.on_idle)
    agent.reg.state("goal", lambda: gl.g)
    agent.reg.saved("goal", lambda: gl.g, gl.load)
    return gl
