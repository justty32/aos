"""llm: see and change the brain's settings while running; the next call to the model uses them.
model, llm_url and api_key are core's settings (agent.settings); llm_timeout, context_window and the extra
request fields (temperature, ...) are kept here, in two layers: runtime (changed now) over save (read at start)."""
import json

from core.call import Exit
from core.settings import shown_url
from core.text import log
from parts._llm_util import (ABOUT, ABOUT_CORE, CORE, EXTRA, KEY, NAMES, OWN, parse,  # noqa: F401
                             show)


class Llm:
    def __init__(self, agent):
        self.agent = agent
        self.layers = {"runtime": {}, "save": {}}
        self.key_changed, self.started = False, False
        self.seen, self.base_timeout = None, None

    # ---- the values
    def own(self, name):
        """(value, layer) of one of OWN or EXTRA; (None, None) when unset."""
        for where in ("runtime", "save"):
            if name in self.layers[where]:
                return self.layers[where][name], where
        if name == "llm_timeout" and self._sync() is not None:
            return self.base_timeout, "start"
        return None, None

    def value(self, name):
        return self.own(name)[0]

    def extras(self):
        return {k: self.value(k) for k in EXTRA if self.value(k) is not None}

    def table(self, also=()):
        """[(name, shown value, layer, json value)] in the order of NAMES; extras only when set or in also."""
        s, rows = self.agent.settings, []
        for k in CORE:                          # user:password@ in llm_url shown as ***@
            v = shown_url(s.get(k)) if k == "llm_url" else s.get(k)
            rows.append((k, show(v), s.came(k) or "-", v))
        ks = s.key_state()                      # not set / sent / not sent (llm_url is not where it was given)
        has = ks != "not set"
        rows.append((KEY, {"sent": "(set, sent)", "not sent": "(set, not sent: other llm_url)"}.get(ks, "(not set)"),
                     ("runtime" if self.key_changed else "start") if has or self.key_changed else "-",
                     {"set": has, "sent": ks == "sent"}))
        for k in tuple(OWN) + tuple(EXTRA):
            v, where = self.own(k)
            if k in OWN or v is not None or k in also:
                rows.append((k, show(v), where or "-", v))
        return rows

    # ---- the brain
    def _sync(self):
        """Remember the timeout a (new) brain was made with, before it is changed here."""
        b = self.agent.brain
        if b is not None and b is not self.seen:
            self.seen, self.base_timeout = b, getattr(b, "timeout", None)
        return self.base_timeout

    def apply(self, data=None):
        """Before each call to the model: give the brain the timeout and the extra fields."""
        self._sync()
        b = self.agent.brain
        if hasattr(b, "timeout") and self.value("llm_timeout") is not None:
            b.timeout = self.value("llm_timeout")        # the start value again after rm
        if hasattr(b, "extra"):
            b.extra = self.extras()

    # ---- the commands
    async def ls(self, agent, call):
        flags, args = call.options(("-l", "--json"))
        if args:
            raise Exit(2, "no llm command %r (llm commands: ls, set, rm, reset)" % args[0])
        return self._print(call, self.table(), flags)

    def _print(self, call, rows, flags, fields=None):
        """The rows as text, or (--json) one JSON object {NAME: {"value", "from"}}."""
        obj = {r[0]: {"value": r[3], "from": None if r[2] == "-" else r[2]} for r in rows}
        if KEY in obj:
            obj[KEY] = dict(obj[KEY]["value"], **{"from": obj[KEY]["from"]})
        if "--json" in flags:
            text = json.dumps(obj, ensure_ascii=False) + "\n"
        else:
            about = lambda k: ABOUT_CORE.get(k) or (OWN.get(k) or EXTRA[k])[2]   # noqa: E731
            text = "".join("%s\t%s\t%s%s\n" % (r[0], r[1], r[2], "\t" + about(r[0]) if "-l" in flags else "")
                           for r in rows)
        call.out(text)
        return call.result(dict({"ok": True, "status": "ok", "settings": obj}, **(fields or {})))

    def _key_of(self, name):
        if name not in NAMES:
            raise Exit(2, "no setting %r; settings: %s" % (name, ", ".join(NAMES)))
        return name

    async def set(self, agent, call):
        try:
            return await self._set(call)
        except Exit:
            raise
        except Exception as e:                   # never let the arguments (a key) reach core's log
            log("llm set: %s" % type(e).__name__)
            raise Exit(1, "llm set failed: %s" % type(e).__name__)

    async def _set(self, call):
        _, args = call.options()
        if not args:
            raise Exit(2, "nothing to set; give KEY=VALUE (keys: %s)" % ", ".join(NAMES))
        core, own, key = {}, {}, None
        for a in args:
            name, eq, raw = a.partition("=")
            self._key_of(name)
            if not eq:
                raise Exit(2, "%s: give it as %s=VALUE" % (name, name))
            if name == KEY:
                key = raw
            elif name in CORE:
                if not raw:
                    raise Exit(2, "%s must be a non-empty string (llm rm %s drops the change)" % (name, name))
                core[name] = raw
            else:
                try:
                    own[name] = parse(name, raw)
                except ValueError as e:
                    raise Exit(2, str(e))
        if key == "-":
            key = await call.read_stdin()
            if key is None:
                raise Exit(2, "api_key=- reads the key from stdin, but there is none")
            key = key.strip()
        s = self.agent.settings
        before = s.key_state()
        items = list(core.items()) + ([(KEY, key or None)] if key is not None else [])
        try:                                             # llm_url before api_key, whatever the order given
            if items:
                s.set_many(items)
        except ValueError as e:
            what = ", ".join(["%s=%s" % (n, show(shown_url(v))) for n, v in core.items()]
                             + ([KEY] if key is not None else []))
            msg = str(e).replace(key, "***") if key else str(e)
            for v in core.values():                      # no user:password@ either
                msg = msg.replace(v, shown_url(v))
            raise Exit(1, "%s refused, nothing changed: %s" % (what, msg if core else "bad key"))
        if key is not None:
            self.key_changed = True
        self.layers["runtime"].update(own)
        if own:                                          # they go into the save (model etc.: core marks those)
            self.agent.store.mark_dirty()
        self.apply()
        changed = [n for n in NAMES if n in core or n in own or (n == KEY and key is not None)]
        log("llm: set %s" % ", ".join(changed))
        return self._print(call, [r for r in self.table() if r[0] in changed], set(),
                           self._key_note(call, before, key is not None, changed))

    def _key_note(self, call, before, gave_key, changed):
        """Say so (stderr, and "note") when this change made the key stop or start going to the model."""
        after, note = self.agent.settings.key_state(), None
        if before == "sent" and after == "not sent":
            note = ("llm_url changed: the API key is not sent to the new address (a key goes only to the llm_url "
                    "it was given for); to send it there: llm set api_key=-")
        elif before == "not sent" and after == "sent" and not gave_key:
            note = "the API key is sent again: llm_url is the address it was given for"
        if note:
            call.err("note: " + note + "\n")
            log("llm: " + note)
        return dict({"changed": changed}, **({"note": note} if note else {}))

    async def rm(self, agent, call):
        _, args = call.options()
        if not args:
            raise Exit(2, "nothing to drop; give the names (settings: %s)" % ", ".join(NAMES))
        names = [self._key_of(a) for a in args]
        return self._drop(call, names)

    async def reset(self, agent, call):
        _, args = call.options()
        if args:
            raise Exit(2, "reset takes no arguments")
        return self._drop(call, list(NAMES))

    def _drop(self, call, names):
        s = self.agent.settings
        before = s.key_state()
        try:
            for n in names:
                if n == KEY:
                    if self.key_changed:
                        s.unset(KEY)
                        self.key_changed = False
                elif n in CORE:
                    s.unset(n)
                else:
                    self.layers["runtime"].pop(n, None)
                    self.layers["save"].pop(n, None)
        except ValueError as e:
            raise Exit(1, "%s cannot go back to the value below: %s" % (n, e))
        if any(n not in CORE and n != KEY for n in names):
            self.agent.store.mark_dirty()
        self.apply()
        log("llm: dropped %s" % ", ".join(names))
        rows = [r for r in self.table(names) if r[0] in names]
        return self._print(call, rows, set(), self._key_note(call, before, False, names))

    # ---- the save
    def dump(self):
        return {**self.layers["save"], **self.layers["runtime"]} or None

    def load(self, value):
        """At start only: what an earlier run changed. A ctl load keeps the settings (as it does for model)."""
        if self.started:
            return
        good = {}
        for k, v in (value or {}).items() if isinstance(value, dict) else ():
            try:
                good[k] = parse(k, v if isinstance(v, str) else json.dumps(v))
            except (KeyError, ValueError, TypeError):
                log("llm: saved setting %r not usable; skipped" % k)
        self.layers["save"] = good

    def on_start(self, data):
        self.started = True
        self._sync()


def attach(agent):
    m = Llm(agent)
    for sub, run, away in (("ls", m.ls, "read"), ("set", m.set, "spool"), ("rm", m.rm, "spool"),
                           ("reset", m.reset, "spool")):
        usage = {"ls": "ls [-l] [--json]", "set": "set KEY=VALUE...", "rm": "rm KEY..."}.get(sub, sub)
        agent.reg.command("llm " + sub, run, usage=usage, about=ABOUT[sub], away=away, default=sub == "ls")
    agent.bus.on("brain_before", m.apply)
    agent.bus.on("start", m.on_start)
    agent.reg.saved("llm", m.dump, m.load)
    return m
