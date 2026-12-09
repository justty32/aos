"""context: how much the conversation takes: turns, messages, bytes; the token counts the model reported for
its last reply; the context window (llm set context_window=TOKENS) and how much of it is used. Also in ctl state."""
import json

from core.call import Exit

USAGE = ("usage: context [--json]\n"
         "How much the conversation takes: turns, messages, bytes; the tokens the model reported for its last\n"
         "reply; the context window (llm set context_window=TOKENS) and the part of it used.")
ABOUT = "context [--json]  how much the conversation takes (turns, messages, bytes, tokens, % of the window)"
TOKENS = ("prompt_tokens", "completion_tokens", "total_tokens")


def numbers(agent):
    """{"turns", "messages", "bytes", "usage", "context_window", "used_tokens", "used_percent"}."""
    out = dict(agent.conv.size())
    raw = agent.loop.usage if isinstance(agent.loop.usage, dict) else None
    usage = {k: raw.get(k) for k in TOKENS if type(raw.get(k)) is int} if raw else None
    out["usage"] = usage or None
    llm = agent.parts.get("llm")
    window = llm.value("context_window") if hasattr(llm, "value") else None
    out["context_window"] = window
    used = None
    if usage:
        used = usage.get("total_tokens")
        if used is None and "prompt_tokens" in usage:
            used = usage["prompt_tokens"] + usage.get("completion_tokens", 0)
    out["used_tokens"] = used
    out["used_percent"] = round(100.0 * used / window, 1) if used is not None and window else None
    return out


def text(n):
    lines = ["turns\t%d" % n["turns"], "messages\t%d" % n["messages"], "bytes\t%d" % n["bytes"]]
    u = n["usage"]
    if u:
        lines.append("tokens\t" + ", ".join("%s %d" % (k.split("_")[0], u[k]) for k in TOKENS if k in u)
                     + " (the model's last reply)")
    else:
        lines.append("tokens\tnone yet (the model has not reported token counts since this agent started)")
    if n["context_window"]:
        lines.append("window\t%d tokens" % n["context_window"])
        if n["used_percent"] is not None:
            lines.append("used\t%s%% of the window (%d tokens)" % (n["used_percent"], n["used_tokens"]))
    else:
        lines.append("window\tunknown (set it with: llm set context_window=TOKENS)")
    return "".join(line + "\n" for line in lines)


async def run(agent, call):
    flags, args = call.options(("--json",))
    if args:
        raise Exit(2, "context takes no arguments\n" + USAGE)
    n = numbers(agent)
    call.out(json.dumps(n) + "\n" if "--json" in flags else text(n))
    return call.result(dict({"ok": True, "status": "ok"}, **n))


def attach(agent):
    agent.reg.command("context", run, usage=USAGE, about=ABOUT, away="read")
    agent.reg.state("context", lambda: numbers(agent))
