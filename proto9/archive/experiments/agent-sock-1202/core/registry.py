"""The registry: what the parts add. Five kinds: commands (tools in use/ and ops on the socket), the model's
tools, fields of ctl state, things saved with the conversation; events are on the bus (core/events.py).
A command name with a space ("ctl save") is a subcommand: the tool is the first word, the second word picks it."""

AWAY = (None, "spool", "read")
AWAY_OTHER = "*"                 # in an away table: any other first argument, or none


def check_away(away):
    """away: one of AWAY, or a table {first argument: one of AWAY} with an optional "*" for the rest."""
    if isinstance(away, dict):
        if not away or not all(isinstance(k, str) and k and v in AWAY for k, v in away.items()):
            raise ValueError("an away table maps first arguments to one of %s" % ", ".join(map(str, AWAY)))
    elif away not in AWAY:
        raise ValueError("away must be one of %s, or a table of them" % ", ".join(map(str, AWAY)))


class Command:
    def __init__(self, name, run, pipe, usage, about, away, stopping, default=False):
        self.name, self.run, self.pipe, self.usage, self.about = name, run, pipe, usage, about
        self.away, self.stopping, self.default = away, stopping, default
        self.top, _, self.sub = name.partition(" ")

    def away_for(self, args):
        """What a tool does with these arguments while the agent is not running (None, "spool", "read")."""
        if not isinstance(self.away, dict):
            return self.away
        return self.away.get(args[0] if args else AWAY_OTHER, self.away.get(AWAY_OTHER))


def _insert(items, item, before, key):
    """Append, or put before the item whose key is `before` (when there is one)."""
    i = next((n for n, x in enumerate(items) if key(x) == before), None) if before else None
    items.insert(len(items) if i is None else i, item)


class Registry:
    def __init__(self):
        self._commands = []          # Command, in the order shown
        self._tools = []             # (definition, run)
        self._state = {}             # field -> fn() -> value
        self._saved = {}             # name -> (dump, load)

    # ---- the five kinds (the fifth, events, is agent.bus.on)
    def command(self, name, run, pipe=False, usage="", about="", away=None, stopping=False, before=None,
                default=False):
        """run: async def run(agent, call) -> exit code. pipe: lines of NAME.in run it too. usage: what -h
        prints (for a subcommand: its synopsis, e.g. "save [DIR]"). about: its lines in the description file.
        away: what a tool does while the agent is not running (None, "spool", "read"; or a table by the first
        argument, "*" for the rest: {"ls": "read", "*": "spool"}; stored only for now).
        stopping: also runs while the agent shuts down. before: listed before that command.
        default: (a subcommand) runs when the first argument is no subcommand's name (all arguments go to it)."""
        if not isinstance(name, str) or not name or len(name.split(" ")) > 2 or "/" in name or "\0" in name:
            raise ValueError("bad command name %r (one word, or two for a subcommand)" % (name,))
        check_away(away)
        if self.find(name) is not None:
            raise ValueError("command %r is registered twice" % name)
        c = Command(name, run, pipe, usage, about, away, stopping, default)
        if default and (not c.sub or self.default_sub(c.top) is not None):
            raise ValueError("default=True needs a subcommand, one per group (%r)" % name)
        if c.sub and any(x.name == c.top for x in self._commands) or \
                not c.sub and any(x.top == name and x.sub for x in self._commands):
            raise ValueError("%r is both a command and a group of subcommands" % c.top)
        _insert(self._commands, c, before, lambda x: x.name)
        return c

    def model_tool(self, definition, run, before=None):
        """definition: the OpenAI tool definition {"type": "function", "function": {"name", ...}}.
        run: async def run(agent, args) -> result string (args: the parsed JSON object)."""
        name = definition["function"]["name"]
        if self.tool(name) is not None:
            raise ValueError("model tool %r is registered twice" % name)
        _insert(self._tools, (definition, run), before, lambda x: x[0]["function"]["name"])

    def drop_tool(self, name):
        """Remove a model tool. -> its (definition, run), or None when there is none by that name."""
        i = next((n for n, (d, _) in enumerate(self._tools) if d["function"]["name"] == name), None)
        return None if i is None else self._tools.pop(i)

    def state(self, field, fn):
        """ctl state gets field: fn()."""
        if field in self._state:
            raise ValueError("state field %r is registered twice" % field)
        self._state[field] = fn

    def saved(self, name, dump, load):
        """dump() -> JSON value, put in the save (None: nothing to save, the name is left out);
        load(value) when a save is read (None when the save has no such name)."""
        if name in self._saved:
            raise ValueError("saved %r is registered twice" % name)
        self._saved[name] = (dump, load)

    # ---- reading
    def find(self, name):
        return next((c for c in self._commands if c.name == name), None)

    def tops(self):
        """Tool names: commands and groups of subcommands, in order."""
        return list(dict.fromkeys(c.top for c in self._commands))

    def default_sub(self, top):
        return next((c for c in self._commands if c.top == top and c.sub and c.default), None)

    def subs(self, top):
        return [c for c in self._commands if c.top == top and c.sub]

    def commands(self):
        return list(self._commands)

    def pipes(self):
        """Tool names that take lines from NAME.in."""
        return [t for t in self.tops() if any(c.pipe for c in self._commands if c.top == t)]

    def model_tools(self):
        return [d for d, _ in self._tools]

    def tool(self, name):
        return next((run for d, run in self._tools if d["function"]["name"] == name), None)

    def state_fields(self):
        return dict(self._state)

    def saved_items(self):
        return dict(self._saved)

    def group_usage(self, top):
        """'save [DIR], load [DIR], ...' for a group."""
        return ", ".join(c.usage or c.sub for c in self.subs(top))
