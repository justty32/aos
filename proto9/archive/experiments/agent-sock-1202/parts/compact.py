"""compact: have the model write a summary of the older turns and put it in their place (one user message marked
[agentd compact]); compact auto PCT does that by itself after a turn whose prompt took more than PCT% of the
context_window setting. Runs as internal work (agent.loop.exclusive): no turn runs meanwhile; ctl cancel stops it
and the conversation stays as it was. Replaced messages are gone unless --keep FILE."""
import asyncio

from core.call import Exit
from core.text import log, now, short
from parts import _convo as cv

KEEP_LAST = 2                             # turns left as they are, by default
AUTO_GAP = 3                              # turns after an auto compaction before auto may compact again
PIECE = 4000                              # characters of one message given to the summarizer
MARK = "[agentd compact]"
STAGE = "compacting"
USAGE = """\
usage: compact [--keep-last K] [--keep FILE] [INSTRUCTIONS...] | compact auto PCT [--keep-last K] | compact auto off
       | compact status
Have the model summarize all but the last K turns (default %d) into one message that replaces them.
INSTRUCTIONS go to the summarizer (e.g. what to keep). --keep FILE appends the replaced messages to FILE.
auto PCT: after each turn, compact when the model's last prompt took more than PCT%% of the context_window
setting (llm set context_window=N); after doing it, not again for %d turns.
status: the auto setting and the last compaction.""" % (KEEP_LAST, AUTO_GAP)
ABOUT = """\
compact [--keep-last K] [INSTRUCTIONS...]
               the model summarizes all but the last K turns (default 2) into one message that replaces them;
               ctl cancel stops it (nothing changes). compact auto PCT|off: do it by itself when the last
               prompt took more than PCT% of context_window. compact status: the setting and the last result"""
SUMMARIZER = (
    "You compress a conversation between a user and an AI agent (which can run tools) so the agent can go on "
    "without the full text. Write a summary that keeps every fact, name, number, path, decision, result and open "
    "task the agent may need later, and what the user asked to be remembered, exactly. Note which tools were used "
    "and what they found. Leave out chit-chat. Write plain text, in the conversation's language, no preamble.")


class Compact:
    def __init__(self, agent):
        self.agent = agent
        self.auto = None                  # percent, or None = off
        self.keep_last = KEEP_LAST        # for auto
        self.last = None                  # the last compaction's result
        self.pending = False              # an auto compaction is queued or running
        self.since_auto = None            # turns ended since the last auto compaction began (None: none yet)

    def window(self):
        """The context_window setting (parts/llm.py keeps it: llm set context_window=N), or None."""
        llm = self.agent.parts.get("llm")
        w = llm.value("context_window") if hasattr(llm, "value") else None
        return w if isinstance(w, int) and not isinstance(w, bool) and w > 0 else None

    # ---- the work
    async def compact(self, keep_last, instructions=None, keep=None, auto=False):
        """-> a result dict (ok, status, text, ...); the conversation changes only when ok and status compacted."""
        async def work():
            return await self._work(keep_last, instructions, keep)
        try:
            res = await self.agent.loop.exclusive(work, STAGE, cancellable=True)
        except asyncio.CancelledError:
            if asyncio.current_task().cancelling():
                raise
            res = {"ok": False, "status": "stopping" if self.agent.life.stopping else "cancelled",
                   "msg": "compaction cancelled; the conversation is unchanged"}
        except Exit as e:
            res = {"ok": False, "status": "error", "error": "Failed", "msg": e.msg}
        res.setdefault("text", res.get("msg"))
        self.last = dict(res, at=now(), auto=auto)
        log("compact%s: %s" % (" (auto)" if auto else "", res["text"]))
        return res

    async def _work(self, keep_last, instructions, keep):
        conv = self.agent.conv
        turns = conv.turns()
        n = len(turns) - keep_last
        if n <= 0 or (n == 1 and len(turns[0]["records"]) == 1 and MARK in cv.text_of(turns[0]["records"][0]["msg"])):
            return {"ok": True, "status": "nothing", "text": "nothing to compact: %d turn%s in memory, the last %d "
                    "are kept" % (len(turns), "" if len(turns) == 1 else "s", keep_last)}
        split = sum(len(t["records"]) for t in turns[:n])
        old = list(conv.records[:split])
        ask = "Summarize this conversation:\n\n" + transcript(old)
        if instructions:
            ask += "\n\nInstructions for the summary: " + instructions
        try:
            reply = await self.agent.brain([{"role": "system", "content": SUMMARIZER},
                                            {"role": "user", "content": ask}], [])
        except asyncio.CancelledError:
            raise
        except Exception as e:
            return {"ok": False, "status": "brain_error", "error": "BrainError",
                    "msg": "the model could not summarize (%s: %s); the conversation is unchanged"
                           % (type(e).__name__, short(e, 300))}
        summary = cv.text_of(reply if isinstance(reply, dict) else {}).strip()
        if not summary:
            return {"ok": False, "status": "brain_error", "error": "BrainError",
                    "msg": "the model's summary was empty; the conversation is unchanged"}
        if any(a is not b for a, b in zip(conv.records, old)) or len(conv.records) < split:
            return {"ok": False, "status": "error", "error": "Changed",
                    "msg": "the conversation changed meanwhile; it is left as it is"}
        before = conv.size()
        if keep is not None:
            cv.keep(keep[0], keep[1], old)
        first, lastt = turns[0]["turn"], turns[n - 1]["turn"]
        head = "%s Summary of the earlier conversation (turns %d-%d, %d messages), written when it was compacted at " \
               "%s:\n\n" % (MARK, first, lastt, split, now())
        conv.replace(0, split, [{"turn": lastt, "at": now(), "msg": {"role": "user", "content": head + summary}}],
                     "compact")
        after = conv.size()
        text = ("compacted %d turns (%d messages) into 1 summary message; kept the last %d turns; %d -> %d bytes"
                % (n, split, len(turns) - n, before["bytes"], after["bytes"]))
        return {"ok": True, "status": "compacted", "turns": n, "messages": split, "kept_turns": len(turns) - n,
                "bytes_before": before["bytes"], "bytes_after": after["bytes"], "summary_bytes": len(summary.encode()),
                "text": text}

    # ---- auto
    def on_turn_end(self, data):
        if self.since_auto is not None:
            self.since_auto += 1
            if self.since_auto < AUTO_GAP:    # a prompt bigger than the window even after one: not every turn
                return
        w, usage = self.window(), self.agent.loop.usage
        if self.auto is None or self.pending or w is None or data.get("status") != "done" or not isinstance(usage, dict):
            return
        used = usage.get("prompt_tokens", usage.get("input_tokens"))
        if not isinstance(used, (int, float)) or used * 100.0 / w <= self.auto:
            return
        if len(self.agent.conv.turns()) <= self.keep_last:
            return
        log("compact auto: the last prompt took %d of %d tokens (> %g%%); compacting" % (used, w, self.auto))
        self.pending, self.since_auto = True, 0
        asyncio.ensure_future(self._auto())

    async def _auto(self):
        try:
            await self.compact(self.keep_last, auto=True)
        finally:
            self.pending = False

    # ---- the command
    async def run(self, agent, call):
        opts, args, dash = cv.parse(call, valued=("--keep-last", "--keep"))
        k = cv.count(opts["--keep-last"], "--keep-last") if "--keep-last" in opts else None
        word = args[0] if args and not dash else None
        if word == "status" and len(args) == 1:
            text = self.status()
            call.out(text + "\n")
            return call.result(dict(self.state(), ok=True, status="ok", text=text))
        if word == "auto":
            return self.set_auto(call, args[1:], k)
        res = await self.compact(self.keep_last if k is None else k, " ".join(args).strip() or None,
                                 (call, opts["--keep"]) if "--keep" in opts else None)
        if res.get("ok"):
            call.out(res["text"] + "\n")
        return call.result(res)

    def set_auto(self, call, args, k):
        if "--keep-last" in args[:-1]:                         # compact auto PCT --keep-last K
            i = args.index("--keep-last")
            k, args = cv.count(args[i + 1], "--keep-last"), args[:i] + args[i + 2:]
        if len(args) != 1:
            raise Exit(2, "usage: compact auto PCT [--keep-last K] | compact auto off")
        if args[0] == "off":
            self.auto = None
        else:
            try:
                pct = float(args[0].rstrip("%"))
            except ValueError:
                pct = -1
            if not 0 < pct < 100:
                raise Exit(2, "PCT must be a number between 0 and 100 (or off), not %r" % args[0])
            if self.window() is None:
                return cv.refuse(call, "compact auto needs the context_window setting (the model's context size in "
                                       "tokens); set it first, e.g. llm set context_window=128000")
            self.auto = int(pct) if pct == int(pct) else pct
        if k is not None:
            self.keep_last = k
        self.agent.store.mark_dirty()
        text = self.status().split("\n")[0]
        call.out(text + "\n")
        return call.result(dict(self.state(), ok=True, status="ok", text=text))

    def status(self):
        w = self.window()
        auto = ("auto: off" if self.auto is None else "auto: at %g%% of context_window %s (keep the last %d turns)%s"
                % (self.auto, w, self.keep_last, "" if w else "; context_window is not set now, so it does nothing"))
        l = self.last
        return auto + "\n" + ("last: never" if l is None else "last: %s%s %s: %s" % (
            l["at"], " (auto)" if l["auto"] else "", l["status"], l["text"]))

    def state(self):
        return {"auto": self.auto, "keep_last": self.keep_last, "context_window": self.window(),
                "pending": self.pending, "turns_since_auto": self.since_auto, "running": self.agent.loop.stage == STAGE, "last": self.last}

    def dump(self):
        if self.auto is None and self.keep_last == KEEP_LAST:
            return None                   # the defaults: nothing in the save
        return {"auto": self.auto, "keep_last": self.keep_last}

    def load(self, v):
        v = v if isinstance(v, dict) else {}
        a, k = v.get("auto"), v.get("keep_last")
        self.auto = a if isinstance(a, (int, float)) and not isinstance(a, bool) and 0 < a < 100 else None
        self.keep_last = k if isinstance(k, int) and not isinstance(k, bool) and k >= 0 else KEEP_LAST


def transcript(records):
    """The messages as plain text for the summarizer (each one cut to PIECE characters)."""
    out = []
    for r in records:
        m = r["msg"]
        role = m.get("role")
        t = cv.text_of(m)
        if role == "tool":
            t = "[tool result for %s] %s" % (m.get("tool_call_id"), t)
        for c in m.get("tool_calls") or []:
            f = c.get("function") or {}
            t += "\n[calls tool %s with %s (id %s)]" % (f.get("name"), f.get("arguments"), c.get("id"))
        if len(t) > PIECE:
            t = t[:PIECE] + " [... %d more characters]" % (len(t) - PIECE)
        out.append("[turn %s] %s: %s" % (r["turn"], str(role).upper(), t.strip()))
    return "\n\n".join(out)


def attach(agent):
    c = Compact(agent)
    agent.reg.command("compact", c.run, usage=USAGE, about=ABOUT)
    agent.bus.on("turn_end", c.on_turn_end)
    agent.reg.state("compact", c.state)
    agent.reg.saved("compact", c.dump, c.load)
    return c
