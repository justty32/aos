"""say and ask: deliver a message (say: print its id once queued; ask: wait for the turn, print the answer).
say.in: every line is one message, like say."""
import json

from core.call import Exit, bad
from core.text import clean_str

SAY_USAGE = ("usage: say [-v] [--] TEXT...  (or TEXT on stdin)\n"
             "Deliver a message to the agent; prints its id once accepted.")
ASK_USAGE = ("usage: ask [-v] [--] TEXT...  (or TEXT on stdin)\n"
             "Deliver a message and wait for the agent's final answer; prints it. -v: progress lines on stderr.")
SAY_ABOUT = "say TEXT       deliver a message; prints its id once accepted"
ASK_ABOUT = """\
ask TEXT       deliver a message, wait, print the agent's final answer (from the work area:
               ./.aos/agent/use/ask "hello")
TEXT may also come on stdin. Options (-h, -v, --) only before the text."""


async def deliver(agent, call, wait):
    flags, args = call.options(("-v",))
    text = " ".join(args) if args else await call.read_stdin()
    if not isinstance(text, str) or not text.strip():
        if call.generic:
            raise Exit(2, "nothing to send\n" + call.cmd.usage)
        raise bad("\"text\" must be a non-empty string")
    verbose = "-v" in flags

    def progress(event):
        call.send(event, err=json.dumps(event, ensure_ascii=False) + "\n" if verbose else None)
    job, position = agent.loop.enqueue(clean_str(text), call.name, watch=progress if wait else None)
    if not wait:
        call.out("%s\n" % job.id)
        return call.result({"ok": True, "status": "queued", "id": job.id, "position": position})
    progress({"event": "queued", "id": job.id, "position": position})
    res = await job.done
    if res.get("ok"):
        answer = res.get("answer")
        if not isinstance(answer, str):
            answer = "" if answer is None else json.dumps(answer, ensure_ascii=False)
        call.out(answer if answer.endswith("\n") else answer + "\n")
    return call.result(res)


async def say(agent, call):
    return await deliver(agent, call, False)


async def ask(agent, call):
    return await deliver(agent, call, True)


def attach(agent):
    agent.reg.command("say", say, pipe=True, usage=SAY_USAGE, about=SAY_ABOUT, away="spool")
    agent.reg.command("ask", ask, usage=ASK_USAGE, about=ASK_ABOUT)
