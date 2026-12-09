"""One turn: ask the model, run the tools it asks for, again, until it answers without tools. No limit on the
number of rounds: a turn that never ends is stopped with a cancel (or a stop). Tool results are strings;
errors start with "error: "."""
import json

from core.errors import BrainError, TurnFailed
from core.reply import normalize_reply
from core.text import clean, clean_str


async def run_turn(agent, job):
    loop, bus, conv = agent.loop, agent.bus, agent.conv
    await bus.emit("turn_start", {"id": job.id, "text": job.text})
    rnd = 0
    while True:
        await loop.gate()
        loop.rounds = rnd + 1
        loop.set_stage("thinking")
        await bus.emit("brain_before", {"id": job.id, "round": rnd + 1})
        messages = conv.messages(agent.settings.get("system"))
        brain = agent.brain                       # its usage is this call's even if llm set makes a new brain
        try:
            msg, calls = normalize_reply(clean(await brain(messages, agent.reg.model_tools())), job.id, rnd)
        except BrainError as e:
            raise TurnFailed("brain_error", str(e))
        loop.usage = getattr(brain, "usage", None)
        await bus.emit("brain_after", {"id": job.id, "round": rnd + 1, "message": msg, "usage": loop.usage})
        conv.record(job.id, msg)
        if not calls:
            return msg["content"]
        for call in calls:
            await loop.gate()
            name = call["function"]["name"]
            loop.set_stage("tool", name)
            job.notify({"event": "tool", "name": name})
            result = await run_tool(agent, job, name, call["function"]["arguments"])
            conv.record(job.id, {"role": "tool", "tool_call_id": call["id"], "content": clean_str(result)})
        rnd += 1


def parse_args(raw):
    """The model's arguments string -> (dict, None) or (None, error result)."""
    if isinstance(raw, str) and not raw.strip():
        raw = "{}"
    try:
        args = json.loads(raw) if isinstance(raw, str) else raw
    except (ValueError, RecursionError):
        return None, "error: arguments are not JSON"
    if not isinstance(args, dict):
        return None, "error: arguments must be a JSON object"
    return clean(args), None


async def run_tool(agent, job, name, raw):
    args, result = parse_args(raw)
    if args is not None:
        block = await agent.bus.emit("tool_before", {"id": job.id, "name": name, "args": args})
        if block is not None:
            result = block
        else:
            result = await call_tool(agent, name, args)
    await agent.bus.emit("tool_after", {"id": job.id, "name": name, "result": result})
    return result


async def call_tool(agent, name, args):
    run = agent.reg.tool(name)
    if run is None:
        have = ", ".join(d["function"]["name"] for d in agent.reg.model_tools())
        return "error: no such tool %r (have %s)" % (name, have)
    try:
        result = await run(agent, args)
        return result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
    except KeyError as e:
        return "error: %s needs the argument %s" % (name, e)
    except TypeError as e:
        return "error: bad arguments for %s: %s" % (name, e)
    except OSError as e:
        return "error: %s: %s" % (e.filename or name, e.strerror or e)
    except Exception as e:                        # whatever it is, the model hears about it; the turn goes on
        return "error: %s failed: %s: %s" % (name, type(e).__name__, e)
