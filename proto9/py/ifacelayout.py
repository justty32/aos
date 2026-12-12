# ifacelayout: the reading half of iface-check -- an interface folder's .aosm, the iface meta it points to and its "layout" (iface rule 5), the folder's entry (rule 4), its members, and whether a target name is callable; runs nothing.
"""Not a program: imported by iface-check (same folder). Interface side (A) only, plus a look at target files that
calls nothing (iface-check rule 12: only file types and the x bit are looked at).

A folder of the interface is read in one of two ways:
  with an entry (A/.iface, else A/.exec; rule 4): only the entry runs; its .aosm is read leniently (a bad one, or a
    meta it points to, is one warning line: "a folder with an entry runs only its entry", iface rule 5).
  without an entry (rule 5): its .aosm must be a JSON object; "meta": {"iface": PATH} points to the iface meta of
    this one level; that meta's "layout" says which names are optional, required, callable, and what to do with the
    other names ("others"). Anything written wrong there is Broken: the answer is "error: ...", exit 2."""
import json, os, stat

FIT, NOFIT, CANT = 0, 1, 2
ENTRIES = (".iface", ".exec")              # iface rule 4's order
AOSM = ".aosm"
MISSING = "missing"
WANT_DIR, WANT_FILE = "is a file, want a folder", "is a folder, want a file"
NOT_ALLOWED = "not allowed (not in the interface)"
NOT_CALLABLE = "not callable (want an executable file, or a folder with .exec, .sock, or .in and .out)"
JSON_MAX = 1 << 20                         # a .aosm or a meta past 1 MiB is not read
LAYOUT_KEYS = ("all_optional", "optional", "required", "others", "callable")


class Broken(Exception):
    """The interface is written wrong, or the answer cannot be told: "error: ...", exit 2."""


def kind(path):
    """Target side: 'd' folder, '-' anything else that is there (FIFO and socket too), None not there. Links followed."""
    try: return "d" if stat.S_ISDIR(os.stat(path).st_mode) else "-"
    except OSError: return None


def a_stat(path):
    """Interface side: os.stat following links; None when not there; Broken on a broken link or a link loop."""
    try: return os.stat(path)
    except (FileNotFoundError, NotADirectoryError):
        if os.path.lexists(path): raise Broken("%s: broken link" % path)
        return None
    except OSError as e: raise Broken("%s: %s" % (path, e.strerror))


def read_json(p, what):
    """A plain file holding one JSON object (UTF-8, at most 1 MiB); Broken saying what is wrong with it."""
    try: st = os.stat(p)
    except OSError: raise Broken("%s: %s is not there" % (p, what))
    if not stat.S_ISREG(st.st_mode): raise Broken("%s: %s is not a plain file" % (p, what))   # a FIFO is never opened
    try:
        with open(p, "rb") as fh: raw = fh.read(JSON_MAX + 1)
    except OSError as e: raise Broken("%s: cannot read %s: %s" % (p, what, e.strerror))
    if len(raw) > JSON_MAX: raise Broken("%s: %s is over 1 MiB" % (p, what))
    try: data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError): raise Broken("%s: %s is not a JSON object (not JSON)" % (p, what))
    if not isinstance(data, dict): raise Broken("%s: %s is not a JSON object" % (p, what))
    return data


def where(raw, base):
    """A path written in a .aosm or a meta (iface rule 5): absolute as it is; "$AOS_HOME/..." from the env; else from
    BASE (the folder the .aosm or the meta is in)."""
    if raw.startswith("$AOS_HOME/"):
        h = os.environ.get("AOS_HOME")
        if not h: raise Broken("%r: AOS_HOME is not set" % raw)
        return os.path.join(h, raw[len("$AOS_HOME/"):])
    return raw if raw.startswith("/") else os.path.join(base, raw)


# ---- rule 5: one level's layout --------------------------------------------------------------------------------
class Layout:
    """What one level of a rule 5 folder asks for. meta_name: the meta's own name when it sits in this folder (then
    it is no member); others: True (do not care), False (not allowed), or an interface path."""
    def __init__(self):
        self.all_optional, self.optional, self.required, self.callable = False, set(), set(), []
        self.others, self.meta_name = True, None

    def need(self, name):
        """Must the target have NAME? optional wins; required and callable must; the rest by all_optional."""
        if name in self.optional: return False
        if name in self.required or name in self.callable: return True
        return not self.all_optional

    def listed(self):
        return self.optional | self.required | set(self.callable)


def names(v, key, mp):
    if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
        raise Broken('%s: "%s" is not a list of strings' % (mp, key))
    for x in v:
        if not x or "/" in x or x == "..": raise Broken('%s: "%s" has a bad name %r (empty, "..", or with /)' % (mp, key, x))
        if x == "." and key != "callable": raise Broken('%s: "." cannot be in "%s"' % (mp, key))
    if len(set(v)) != len(v): raise Broken('%s: "%s" names one name twice' % (mp, key))
    return v


def read_layout(lay, mp, out):
    """Check a meta's "layout" object (iface rule 5) into OUT, a Layout; Broken when written wrong."""
    if not isinstance(lay, dict): raise Broken('%s: "layout" is not an object' % mp)
    bad = sorted(set(lay) - set(LAYOUT_KEYS))
    if bad: raise Broken('%s: "layout" has a key it does not know: %s' % (mp, ", ".join(bad)))
    if "all_optional" in lay:
        if type(lay["all_optional"]) is not bool: raise Broken('%s: "all_optional" is not true or false' % mp)
        out.all_optional = lay["all_optional"]
    out.optional = set(names(lay.get("optional", []), "optional", mp))
    out.required = set(names(lay.get("required", []), "required", mp))
    out.callable = names(lay.get("callable", []), "callable", mp)
    both = sorted(out.optional & out.required)
    if both: raise Broken('%s: %s is both in "optional" and in "required"' % (mp, ", ".join(both)))
    o = lay.get("others", True)
    if isinstance(o, str):
        o = where(o, os.path.dirname(mp))
        if not os.path.lexists(o): raise Broken('%s: the interface in "others" is not there: %s' % (mp, o))
    elif type(o) is not bool: raise Broken('%s: "others" is not true, false or a path' % mp)
    out.others = o


def layout(f):
    """Read rule 5 folder F's .aosm strictly and the iface meta it points to: a Layout (an empty one without them)."""
    out, p = Layout(), os.path.join(f, AOSM)
    if not os.path.lexists(p): return out
    m = read_json(p, "the .aosm")
    if "meta" not in m: return out
    meta = m["meta"]
    if not isinstance(meta, dict): raise Broken('%s: "meta" is not an object' % p)
    if "iface" not in meta: return out
    if not isinstance(meta["iface"], str): raise Broken('%s: "meta" "iface" is not a string' % p)
    mp = where(meta["iface"], f)
    d = read_json(mp, "the iface meta")
    bad = sorted(set(d) - {"layout"})
    if bad: raise Broken("%s: the iface meta has a key it does not know: %s" % (mp, ", ".join(bad)))
    if "layout" in d: read_layout(d["layout"], mp, out)
    if os.path.normpath(os.path.dirname(os.path.abspath(mp))) == os.path.normpath(os.path.abspath(f)):
        out.meta_name = os.path.basename(mp)              # in this level: not a member, not asked of the target
    return out


# ---- rule 4: a folder's entry ----------------------------------------------------------------------------------
def entry(f, warn):
    """The first there of F/.iface, F/.exec, or None. Broken when the one found is not an executable file (the later
    one is not tried, no rule 5). F's .aosm is read leniently here: with an entry, a meta it points to is not used."""
    for n in ENTRIES:
        e = os.path.join(f, n)
        st = a_stat(e)
        if st is None: continue
        if not stat.S_ISREG(st.st_mode) or not os.access(e, os.X_OK):
            raise Broken("%s: an entry must be an executable file" % e)
        try:
            m = read_json(os.path.join(f, AOSM), "the .aosm") if os.path.lexists(os.path.join(f, AOSM)) else {}
            if isinstance(m.get("meta"), dict) and "iface" in m["meta"]:
                warn("%s: its .aosm points to an iface meta, not used: a folder with an entry runs only its entry" % f)
        except Broken as b:
            warn("%s; not used: a folder with an entry runs only its entry" % b)
        return e
    return None


def members(f, skip=None):
    """(interface path, target name) for each member of rule 5 folder F, by target name: all but .aosm (and SKIP, the
    meta in this folder); .aosmi stands for the target's .aosm (iface rule 5: "A的 .aosmi 對到 \".aosm\"")."""
    try: ns = os.listdir(f)
    except OSError as e: raise Broken("%s: cannot read: %s" % (f, e.strerror))
    got = []
    for n in ns:
        if n == AOSM or n == skip: continue
        t = AOSM if n == AOSM + "i" else n
        got.append((os.path.join(f, n), t))
    return sorted(got, key=lambda m: m[1])


# ---- "callable": only file types and the x bit (iface rule 5 c, request spec rule 3, base・操作 rules 6, 10) ---------------------------
def _is(p, test):
    try: return test(os.stat(p).st_mode)
    except OSError: return False


def callable_at(t, name):
    """(there, callable) for NAME in target folder T ("." is T itself): an executable file or a socket; a folder
    with an executable .exec, a socket .sock, or FIFOs .in and .out; or NAME.sock, or NAME.in and NAME.out, next to it."""
    p = t if name == "." else os.path.join(t, name)
    p = p.rstrip("/") or "/"
    sib = _is(p + ".sock", stat.S_ISSOCK) or (_is(p + ".in", stat.S_ISFIFO) and _is(p + ".out", stat.S_ISFIFO))
    there = os.path.exists(p) or sib or (os.path.lexists(p + ".in") and os.path.lexists(p + ".out"))
    if not there: return False, False
    if sib: return True, True
    if _is(p, stat.S_ISREG) and os.access(p, os.X_OK): return True, True
    if _is(p, stat.S_ISSOCK): return True, True
    if _is(p, stat.S_ISDIR):
        e = os.path.join(p, ".exec")
        if _is(e, stat.S_ISREG) and os.access(e, os.X_OK): return True, True
        if _is(os.path.join(p, ".sock"), stat.S_ISSOCK): return True, True
        if _is(os.path.join(p, ".in"), stat.S_ISFIFO) and _is(os.path.join(p, ".out"), stat.S_ISFIFO): return True, True
    return True, False


def enabling(name):
    """The names in the target folder that make NAME callable: they count as pointed at (iface rule 5 c)."""
    if name == ".": return {".exec", ".sock", ".in", ".out"}
    return {name + ".sock", name + ".in", name + ".out"}
