"""The settings in layers: what was changed while running > option > --def > the save read at start >
environment > built-in. Each setting comes from the first layer that gives it. The API key is kept apart:
it can be set, never read back (not in layers(), the state, or a save)."""
import ctypes
import os

from core.definition import AUTOSAVE_MIN_S, autosave_ok
from core.text import text_of

FIELDS = ("name", "system", "model", "llm_url", "autosave")     # what a definition (and a save) settles
LAYERS = ("runtime", "option", "--def", "save", "environment", "built-in")
DEFAULT_NAME = "agent"
DEFAULT_SYSTEM = ("You are a helpful agent. You can run shell commands and read, write and edit files "
                  "with the tools given. Answer briefly.")
KEY = "api_key"

_libc = ctypes.CDLL(None, use_errno=True)


class Settings:
    def __init__(self, option=None, definition=None, builtin=None, api_key=None, env=None):
        if env is None:
            env = {"llm_url": os.environ.get("OPENAI_BASE_URL") or None,
                   "model": os.environ.get("AOS_AGENT_MODEL") or None}
        self._layers = {"runtime": {}, "option": dict(option or {}), "--def": dict(definition or {}), "save": {},
                        "environment": dict(env), "built-in": dict(builtin or {})}
        self._key = {"start": api_key, "runtime": None, "set": False}
        self._watchers = []

    # ---- reading
    def came(self, name):
        """The layer the setting comes from, or None."""
        return next((where for where in LAYERS if self._layers[where].get(name) is not None), None)

    def get(self, name):
        if name == KEY:
            raise KeyError("the API key can be set but not read")
        where = self.came(name)
        v = self._layers[where][name] if where else None
        if name == "autosave":
            return v or None                         # 0 = explicitly off
        if name == "name" and v is not None:
            return text_of(v).replace("\n", " ")     # bad bytes become U+FFFD
        return v

    def all(self):
        return {k: self.get(k) for k in FIELDS}

    def layers(self):
        """{name: {"value", "from", "layers": {layer: value}}} for every setting (never the key)."""
        return {k: {"value": self.get(k), "from": self.came(k),
                    "layers": {w: self._layers[w][k] for w in LAYERS if self._layers[w].get(k) is not None}}
                for k in FIELDS}

    def secret(self):
        """The API key, for core's brain only."""
        return self._key["runtime"] if self._key["set"] else self._key["start"]

    # ---- changing
    def use_save(self, d):
        """The save layer: the definition in the save read at start."""
        self._layers["save"] = {k: v for k, v in (d or {}).items() if k in FIELDS}

    def watch(self, fn):
        """fn(names) after a change; raising ValueError undoes the change (and set/unset/reset raise it)."""
        self._watchers.append(fn)

    def set(self, name, value):
        if name == KEY:
            if value is not None and not isinstance(value, str):
                raise ValueError("api_key must be a string")
            old = dict(self._key)
            self._key.update(runtime=value or None, set=True)
            return self._changed([KEY], lambda: self._key.update(old))
        self._check(name, value)
        rt = self._layers["runtime"]
        old = dict(rt)
        rt[name] = check_value(name, value)
        return self._changed([name], lambda: (rt.clear(), rt.update(old)))

    def unset(self, name):
        if name == KEY:
            old = dict(self._key)
            self._key.update(runtime=None, set=False)
            return self._changed([KEY], lambda: self._key.update(old))
        self._check(name, None)
        rt = self._layers["runtime"]
        old = dict(rt)
        rt.pop(name, None)
        return self._changed([name], lambda: (rt.clear(), rt.update(old)))

    def reset(self):
        """Drop every change made while running (the key too)."""
        rt, old, oldkey = self._layers["runtime"], dict(self._layers["runtime"]), dict(self._key)
        names = list(rt) + ([KEY] if self._key["set"] else [])
        rt.clear()
        self._key.update(runtime=None, set=False)
        return self._changed(names, lambda: (rt.update(old), self._key.update(oldkey)))

    @staticmethod
    def _check(name, value):
        if name not in FIELDS:
            raise ValueError("no setting %r (settings: %s, %s)" % (name, ", ".join(FIELDS), KEY))

    def _changed(self, names, undo):
        try:
            for fn in self._watchers:
                fn(names)
        except ValueError:
            undo()
            for fn in self._watchers:                # tell them it is back
                try:
                    fn(names)
                except ValueError:
                    pass
            raise


def check_value(name, value):
    """A value for the runtime layer, checked. autosave: seconds >= 1, or 0 / None / "off" = off."""
    if name == "autosave":
        if value in (None, 0, "off") or value is False:
            return 0
        if autosave_ok(value) is None:
            raise ValueError("autosave must be a number of seconds >= %g, or off" % AUTOSAVE_MIN_S)
        return float(value)
    if not isinstance(value, str) or not value:
        raise ValueError("%s must be a non-empty string" % name)
    return value


def take_api_key():
    """Read OPENAI_API_KEY once and remove it from this process's environment, so no child (the shell tool's
    commands) inherits it. Its bytes in the environment block the kernel shows as /proc/PID/environ are overwritten
    with '*' first (that block is not changed by unsetenv)."""
    key = os.environ.get("OPENAI_API_KEY")
    if key is None:
        return None
    try:
        env = ctypes.POINTER(ctypes.c_void_p).in_dll(_libc, "environ")
        prefix = b"OPENAI_API_KEY="
        i = 0
        while env[i]:
            entry = ctypes.string_at(env[i])
            if entry.startswith(prefix):
                ctypes.memset(env[i] + len(prefix), ord("*"), len(entry) - len(prefix))
            i += 1
    except (ValueError, AttributeError, OSError):
        pass
    os.environ.pop("OPENAI_API_KEY", None)
    return key or None
