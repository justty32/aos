"""system: see and change the system prompt while running (core's setting "system"); the next call to the
model uses it. A change goes into the save with the rest of the definition."""
import json
import os

from core.call import Exit
from core.definition import MAX_DEF
from core.text import log
from parts.files import open_regular

ABOUT = {
    "get": "get [-l] [--json] print the system prompt in use (-l: and where it comes from, its size);\n"
           "                  system alone is system get (system -l, system --json too)",
    "set": "set [FILE | -]    use FILE's text as the system prompt from the next call to the model on\n"
           "                  (- or nothing: stdin; a relative FILE is taken from your directory); an empty\n"
           "                  one is refused",
    "reset": "reset             go back to the system prompt from the start (option, --def, save or built-in)"}


def info(agent):
    s = agent.settings
    text = s.get("system") or ""
    return {"from": s.came("system"), "chars": len(text), "bytes": len(text.encode("utf-8")),
            "lines": text.count("\n") + (1 if text and not text.endswith("\n") else 0)}


def read_file(path, shown):
    try:
        if os.path.isdir(path):
            raise IsADirectoryError(path)
        with os.fdopen(open_regular(path, os.O_RDONLY), "rb") as f:    # a FIFO must not block the agent
            data = f.read(MAX_DEF + 1)
    except IsADirectoryError:
        raise Exit(1, "%s is a directory" % shown)
    except OSError as e:
        raise Exit(1, "cannot read %s: %s" % (shown, e.strerror or e))
    if len(data) > MAX_DEF:
        raise Exit(1, "%s is larger than %d bytes" % (shown, MAX_DEF))
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise Exit(2, "%s is not UTF-8 text" % shown)


class System:
    def __init__(self, agent):
        self.agent = agent

    async def get(self, agent, call):
        flags, args = call.options(("-l", "--json"))
        if args:
            raise Exit(2, "no system command %r (system commands: get, set, reset)" % args[0])
        return self._print(call, flags)

    def _print(self, call, flags, fields=None):
        text, i = self.agent.settings.get("system") or "", info(self.agent)
        if "--json" in flags:
            out = json.dumps(dict(i, system=text), ensure_ascii=False) + "\n"
        else:
            out = "# from %s, %d characters, %d lines\n" % (i["from"], i["chars"], i["lines"]) if "-l" in flags else ""
            out += text if text.endswith("\n") else text + "\n"
        call.out(out)
        return call.result(dict({"ok": True, "status": "ok", "system": text}, **i, **(fields or {})))

    async def set(self, agent, call):
        _, args = call.options()
        if len(args) > 1:
            raise Exit(2, "set takes one FILE (or - for stdin); got %d arguments" % len(args))
        if args and args[0] != "-":
            if not args[0]:
                raise Exit(2, "the FILE name is empty")
            text, where = read_file(call.path(args[0]), args[0]), args[0]
        else:
            text, where = await call.read_stdin(), "stdin"
            if text is None:
                raise Exit(2, "no FILE and no stdin to read the system prompt from")
            if len(text.encode("utf-8")) > MAX_DEF:
                raise Exit(1, "the system prompt from stdin is larger than %d bytes" % MAX_DEF)
        if not text.strip():
            raise Exit(2, "the system prompt from %s is empty; nothing changed (system reset goes back to the "
                          "one from the start)" % where)
        try:
            self.agent.settings.set("system", text)
        except ValueError as e:
            raise Exit(1, "the system prompt was refused: %s" % e)
        i = info(self.agent)
        log("system prompt set from %s (%d characters)" % (where if where == "stdin" else os.path.basename(where),
                                                           i["chars"]))
        call.out("system prompt set: %d characters, %d lines; the next call to the model uses it\n"
                 % (i["chars"], i["lines"]))
        return call.result(dict({"ok": True, "status": "ok"}, **i))

    async def reset(self, agent, call):
        _, args = call.options()
        if args:
            raise Exit(2, "reset takes no arguments")
        s = self.agent.settings
        was = s.came("system") == "runtime"
        s.unset("system")
        i = info(self.agent)
        if was:
            log("system prompt reset (now from %s)" % i["from"])
        call.out("system prompt %s: from %s, %d characters\n" % ("reset" if was else "unchanged (not set while "
                                                                  "running)", i["from"], i["chars"]))
        return call.result(dict({"ok": True, "status": "ok", "changed": was}, **i))


def attach(agent):
    m = System(agent)
    for sub, run, away, usage in (("get", m.get, "read", "get [-l] [--json]"),
                                  ("set", m.set, "spool", "set [FILE | -]"), ("reset", m.reset, "spool", "reset")):
        agent.reg.command("system " + sub, run, usage=usage, about=ABOUT[sub], away=away, default=sub == "get")
    return m
