"""ctl state, dump, cancel, stop, pause, resume; history.out (= ctl dump) and state.out (= ctl state)."""
import json

from core import flat
from core.call import Exit, bad

ABOUT = {
    "dump": "dump              print the conversation as JSONL on stdout; writes nothing",
    "state": ("state [--json]    print \"name: value\" lines (--json: one JSON line): aos_name, aos_pid, stage, rounds, paused, queue, turns, the work area\n"
              "                  (cwd in ctl state), agent_dir, proc_dir, save_dir, last_save, autosave, dirty,\n"
              "                  pipe counters. A turn may call the model any number of times; rounds is the count\n"
              "                  so far"),
    "cancel": ("cancel            abort the current turn (the queue goes on); prints \"cancelled turn N\",\n"
               "                  or \"turn N is being cancelled\" if it has not ended within 5 seconds. Stop a turn\n"
               "                  that does not end this way"),
    "stop": "stop              shut down (aborts the current turn; saves first only if autosave is on)",
    "pause": ("pause             let the step in progress (one model call or one tool) finish, then wait before\n"
              "                  the next; new messages still queue; cancel and stop still work"),
    "resume": "resume            go on after pause",
}
HISTORY_USAGE = "usage: history.out\nPrint the conversation as JSONL on stdout (same as ctl dump)."
STATE_USAGE = ("usage: state.out\nPrint what the agent is doing now, one \"name: value\" per line (same as ctl "
               "state).")
STATE_JSON_USAGE = "usage: state.json.out\nPrint one JSON line: what the agent is doing now (same as ctl state --json)."
HISTORY_ABOUT = "history.out    same as ctl dump; e.g. ./history.out >> history.jsonl (cat history.out shows the program)"
STATE_ABOUT = "state.out      same as ctl state"
STATE_JSON_ABOUT = "state.json.out same as ctl state --json"
SOCK_NOTE = """\
                  Example on the socket: printf '{"op": "ctl", "cmd": "state"}\\n' | nc -U sock"""


def no_args(call):
    if call.args:
        if call.cmd.sub:
            raise bad("%s %s takes no argument" % (call.name, call.cmd.sub))
        raise Exit(2, "no arguments expected\n" + call.cmd.usage)


async def state(agent, call):
    """Plain text "name: value" lines (the standard form, 12-03); --json gives the same data as one JSON line."""
    as_json = call.args == ["--json"]
    if not as_json:
        no_args(call)
    res = agent.snapshot()
    call.out(json.dumps(res, ensure_ascii=False) + "\n" if as_json else flat.text(res))
    return call.result(res)


async def state_json(agent, call):
    no_args(call)
    res = agent.snapshot()
    call.out(json.dumps(res, ensure_ascii=False) + "\n")
    return call.result(res)


async def dump(agent, call):
    no_args(call)
    records = list(agent.conv.records)
    try:
        for r in records:
            call.send({"dump": r}, out=json.dumps(r, ensure_ascii=False) + "\n")
            await call.flush()
    except (ConnectionError, RuntimeError, TimeoutError, OSError):
        call.finished = True                         # the caller went away: nothing more to send
        return 0
    return call.result({"ok": True, "status": "done", "lines": len(records)})


async def cancel(agent, call):
    no_args(call)
    res = await agent.loop.cancel()
    call.out(res["text"] + "\n")
    return call.result(res)


async def stop(agent, call):
    no_args(call)
    if call.piped:
        agent.life.begin_stop("%s stop" % (call.name + ".in"))
        return 0

    def answer(res):
        call.out("stopped" + (" (saved first)" if res.get("saved") else "") + "\n")
        return call.result(dict(res))
    await agent.life.stop_and_answer(call, "%s stop" % call.name, answer)
    return 0


async def pause(agent, call):
    no_args(call)
    text = ("paused: the step in progress finishes, the next waits (resume to go on)" if agent.loop.pause()
            else "already paused")
    call.out(text + "\n")
    return call.result({"ok": True, "status": "paused", "paused": True, "text": text})


async def resume(agent, call):
    no_args(call)
    text = "resumed" if agent.loop.resume() else "not paused"
    call.out(text + "\n")
    return call.result({"ok": True, "status": "resumed", "paused": False, "text": text})


def attach(agent):
    reg = agent.reg
    reg.command("ctl dump", dump, usage="dump", about=ABOUT["dump"], stopping=True, away="read")
    reg.command("ctl state", state, usage="state [--json]", about=ABOUT["state"] + "\n" + SOCK_NOTE, stopping=True)
    reg.command("ctl cancel", cancel, pipe=True, usage="cancel", about=ABOUT["cancel"])
    reg.command("ctl stop", stop, pipe=True, usage="stop", about=ABOUT["stop"], stopping=True)
    reg.command("ctl pause", pause, pipe=True, usage="pause", about=ABOUT["pause"], away="spool")
    reg.command("ctl resume", resume, pipe=True, usage="resume", about=ABOUT["resume"], away="spool")
    reg.command("history.out", dump, usage=HISTORY_USAGE, about=HISTORY_ABOUT, stopping=True, away="read")
    reg.command("state.out", state, usage=STATE_USAGE, about=STATE_ABOUT, stopping=True)
    reg.command("state.json.out", state_json, usage=STATE_JSON_USAGE, about=STATE_JSON_ABOUT, stopping=True)
