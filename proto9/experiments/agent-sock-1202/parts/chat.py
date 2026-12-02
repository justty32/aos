"""chat: one line, one message; each waits for its answer. The tool asks for the lines (a terminal: line editing;
otherwise its stdin), so chat needs a caller that answers prompts: the tool, or a program on the socket."""
from core.call import Exit, bad
from core.text import clean_str
from parts._listen_util import as_text, until

USAGE = """\
usage: chat [-v]
Talk to the agent: type a line, get the answer, again. Empty lines are skipped. Ends at end of input
(Ctrl-D, or the end of a pipe): exit 0, or 1 if a message failed. Lines may also come on stdin:
  printf 'hello\\nwhat now?\\n' | ./.aos/agent/use/chat
-v: progress on stderr (queued, started, each tool the agent calls)."""
ABOUT = """\
chat           talk line by line: each line is a message; prints each answer before the next
               prompt (-v: progress on stderr; lines may also come on stdin)"""
NOT_A_TOOL = ("chat needs a caller that answers prompts: run the tool (./.aos/agent/use/chat), or send "
              "{\"op\": \"chat\", \"args\": []} and answer each {\"prompt\"} line with {\"line\": TEXT} "
              "(or {\"eof\": true})")


class Chat:
    def __init__(self, call, verbose):
        self.call, self.verbose = call, verbose
        self.sent, self.failed = 0, 0

    def progress(self, event):
        if not self.verbose:
            return
        e = event.get("event")
        what = {"queued": "queued (position %s)" % event.get("position"), "started": "started",
                "tool": "tool %s" % event.get("name")}.get(e, e)
        self.call.send({"progress": event}, err="chat: #%s %s\n" % (event.get("id"), what))

    async def one(self, agent, text):
        """Queue one message and wait. -> False when chat must end (the caller left, the agent stops)."""
        call = self.call
        job, position = agent.loop.enqueue(text, "chat", watch=self.progress)
        self.sent += 1
        self.progress({"event": "queued", "id": job.id, "position": position})
        got = await until(agent, call, [job.done], None, "chat")
        if got == "gone":
            return False
        res = job.done.result()
        if res.get("ok"):
            call.send({"id": job.id, "status": res.get("status"), "answer": res.get("answer")},
                      out=as_text(res.get("answer")))
        else:
            self.failed += 1
            call.send({"id": job.id, "status": res.get("status"), "msg": res.get("msg")},
                      err="chat: error: #%d %s: %s\n" % (job.id, res.get("status"), res.get("msg")))
        await call.flush()
        return not agent.life.stopping

    def fields(self, status):
        return {"ok": not self.failed, "status": status, "sent": self.sent, "failed": self.failed}


async def chat(agent, call):
    flags, args = call.options(("-v",))
    if args:
        raise Exit(2, "chat takes no text; type the lines at its prompt (or give them on stdin)\n" + USAGE)
    if not call.generic or call.writer is None:
        raise bad(NOT_A_TOOL)
    c = Chat(call, "-v" in flags)
    status = "done"
    while True:
        line = await call.line("> ")
        if line is None:
            break
        if not line.strip():
            continue
        if not await c.one(agent, clean_str(line)):
            status = "stopped" if agent.life.stopping else "gone"
            break
    if c.failed:
        raise Exit(1, "%d of %d messages failed" % (c.failed, c.sent), dict(c.fields(status), error="Failed",
                                                                             msg="some messages failed"))
    return call.result(c.fields(status))


def attach(agent):
    agent.reg.command("chat", chat, usage=USAGE, about=ABOUT)
