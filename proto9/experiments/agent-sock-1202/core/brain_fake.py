"""An in-process scripted brain, for --brain echo and tests."""
import asyncio


class FakeBrain:
    """Script items: a message dict, an Exception (raised), or callable(messages, tools) -> one of those.
    Script empty: echo the last user message. A message dict may carry "usage" (kept as .usage, not returned)."""

    def __init__(self, script=None, delay=0.0):
        self.script, self.delay, self.calls, self.spawned = list(script or []), delay, [], 0
        self.usage = None

    def describe(self):
        return {"fake": True, "calls": len(self.calls)}

    async def __call__(self, messages, tools):
        self.calls.append([dict(m) for m in messages])
        self.usage = None
        if self.delay:
            await asyncio.sleep(self.delay)
        if not self.script:
            text = next((m["content"] for m in reversed(messages) if m.get("role") == "user"), "")
            return {"role": "assistant", "content": "echo: %s" % text}
        item = self.script.pop(0)
        if callable(item):
            item = item(messages, tools)
        if isinstance(item, BaseException):
            raise item
        item = dict(item)
        self.usage = item.pop("usage", None)
        return dict(item, role="assistant")
