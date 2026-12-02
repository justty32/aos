"""Events: parts listen with on(name, fn); core sends them with await emit(name, data).
A listener is a plain function or an async one, called as fn(data) in the order they were added. A listener that
raises costs one log line and nothing else, except for tool_before (it then blocks the tool call). Only tool_before
can be blocked: a listener returns {"block": "reason"}, the tool is not run, and the model gets the reason as the
tool's result."""
import asyncio
import inspect

from core.text import log, short

EVENTS = {
    "start": "the agent starts serving (after setup)",
    "queued": "a message was queued: id, text, who",
    "turn_start": "a turn begins: id, text",
    "brain_before": "before each model call: id, round (1, 2, ...)",
    "brain_after": "after each model call that answered: id, round, message, usage",
    "tool_before": "before each tool call: id, name, args (blockable)",
    "tool_after": "after each tool call: id, name, result",
    "turn_end": "a turn ended: id, status (done, failed status, cancelled, stopped), answer",
    "idle": "a turn ended and nothing is queued: id, status",
    "conv_changed": "the conversation was changed other than by a turn: who",
    "paused": "ctl pause closed the gate (loop.pause()): nothing",
    "resumed": "ctl resume opened the gate (loop.resume()): nothing",
    "stop": "shutting down, after the current turn ended: reason, reply (the ctl stop reply; add keys to it)",
}
BLOCKABLE = ("tool_before",)


class Bus:
    def __init__(self):
        self._on = {name: [] for name in EVENTS}

    def on(self, name, fn):
        if name not in EVENTS:
            raise ValueError("no event %r (events: %s)" % (name, ", ".join(EVENTS)))
        self._on[name].append(fn)
        return fn

    def off(self, name, fn):
        try:
            self._on[name].remove(fn)
        except (KeyError, ValueError):
            pass

    async def emit(self, name, data):
        """Call every listener. For tool_before: the first block reason (a string), else None."""
        block = None
        for fn in list(self._on.get(name, ())):
            try:
                r = fn(data)
                if inspect.isawaitable(r):
                    r = await r
            except asyncio.CancelledError:
                raise
            except Exception as e:
                who = getattr(fn, "__qualname__", fn)
                log("event %s: listener %s failed: %s" % (name, who, short(repr(e), 300)))
                if name in BLOCKABLE and block is None:      # fail closed: a check that broke is a no (review 4, L1)
                    block = "error: blocked: a %s listener failed (%s): %s" % (name, who, short(repr(e), 300))
                continue
            if name in BLOCKABLE and block is None and isinstance(r, dict) and r.get("block") is not None:
                block = str(r["block"])
        return block

    def emit_soon(self, name, data):
        """emit from code that cannot await (the listeners run soon, in order)."""
        if not self._on.get(name):
            return
        try:
            asyncio.get_running_loop()
        except RuntimeError:                         # not serving yet (setup): nobody to tell
            return
        asyncio.ensure_future(self.emit(name, data))
