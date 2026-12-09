"""Shared by listen and chat: waiting for a turn (with a note when the agent is paused), the text of a turn,
an answer as printable text, one "== #N" block."""
import asyncio
import json


def as_text(x):
    """An answer (or a message's content) as text ending in a newline ("" for none)."""
    if x is None:
        return ""
    if not isinstance(x, str):
        x = json.dumps(x, ensure_ascii=False)
    return x if not x or x.endswith("\n") else x + "\n"


def question_of(conv, tid):
    """The message that started kept turn tid (its first user record), or None."""
    for r in conv.records:
        if r["turn"] == tid and r["msg"].get("role") == "user":
            c = r["msg"].get("content")
            return c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
    return None


def turn_of(agent, tid, res=None):
    """An ended turn as {"id", "status", "text", "answer"} (+ "msg" when it failed), or None if not known."""
    res = res or agent.loop.result(tid)
    text = question_of(agent.conv, tid)
    if res is None and text is None:
        return None
    res = res or {"ok": True, "status": "ended", "answer": agent.conv.answer_of(tid)}
    t = {"id": tid, "status": res.get("status"), "text": text, "answer": res.get("answer")}
    if not res.get("ok"):
        t["msg"] = res.get("msg") or agent.conv.answer_of(tid)
    return t


def block(t):
    """'== #N' (and the status when it did not end with an answer), '> ' before each line of the message,
    then the answer (or why there is none)."""
    head = "== #%d" % t["id"] if "msg" not in t else "== #%d (%s)" % (t["id"], t["status"])
    lines = (t["text"] or "").split("\n")
    asked = "".join("> %s\n" % line for line in lines)
    body = as_text(t["answer"]) if "msg" not in t else as_text("error: %s" % t["msg"])
    return head + "\n" + asked + body


def send_block(call, t, as_json, answer_only=False):
    """A turn on stdout: its block, just its answer (answer_only), or (as_json) one JSON line."""
    if as_json:
        call.out(json.dumps(t, ensure_ascii=False) + "\n")
    else:
        call.out(as_text(t["answer"]) if answer_only else block(t))


async def until(agent, call, waits, timeout, label):
    """Wait for the first of `waits` (futures; never cancelled here), the caller hanging up (generic callers)
    or the timeout. Notes on stderr each time the agent is paused meanwhile (the paused event).
    -> the future that finished, "gone" or "timeout"."""
    def note(_data=None):
        call.send({"paused": True}, err="%s: note: the agent is paused; turns wait until ctl resume\n" % label)
    if agent.loop.paused:
        note()
    agent.bus.on("paused", note)
    watch = set(waits) | ({call.gone} if call.generic else set())
    try:
        done, _ = await asyncio.wait(watch, timeout=timeout, return_when=asyncio.FIRST_COMPLETED)
    finally:
        agent.bus.off("paused", note)
    for w in waits:
        if w in done:
            return w
    return "gone" if done else "timeout"
