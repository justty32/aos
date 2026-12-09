"""ctl save, load, autosave; the autosave timer (one timer, only while autosave is on and something is unsaved)
and the save on a clean stop. The save file itself is core's (core/store.py, core/savefile.py)."""
from core.call import Exit, bad
from core.definition import parse_autosave
from core.dispatch import usage_of
from core.errors import SaveError
from core.savefile import SAVE_NAME
from core.text import log, os_error

AUTOSAVE_BACKOFF_MAX_S = 600.0            # after failed saves the next try waits up to this long
ABOUT = {
    "save": """\
save [DIR]        write saved.jsonl into DIR now; without DIR into the default save directory
                  (the work area's .aos/agent/ unless the agent was started with --save-dir; save_dir in ctl state).
                  A missing DIR is made (owner only; its parent must exist). Saving to another
                  DIR is a copy: autosave still writes to the default one, and only a save to
                  the default one counts for dirty""",
    "load": """\
load [DIR]        replace the conversation in memory with the one saved in DIR (default: the
                  default save directory), autosave setting included (name, system prompt
                  and model stay); unsaved turns are discarded. Refused (busy) while a turn
                  runs or messages are queued.
                  A bad save changes nothing. After a load from another DIR, dirty is true
                  DIR: the rest of the line, spaces included. With the ctl tool a relative DIR is taken from
                  your current directory; on ctl.in and the socket, from the agent's cwd. ~ is not expanded.
                  DIR must not be a symbolic link (as its last part), must be yours and not writable by others.
                  Saved file (exists only after a save): saved.jsonl in a save directory. First line: settings
                  {"aos_agent_save": 2, "next_id", "def": {"name", "system", "model", "llm_url", "autosave"},
                  "parts": {...}, ...} (the definition; never the API key); then one line per message
                  {"turn", "at", "msg"} (msg is an OpenAI-shaped chat message). Started with neither --def nor
                  --load (nor --no-load), the agent reads the default save directory's file, and the definition
                  in it brings back the same agent. Other save formats are refused. A turn that failed or was
                  cancelled keeps what it did, followed by a note from agentd saying why it ended. ctl dump prints
                  the same message lines without the settings line.""",
    "autosave": """\
autosave SECONDS  save to the default save directory every SECONDS (at least 1), but only when
                  there is something new; after a failed save the wait doubles each time, up to
                  10 minutes
autosave off      stop saving by itself""",
}


class Saver:
    """This agent's autosave timer and the save commands."""

    def __init__(self, agent):
        self.agent, self.store = agent, agent.store
        self.handle = None           # the autosave timer, when armed
        self.failing = 0             # failed saves in a row; the timer backs off while > 0
        self.autosaves = 0

    def period(self):
        return self.agent.settings.get("autosave")

    def delay(self):
        """The autosave period; after failed saves it doubles each time, up to AUTOSAVE_BACKOFF_MAX_S."""
        if not self.failing:
            return self.period()
        return max(self.period(), min(self.period() * 2 ** min(self.failing, 30), AUTOSAVE_BACKOFF_MAX_S))

    def arm(self, *_):
        life = self.agent.life
        if self.period() and self.store.dirty and self.handle is None and not life.stopping and life.loop:
            self.handle = life.loop.call_later(self.delay(), self.fire)

    def cancel(self):
        if self.handle is not None:
            self.handle.cancel()
            self.handle = None

    def fire(self):
        self.handle = None
        if self.store.dirty and self.try_save("autosave").get("ok"):
            self.autosaves += 1

    def try_save(self, why, path=None):
        try:
            res, default = self.store.save(path)
        except Exception as e:
            self.store.save_errors += 1
            if path is None:                             # the default save directory: autosave backs off
                self.failing += 1
                self.arm()                               # still dirty: try again later, waiting longer each time
            msg = os_error(e) if isinstance(e, OSError) else str(e)
            log("%s failed: %s%s" % (why, msg, "; next autosave try in %g s" % self.delay()
                                     if path is None and self.handle is not None else ""))
            return {"ok": False, "status": "save_failed", "error": "SaveFailed", "msg": msg}
        if default:
            self.failing = 0
            self.cancel()
        return res

    def on_settings(self, names):
        if "autosave" in names:
            self.cancel()
            self.arm()

    def on_stop(self, data):
        self.cancel()
        saved = False
        if self.period() and self.store.dirty:          # autosave on: do not lose the last period on a clean stop
            saved = bool(self.try_save("final autosave").get("ok"))
            self.cancel()
        data["reply"]["saved"] = saved

    # ---- commands
    def where(self, call):
        """The DIR argument (the rest, spaces included) as an absolute path, or None."""
        if not call.args:
            return None
        path = " ".join(call.args).strip()
        if not path:
            raise Exit(2, "empty directory name\n" + usage_of(self.agent.reg, call.name, full=False))
        return call.path(path)

    async def save(self, agent, call):
        res = self.try_save("save from %s.in" % call.name if call.piped else "save", self.where(call))
        if res.get("ok"):
            call.out(res["text"] + "\n")
        return call.result(res)

    async def load(self, agent, call):
        path = self.where(call)
        lp = agent.loop
        if lp.busy():
            return call.result({
                "ok": False, "status": "busy", "error": "Busy",
                "msg": "a turn is running or messages are queued (current %s, queued %d); load only when idle "
                       "(wait, or ctl cancel)" % (lp.current.id if lp.current else None, len(lp.queue))})
        try:
            got, default, shown = self.store.read(path)
        except FileNotFoundError as e:
            return call.result({"ok": False, "status": "load_failed", "error": "LoadFailed",
                                "msg": "there is no save in %s (no %s); nothing changed" % (e.args[0], SAVE_NAME)})
        except (SaveError, OSError) as e:
            return call.result({"ok": False, "status": "load_failed", "error": "LoadFailed",
                                "msg": "%s; nothing changed" % (e if isinstance(e, SaveError) else os_error(e))})
        conv = agent.conv
        replaced, discarded = conv.count, self.store.dirty
        self.cancel()
        self.failing = 0
        agent.settings.set("autosave", got["autosave"] or 0)   # before take(): it marks dirty; take settles it
        unknown = self.store.take(got, default, who="load")
        self.arm()
        log("loaded %d turns (%d messages) from %s; %d turns replaced" % (conv.count, len(conv.records), shown,
                                                                         replaced))
        auto = self.period()
        text = "loaded %d turns from %s; replaced the %d turns that were in memory%s; autosave %s%s%s" % (
            conv.count, shown, replaced, " (unsaved ones discarded)" if discarded else "",
            "every %g s" % auto if auto else "off",
            "" if default else "; not in the default save directory yet (dirty)",
            "; skipped saved state of parts that are not here: %s" % ", ".join(sorted(unknown)) if unknown else "")
        call.out(text + "\n")
        return call.result({"ok": True, "status": "loaded", "file": shown, "turns": conv.count,
                            "messages": len(conv.records), "replaced_turns": replaced, "discarded_unsaved": discarded,
                            "autosave": auto, "dirty": self.store.dirty, "text": text})

    async def autosave(self, agent, call):
        words = " ".join(call.args).split()
        if len(words) != 1:
            raise bad("usage: autosave SECONDS|off")
        try:
            secs = parse_autosave(words[0])
        except ValueError as e:
            raise bad(str(e))
        agent.settings.set("autosave", secs or 0)
        text = "autosave every %g s (only when there is something new)" % secs if secs else "autosave off"
        call.out(text + "\n")
        return call.result({"ok": True, "status": "ok", "autosave": secs, "text": text})


def attach(agent):
    s = Saver(agent)
    reg = agent.reg
    reg.command("ctl save", s.save, pipe=True, usage="save [DIR]", about=ABOUT["save"], before="ctl dump",
                away="spool")
    reg.command("ctl load", s.load, pipe=True, usage="load [DIR]", about=ABOUT["load"], before="ctl dump")
    reg.command("ctl autosave", s.autosave, pipe=True, usage="autosave SECONDS|off", about=ABOUT["autosave"],
                before="ctl pause", away="spool")
    reg.state("autosave", s.period)
    reg.state("autosaves", lambda: s.autosaves)
    for event in ("start", "turn_end", "conv_changed"):
        agent.bus.on(event, s.arm)
    agent.bus.on("stop", s.on_stop)
    agent.store.on_dirty.append(s.arm)          # a change while idle is saved too, not only after the next turn
    agent.settings.watch(s.on_settings)
    return s
