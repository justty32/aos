"""The settings in layers: what was changed while running > option > --def > the save read at start >
environment > built-in. Each setting comes from the first layer that gives it. The API key is kept apart:
it can be set, never read back (not in layers(), the state, or a save). It goes only to an address that was
said where the key was given (review 3, M2): the start key to the --llm-url address, else to $OPENAI_BASE_URL's; an
address from a save or --def gets it only if it is that same address; a key set while running goes to the address
in effect then. An address changed later without giving the key again does not get it."""
import ctypes
import os
import urllib.parse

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
        self._key = {"start": api_key, "runtime": None, "set": False, "to": None}   # to: where the runtime key goes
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

    def _key_and_place(self):
        """(the key in effect, the address (compared form) it may be sent to)."""
        if self._key["set"]:
            return self._key["runtime"], self._key["to"]
        said = self._layers["option"].get("llm_url") or self._layers["environment"].get("llm_url")
        return self._key["start"], same_url(said)

    def secret(self):
        """The API key, for core's brain only; None when the address in effect is not where it may go."""
        key, to = self._key_and_place()
        return key if key and to is not None and same_url(self.get("llm_url")) == to else None

    def key_state(self):
        """"not set", "sent" (the next call to the model carries it) or "not sent" (the address in effect is not
        where it was given). Never the key itself."""
        if not self._key_and_place()[0]:
            return "not set"
        return "sent" if self.secret() else "not sent"

    def key_withheld(self):
        """None, or a line saying why the key in effect is not sent to the address in effect (for stderr)."""
        key, _ = self._key_and_place()
        url = self.get("llm_url")
        if not key or not url or self.secret():
            return None
        where, env = self.came("llm_url"), self._layers["environment"].get("llm_url")
        if self._key["set"] or where == "runtime":
            why = "llm_url was changed while running and api_key was not given again; set api_key again to send it"
        else:
            why = ("it differs from OPENAI_BASE_URL (%s)" % shown_url(env)) if env else "OPENAI_BASE_URL is not set"
            why += "; to send it there, say so with --llm-url %s" % shown_url(url)
        return "not sending the API key to %s (llm_url from %s): %s" % (shown_url(url), where, why)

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
            self._key.update(runtime=value or None, set=True, to=same_url(self.get("llm_url")))
            return self._changed([KEY], lambda: self._key.update(old))
        self._check(name, value)
        rt = self._layers["runtime"]
        old = dict(rt)
        rt[name] = check_value(name, value)
        return self._changed([name], lambda: (rt.clear(), rt.update(old)))

    def set_many(self, items):
        """Set several at once, all or none, telling the watchers once. The others first and api_key last,
        whatever the order given, so a key given together with llm_url is bound to that new address."""
        items = list(items.items() if isinstance(items, dict) else items)
        rt, old, oldkey = self._layers["runtime"], dict(self._layers["runtime"]), dict(self._key)

        def undo():
            rt.clear()
            rt.update(old)
            self._key.update(oldkey)
        try:
            for name, value in [i for i in items if i[0] != KEY]:
                self._check(name, value)
                rt[name] = check_value(name, value)
            for _, value in [i for i in items if i[0] == KEY]:
                if value is not None and not isinstance(value, str):
                    raise ValueError("api_key must be a string")
                self._key.update(runtime=value or None, set=True, to=same_url(self.get("llm_url")))
        except ValueError:
            undo()
            raise
        return self._changed([i[0] for i in items], undo)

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


def same_url(u):
    """An address in the form used to compare two: scheme and host in lower case, the default port and trailing
    slashes dropped, user:password@ dropped (the save drops it too, so a key given with it still goes to the same
    scheme, host, port, path and query after a restart: review 4, L8). None for None."""
    if not u:
        return None
    u = u.strip()
    try:
        p = urllib.parse.urlsplit(u)
        host, port = (p.hostname or ""), p.port
    except ValueError:
        return u.rstrip("/")
    scheme = p.scheme.lower()
    if port == {"http": 80, "https": 443}.get(scheme):
        port = None
    netloc = ("[%s]" % host if ":" in host else host) + (":%d" % port if port else "")
    return urllib.parse.urlunsplit((scheme, netloc, p.path.rstrip("/"), p.query, ""))


def without_userinfo(u, mask=""):
    """The address with user:password@ replaced by mask (mask "***" -> ***@HOST; "" -> HOST)."""
    if not isinstance(u, str) or "@" not in u:
        return u
    try:
        p = urllib.parse.urlsplit(u)
    except ValueError:
        return u
    if "@" not in p.netloc:
        return u
    return urllib.parse.urlunsplit(p._replace(netloc=(mask + "@" if mask else "") + p.netloc.rpartition("@")[2]))


def shown_url(u):
    """The address with user:password@ shown as ***@; also when it does not parse as one (no scheme, a bad
    [IPv6] host): then whatever comes before the last @ of the part before the first / is masked."""
    s = without_userinfo(u, "***")
    if not isinstance(s, str) or s != u or "@" not in s:
        return s
    scheme, sep, rest = s.partition("://")
    if not sep or "/" in scheme or "@" in scheme:
        scheme, sep, rest = "", "", s
    auth, slash, path = rest.partition("/")
    if "@" not in auth:
        return s
    return scheme + sep + "***@" + auth.rpartition("@")[2] + slash + path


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
