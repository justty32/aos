"""history: look at and change the conversation in memory (ls, rm, summarize, set). Changes are refused while a
turn runs or messages are queued; they never split a tool call from its results. What is removed or replaced is
gone unless the caller gives --keep FILE (then it is appended there as JSON lines, like ctl dump)."""
import json

from core.call import Exit
from core.text import jline, now
from parts import _convo as cv

SHOWN = 20                                # history ls without -a, -n or RANGE: the last this many
WIDTH = 100                               # characters of each message shown
USAGE = {"ls": "ls [-a | -n K | RANGE] [-l | --json]",
         "rm": "rm [--keep FILE] (RANGE | -n K)",
         "summarize": "summarize [--keep FILE] [--role ROLE] (RANGE | -n K) [TEXT]",
         "set": "set [--keep FILE] LINE [JSON]"}
ABOUT = {
    "ls": """\
ls [-a | -n K | RANGE] [-l | --json]
                  (also plain history) one line per message: line, turn, role, its start; tool calls show as
                  "calls NAME(ARGS)", tool results as "result of CALL_ID: ...". Default: the last 20 lines;
                  -a all, -n K the last K. RANGE: N, N-M, N- (lines) or tK, tK-tM, tK- (turns).
                  -l adds the time and the size in bytes; --json prints each record {"turn","at","msg"} as is""",
    "rm": """\
rm [--keep FILE] (RANGE | -n K)
                  remove those messages. A message with tool_calls and the tool results after it go
                  together: a range that cuts them apart is refused (the reply says which range would do)""",
    "summarize": """\
summarize [--keep FILE] [--role ROLE] (RANGE | -n K) [TEXT]
                  replace those messages with one message saying TEXT (or stdin); ROLE: user (default),
                  assistant or system""",
    "set": """\
set [--keep FILE] LINE [JSON]
                  replace one message with JSON (or stdin): an OpenAI chat message. It is checked: a tool result
                  stays a result of the same call, a message with tool_calls keeps the same call ids, others
                  get neither
                  Changes are refused (busy) while a turn runs or messages are queued; they mark the
                  conversation unsaved. --keep FILE appends what was removed or replaced to FILE (relative to
                  your directory); without it, it is gone""",
}


def busy(agent, call):
    lp = agent.loop
    if not lp.busy():
        return None
    return cv.refuse(call, "a turn is running or messages are queued (current %s, queued %d); change the history "
                           "only when idle (wait, or ctl cancel)" % (lp.current.id if lp.current else None,
                                                                     len(lp.queue)), "busy")


def target(opts, args, records, what):
    """-n K or RANGE (exactly one) -> (start, end, the arguments after it)."""
    if "-n" in opts:
        if not records:
            raise Exit(1, "the conversation is empty")
        start, end = cv.last(cv.count(opts["-n"], "-n", 1), records)
        return start, end, args
    if not args:
        raise Exit(2, "%s needs RANGE or -n K\nusage: history %s" % (what, USAGE[what]))
    start, end = cv.parse_range(args[0], records)
    return start, end, args[1:]


async def ls(agent, call):
    opts, args, _ = cv.parse(call, flags=("-a", "-l", "--json"), valued=("-n",))
    records = list(agent.conv.records)
    if len(args) > 1 or sum(1 for x in ("-a" in opts, "-n" in opts, bool(args)) if x) > 1:
        raise Exit(2, "give at most one of -a, -n K, RANGE\nusage: history %s" % USAGE["ls"])
    if args:
        try:
            start, end = cv.parse_range(args[0], records)
        except Exit as e:
            e.msg += " (history commands: ls, rm, summarize, set)"
            raise
    elif "-a" in opts:
        start, end = 0, len(records)
    else:
        start, end = cv.last(cv.count(opts["-n"], "-n", 1) if "-n" in opts else SHOWN, records)
        if start and "-n" not in opts:
            call.err("history: note: lines 1-%d not shown; -a shows all\n" % start)
    for i in range(start, end):
        r = records[i]
        if "--json" in opts:
            text = json.dumps(r, ensure_ascii=False)
        else:
            m = r["msg"]
            more = "%s %6dB  " % (r.get("at"), len(jline(r))) if "-l" in opts else ""
            text = "%4d  t%-4d %s%-9s  %s" % (i + 1, r["turn"], more, m.get("role"), cv.preview(m, WIDTH))
        call.out(text + "\n")
        await call.flush()
    return call.result({"ok": True, "status": "ok", "shown": end - start, "messages": len(records)})


async def rm(agent, call):
    opts, args, _ = cv.parse(call, valued=("--keep", "-n"))
    seen = list(agent.conv.records)
    start, end, rest = target(opts, args, seen, "rm")
    if rest:
        raise Exit(2, "rm takes one RANGE\nusage: history %s" % USAGE["rm"])
    return change(agent, call, seen, start, end, [], opts.get("--keep"), "removed")


async def summarize(agent, call):
    opts, args, _ = cv.parse(call, valued=("--keep", "-n", "--role"))
    role = opts.get("--role", "user")
    if role not in ("user", "assistant", "system"):
        raise Exit(2, "--role must be user, assistant or system, not %r" % role)
    seen = list(agent.conv.records)
    start, end, rest = target(opts, args, seen, "summarize")
    text = " ".join(rest) if rest else await call.read_stdin()
    if not text or not text.strip():
        raise Exit(2, "summarize needs TEXT (after the range, or on stdin)\nusage: history %s" % USAGE["summarize"])
    rec = {"turn": seen[start]["turn"], "at": now(), "msg": {"role": role, "content": text.strip()}}
    return change(agent, call, seen, start, end, [rec], opts.get("--keep"), "summarized")


async def set_(agent, call):
    opts, args, _ = cv.parse(call, valued=("--keep",))
    seen = list(agent.conv.records)
    if not args:
        raise Exit(2, "set needs LINE\nusage: history %s" % USAGE["set"])
    i = cv.count(args[0], "LINE", 1) - 1
    if i >= len(seen):
        raise Exit(1, "there is no line %d (the conversation has %d)" % (i + 1, len(seen)))
    raw = " ".join(args[1:]) if args[1:] else await call.read_stdin()
    if not raw or not raw.strip():
        raise Exit(2, "set needs JSON (after LINE, or on stdin)\nusage: history %s" % USAGE["set"])
    try:
        msg = json.loads(raw)
    except (ValueError, RecursionError) as e:
        return cv.refuse(call, "not JSON: %s" % e)
    why = cv.check_msg(msg) or fits(seen[i]["msg"], msg)
    if why:
        return cv.refuse(call, "line %d not changed: %s" % (i + 1, why))
    rec = {"turn": seen[i]["turn"], "at": now(), "msg": msg}
    return change(agent, call, seen, i, i + 1, [rec], opts.get("--keep"), "replaced", whole=False)


def fits(old, new):
    """None, or why new cannot take old's place next to the messages around it."""
    if old.get("role") == "tool":
        if new.get("role") != "tool" or new.get("tool_call_id") != old.get("tool_call_id"):
            return "it is the result of tool call %s; the new one must be a tool message with that tool_call_id" \
                   % old.get("tool_call_id")
    elif cv.call_ids(old):
        if cv.call_ids(new) != cv.call_ids(old):
            return ("it calls tools (ids %s) whose results follow it; the new one must keep tool_calls with those "
                    "ids in that order (or remove the whole group with history rm)" % ", ".join(cv.call_ids(old)))
    elif new.get("role") == "tool" or new.get("tool_calls"):
        return "a tool result or a message with tool_calls fits only where one was"
    return None


def change(agent, call, seen, start, end, new, keep_path, verb, whole=True):
    """Check, keep, then replace records[start:end] (all at once, between turns). seen: the records the range
    was taken from (a change meanwhile, e.g. a turn that ended, refuses it). -> the exit code."""
    refused = busy(agent, call)
    if refused is not None:
        return refused
    conv = agent.conv
    if len(conv.records) != len(seen) or any(a is not b for a, b in zip(conv.records, seen)):
        return cv.refuse(call, "the conversation changed while this was being read; nothing changed, try again")
    why = whole and cv.check_span(conv.records, start, end)        # set checks with fits() instead
    if why:
        return cv.refuse(call, why)
    old = conv.records[start:end]
    before = conv.size()["bytes"]
    cv.keep(call, keep_path, old)
    conv.replace(start, end, new, "history " + call.cmd.sub)
    turns = sorted({r["turn"] for r in old})
    text = "%s %s (%d message%s of turn%s %s); %d messages left, %d -> %d bytes%s" % (
        verb, cv.lines(start, end), len(old), "" if len(old) == 1 else "s", "" if len(turns) == 1 else "s",
        ", ".join(map(str, turns)), len(conv.records), before, conv.size()["bytes"],
        "; kept in %s" % keep_path if keep_path else "")
    call.out(text + "\n")
    return call.result({"ok": True, "status": verb, "removed": len(old), "added": len(new),
                        "messages": len(conv.records), "bytes_before": before, "bytes_after": conv.size()["bytes"],
                        "kept": call.path(keep_path) if keep_path else None, "text": text})


def attach(agent):
    reg = agent.reg
    reg.command("history ls", ls, usage=USAGE["ls"], about=ABOUT["ls"], away="read", default=True)
    reg.command("history rm", rm, usage=USAGE["rm"], about=ABOUT["rm"])
    reg.command("history summarize", summarize, usage=USAGE["summarize"], about=ABOUT["summarize"])
    reg.command("history set", set_, usage=USAGE["set"], about=ABOUT["set"])
