"""tools: the model's tools. List them, show one, add an outside program as a tool, remove any (built-in ones
too), go back to the built-in ones. Added tools and removed built-in ones go into the save; ctl state shows
"tools". A change counts from the next time the model is asked, also in the middle of a turn."""
import json
import os

from core.call import Exit, Help
from parts.files import open_regular
from core.text import log
from parts import _tools_run as tr

USAGE = """usage: tools [ls] [-l | --json] | tools get NAME | tools add [OPTIONS] PROGRAM [ARG...]
       | tools add [--replace] FILE.json | tools rm NAME... | tools reset
The model's tools.
  ls [-l | --json]   one line each: name, built-in or added, description; -l adds the parameters, the program,
                     the timeout and how often it was called and failed
  get NAME           the full definition (what the model sees; for an added one also command and timeout_s)
  add PROGRAM [ARG...]  add a program as a tool. The model's arguments reach it as one line of JSON on stdin,
                     its stdout is the result; exit code not 0 = an error with the end of its stderr
      -n NAME          the tool's name (default: the program's file name)
      --desc TEXT      what the model is told the tool does
      --params JSON    the JSON schema of its arguments, or a file with it (default: none)
      --timeout-s S    seconds before it is killed (default: the shell timeout)
      --replace        replace a tool of the same name
  add FILE.json      the same from a file: {"name", "description", "parameters", "command": [PROGRAM, ARG...],
                     "timeout_s"}
  rm NAME...         remove tools (built-in ones too)
  reset              only the built-in tools again"""
ABOUT = ("tools [ls|get|add|rm|reset]\n"
         "               the model's tools: list (also tools alone), show one, add a program as a tool,\n"
         "               remove (built-in ones too), back to the built-in ones")
AWAY = {"ls": "read", "get": "read", "add": "spool", "rm": "spool", "reset": "spool", "*": "read"}   # "*": tools, tools -l
VALUE_OPTS = {"-n": "name", "--name": "name", "--desc": "description", "--params": "parameters",
              "--timeout-s": "timeout_s"}


class Tools:
    def __init__(self, agent):
        self.agent = agent
        self.added = {}          # name -> spec
        self.counts = {}         # name -> [calls, failed]
        self.builtin = None      # name -> (definition, run), in their order; taken the first time it is needed
        self.removed = []        # built-in names taken away

    # ---- the table
    def snap(self):
        if self.builtin is None:
            reg = self.agent.reg
            self.builtin = {d["function"]["name"]: (d, reg.tool(d["function"]["name"]))
                            for d in reg.model_tools() if d["function"]["name"] not in self.added}
        return self.builtin

    def names(self):
        return [d["function"]["name"] for d in self.agent.reg.model_tools()]

    def put_back(self, name):
        """A removed built-in tool back in its old place."""
        order, have = list(self.snap()), self.names()
        after = [n for n in order[order.index(name) + 1:] if n in have] or [n for n in have if n in self.added]
        d, run = self.builtin[name]
        self.agent.reg.model_tool(d, run, before=after[0] if after else None)
        self.removed.remove(name)

    def drop(self, name):
        self.snap()
        if self.agent.reg.drop_tool(name) is None:
            return False
        if name in self.added:
            del self.added[name]
            self.counts.pop(name, None)
        elif name in self.builtin and name not in self.removed:
            self.removed.append(name)
        return True

    def add(self, spec):
        name = spec["name"]
        self.drop(name)

        async def run(agent, args):
            n = self.counts.setdefault(name, [0, 0])
            n[0] += 1
            result = await tr.run_program(agent, spec, args)
            if result.startswith("error:"):
                n[1] += 1
            return result
        self.agent.reg.model_tool(tr.definition(spec), run)
        self.added[name] = spec
        self.counts[name] = [0, 0]

    def reset(self):
        self.snap()
        for name in list(self.added):
            self.drop(name)
        for name in list(self.removed):
            self.put_back(name)

    # ---- the save, ctl state
    def dump(self):
        if not self.added and not self.removed:
            return None                      # the built-in tools only: nothing in the save
        return {"added": [dict(s) for s in self.added.values()], "removed": list(self.removed)}

    def load(self, value):
        self.reset()
        value = value if isinstance(value, dict) else {}
        for name in value.get("removed") or []:
            if name in self.builtin and not self.drop(name):
                log("tools: saved removal of %r: no such tool" % name)
        for s in value.get("added") or []:
            try:
                spec = tr.make_spec(s, "/", 60, check_program=False)
            except tr.Bad as e:
                log("tools: a saved tool is skipped: %s" % e)
                continue
            if self.agent.reg.tool(spec["name"]) is not None:
                log("tools: saved tool %r is skipped: a built-in tool has that name" % spec["name"])
                continue
            if not os.access(spec["command"][0], os.X_OK):
                log("tools: saved tool %r: %s is not there or not executable now" % (spec["name"], spec["command"][0]))
            self.add(spec)

    def state(self):
        return {"names": self.names(), "added": list(self.added), "removed": list(self.removed)}

    # ---- the command
    async def run(self, agent, call):
        args = list(call.args)
        word = "ls" if not args or args[0].startswith("-") else args.pop(0)
        do = {"ls": self.ls, "get": self.get, "add": self.add_cmd, "rm": self.rm, "reset": self.reset_cmd}.get(word)
        if do is None:
            raise Exit(2, "unknown command %r: use ls, get, add, rm or reset (tools -h tells more)" % word)
        if args[:1] in (["-h"], ["--help"]):
            raise Help(USAGE)
        self.snap()
        return await do(call, args)

    def entry(self, d):
        f = d["function"]
        name = f["name"]
        e = {"name": name, "source": "added" if name in self.added else "built-in",
             "description": f.get("description", ""), "parameters": f.get("parameters")}
        if name in self.added:
            s, c = self.added[name], self.counts.get(name, [0, 0])
            e.update(command=s["command"], timeout_s=s["timeout_s"], calls=c[0], failed=c[1])
        return e

    async def ls(self, call, args):
        flags = set()
        for a in args:
            if a not in ("-l", "--json"):
                raise Exit(2, "tools ls: unknown argument %s (use -l or --json)" % a)
            flags.add(a)
        if len(flags) > 1:
            raise Exit(2, "tools ls: -l and --json do not go together")
        rows = [self.entry(d) for d in self.agent.reg.model_tools()]
        if "--json" in flags:
            call.out(json.dumps({"tools": rows, "removed": self.removed}, ensure_ascii=False) + "\n")
        else:
            w = max([len(r["name"]) for r in rows] + [4])
            for r in rows:
                first = r["description"].split(". ")[0].strip()
                first = first if len(first) <= 80 else first[:77] + "..."
                call.out("%-*s  %-8s  %s\n" % (w, r["name"], r["source"], first))
                if "-l" in flags:
                    call.out("    parameters: %s\n" % json.dumps(r["parameters"], ensure_ascii=False))
                    if "command" in r:
                        call.out("    command: %s\n    timeout: %g s, calls: %d, failed: %d\n" % (
                            " ".join(r["command"]), r["timeout_s"], r["calls"], r["failed"]))
            if not rows:
                call.out("(no tools)\n")
            if self.removed:
                call.out("removed: %s\n" % " ".join(self.removed))
        return call.result({"ok": True, "status": "ok", "tools": [r["name"] for r in rows], "removed": self.removed})

    async def get(self, call, args):
        if len(args) != 1:
            raise Exit(2, "usage: tools get NAME")
        d = next((d for d in self.agent.reg.model_tools() if d["function"]["name"] == args[0]), None)
        if d is None:
            raise Exit(1, "no tool %r (have %s)" % (args[0], ", ".join(self.names()) or "none"))
        out = dict(d)
        if args[0] in self.added:
            s = self.added[args[0]]
            out.update(command=s["command"], timeout_s=s["timeout_s"])
        call.out(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
        return call.result({"ok": True, "status": "ok", "tool": out})

    async def add_cmd(self, call, args):
        given, replace = {}, False
        while args and args[0].startswith("-") and args[0] != "-":
            a = args.pop(0)
            if a == "--":
                break
            if a in ("-h", "--help"):
                raise Help(USAGE)
            if a == "--replace":
                replace = True
            elif a in VALUE_OPTS:
                if not args:
                    raise Exit(2, "tools add: %s needs a value" % a)
                given[VALUE_OPTS[a]] = args.pop(0)
            else:
                raise Exit(2, "tools add: unknown option %s (tools add -h tells more)" % a)
        if not args:
            raise Exit(2, "tools add: no program (tools add -h tells more)")
        cwd = os.path.normpath(call.path("."))
        try:
            if len(args) == 1 and args[0].endswith(".json"):
                if given:
                    raise Exit(2, "tools add FILE.json: only --replace goes with a definition file")
                d = self.read_def(call.path(args[0]))
            else:
                d = dict(given, command=args)
                if "parameters" in d:
                    d["parameters"] = tr.parse_params(d["parameters"], cwd)
            spec = tr.make_spec(d, cwd, self.agent.opts["shell_timeout"])
        except tr.Bad as e:
            raise Exit(1, str(e))
        name = spec["name"]
        if self.agent.reg.tool(name) is not None and not replace:
            raise Exit(1, "there is already a tool %r (use --replace to replace it)" % name)
        call.err(tr.loose_program(spec["command"][0]) or "")
        self.add(spec)
        self.agent.store.mark_dirty()
        call.out("added %s: %s\n" % (name, " ".join(spec["command"])))
        return call.result({"ok": True, "status": "added", "tool": name})

    @staticmethod
    def read_def(path):
        try:
            with os.fdopen(open_regular(path, os.O_RDONLY), "rb") as f:   # a FIFO must not block the agent
                return json.loads(f.read(1 << 20).decode("utf-8"))
        except (OSError, UnicodeDecodeError) as e:
            raise tr.Bad("%s: %s" % (path, getattr(e, "strerror", None) or e))
        except ValueError as e:
            raise tr.Bad("%s is not JSON: %s" % (path, e))

    async def rm(self, call, args):
        if not args:
            raise Exit(2, "usage: tools rm NAME...")
        have = self.names()
        missing = [n for n in args if n not in have]
        if missing:
            raise Exit(1, "no tool %s (have %s)" % (", ".join(map(repr, missing)), ", ".join(have) or "none"))
        for n in args:
            self.drop(n)
        self.agent.store.mark_dirty()
        call.out("removed %s\n" % " ".join(args))
        return call.result({"ok": True, "status": "removed", "tools": self.names()})

    async def reset_cmd(self, call, args):
        if args:
            raise Exit(2, "usage: tools reset")
        changed = bool(self.added or self.removed)
        self.reset()
        if changed:
            self.agent.store.mark_dirty()
        call.out("tools: %s\n" % " ".join(self.names()))
        return call.result({"ok": True, "status": "reset", "tools": self.names()})


def attach(agent):
    t = Tools(agent)
    agent.reg.command("tools", t.run, usage=USAGE, about=ABOUT, away=AWAY)
    agent.reg.state("tools", t.state)
    agent.reg.saved("tools", t.dump, t.load)
    return t
