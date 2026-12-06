# iface_lib: the shared half of iface-check and iface-ls -- how an interface folder is read (its .aosm, its entry, its layout members with the names escaped by a trailing i) and which rule takes a file node; runs nothing.
"""Imported by iface-check and iface-ls (same folder); split out to keep each file under 300 lines (user 12-02). Not a program.

Reading order in an interface folder F (spec 4.4, 5.3): F/.aosm first (parsed, listed, changes nothing), then F/.aos
(must be a folder), then F/.aos/.meta (reserved, not read), then the entry names in ENTRIES; no entry: F's layout.
Escapes (user 12-06 evening, spec 4.7): a reserved name plus one or more i stands for that name with one i less in
TARGET -- F/.aosmi is TARGET/.aosm, F/.aosi is TARGET/.aos, F/.aos/.metai is TARGET/.aos/.meta, F/.aosmii is
TARGET/.aosmi; such a node is an ordinary node, judged by rules 1-5 like any other."""
import json, os, stat

FIT, NOFIT, CANT = 0, 1, 2
ENTRIES = (".aos/.iface", ".aos/.exec", ".iface", ".exec")      # rule 4's order (user's v0.1, 12-06 noon)
AOSM = ".aosm"                                                  # the folder's own JSON
NOT_LAYOUT = (".aos", AOSM)                                     # never compared, never judged, never walked into
ESC_TOP = (".aos", AOSM, ".iface", ".exec")                     # reserved in a folder: F/<name>i stands for TARGET/<name>
ESC_AOS = (".iface", ".exec", ".meta")                          # reserved in F/.aos: F/.aos/<name>i is TARGET/.aos/<name>
MISSING, WANT_DIR, WANT_FILE = "missing", "is a file, want a folder", "is a folder, want a file"
AOSM_MAX = 1 << 20                                              # a .aosm past 1 MiB is not read


class Broken(Exception):
    """A is written wrong, or the answer cannot be told: exit 2."""


def pathify(p): return p if "/" in p else "./" + p              # execve a path, never a PATH lookup


def kind(path):
    """TARGET side: 'd', '-' or None (not there; a broken link is not there). Links are followed."""
    try: return "d" if stat.S_ISDIR(os.stat(path).st_mode) else "-"
    except OSError: return None


def a_stat(path):
    """A side: os.stat following links; None if the name is not there; Broken on a broken link or a link loop."""
    try: return os.stat(path)
    except (FileNotFoundError, NotADirectoryError):
        if os.path.lexists(path): raise Broken("%s: broken link" % path)
        return None
    except OSError as e: raise Broken("%s: %s" % (path, e.strerror))


# ---- .aosm: parsed and listed, changes no answer (user 12-06 "A.description") ----------------------------------
class Aosm:
    """F/.aosm as read: there (bool), data (the JSON object, or None), err (why it is not a good .aosm, or None)."""
    def __init__(self, path, there=False, data=None, err=None):
        self.path, self.there, self.data, self.err = path, there, data, err

    @property
    def description(self):
        d = (self.data or {}).get("description")
        return d if isinstance(d, str) else None

    @property
    def other_keys(self):
        return sorted(k for k in (self.data or {}) if k != "description")


def read_aosm(f):
    """Read F/.aosm: a JSON object; the only key known is "description" (a string); other keys are kept as they are.
    Never raises: a .aosm that is not a good one comes back with err set (callers warn or mark it; no answer changes)."""
    p = os.path.join(f, AOSM)
    try: st = os.stat(p)
    except (FileNotFoundError, NotADirectoryError):
        return Aosm(p, True, err="broken link") if os.path.lexists(p) else Aosm(p)
    except OSError as e: return Aosm(p, True, err=e.strerror)
    if not stat.S_ISREG(st.st_mode): return Aosm(p, True, err="not a regular file")   # a folder, a FIFO: never opened
    try:
        with open(p, "rb") as fh: raw = fh.read(AOSM_MAX + 1)
    except OSError as e: return Aosm(p, True, err="cannot read: %s" % e.strerror)
    if len(raw) > AOSM_MAX: return Aosm(p, True, err="over 1 MiB")
    try: data = json.loads(raw.decode("utf-8"))
    except UnicodeDecodeError: return Aosm(p, True, err="not UTF-8")
    except ValueError as e: return Aosm(p, True, err="not JSON (%s)" % str(e).split(":")[0])
    if not isinstance(data, dict): return Aosm(p, True, err="not a JSON object")
    if "description" in data and not isinstance(data["description"], str):
        return Aosm(p, True, data, err='"description" is not a string')
    return Aosm(p, True, data)


# ---- rule 4: where a folder's entry is -------------------------------------------------------------------------
def entry(f, aosm=None):
    """The first there of F/.aos/.iface, F/.aos/.exec, F/.iface, F/.exec; None when none is. Broken when F/.aos is there
    but not a folder, or the one found is not an executable file (the later ones are not tried). The only place that
    knows where a folder's entry is (spec 4.4, 5)."""
    # order: F/.aosm (read by the caller first, passed in as aosm; nothing in it moves the entry yet -- this is where a
    # later mapping of .iface/.exec will hook in), then F/.aos (a folder), then F/.aos/.meta (reserved, not read), then
    # the fixed names
    st = a_stat(os.path.join(f, ".aos"))
    if st is not None and not stat.S_ISDIR(st.st_mode): raise Broken("%s/.aos: must be a folder" % f)
    for n in ENTRIES:
        e = os.path.join(f, n)
        st = a_stat(e)
        if st is None: continue
        if not stat.S_ISREG(st.st_mode) or not os.access(e, os.X_OK):
            raise Broken("%s: an entry must be an executable file" % e)
        return e
    return None


# ---- rule 5: what in a folder is layout ------------------------------------------------------------------------
def unescape(n, reserved):
    """'.aosmi' -> '.aosm', '.aosmii' -> '.aosmi' when the name less its trailing i's is in reserved; else None."""
    base = n.rstrip("i")
    return n[:-1] if base != n and base in reserved else None


def members(f):
    """(A path, TARGET name) for each layout member of interface folder F: all but .aos and .aosm, with a reserved name
    plus i (ESC_TOP) standing for that name less one i; from F's own .aos only .aos/.aos (TARGET/.aos: .aos stacked
    twice, 12-04) and .aos/<ESC_AOS>i... (TARGET/.aos/<name>). Two members may stand for the same TARGET name
    (F/.aosi and F/.aos/.aos both are TARGET/.aos): each is compared and judged on its own, both must fit."""
    try: names = os.listdir(f)
    except OSError as e: raise Broken("%s: cannot read: %s" % (f, e.strerror))
    got = [(os.path.join(f, n), unescape(n, ESC_TOP) or n) for n in names if n not in NOT_LAYOUT]
    own = os.path.join(f, ".aos")
    st = a_stat(own)
    if st is not None and stat.S_ISDIR(st.st_mode):
        try: inner = os.listdir(own)
        except OSError as e: raise Broken("%s: cannot read: %s" % (own, e.strerror))
        for n in inner:
            u = ".aos" if n == ".aos" else unescape(n, ESC_AOS)
            if u: got.append((os.path.join(own, n), u if n == ".aos" else ".aos/" + u))
    return sorted(got, key=lambda m: (m[1], m[0]))


def escaped(f, a, name):
    """True when member A of F stands for a TARGET name other than its own (an i escape, or .aos stacked twice)."""
    return os.path.relpath(a, f) != name


# ---- rules 1-3: which rule takes a file node -------------------------------------------------------------------
def read_as(a, st, with_, x=True):
    """Which of rules 1-3 takes file A (nothing is run here); the x bit decides (spec 4.2):
      'run'    an executable regular file: rule 1, run  A TARGET  (x=False: asking again after "not a program")
      'rule2'  a readable regular file that is not executable, and a --with program: run  PROGRAM A TARGET
      'text'   the same without --with: a description, read by people and AI, never run -- a #! line does not count
      'write'  writable only (a FIFO, a w-only file): rule 3;  'socket': writable but a socket;  'none': no rule."""
    reg = stat.S_ISREG(st.st_mode)
    if x and reg and os.access(a, os.X_OK): return "run"
    if reg and os.access(a, os.R_OK): return "rule2" if with_ else "text"
    if os.access(a, os.W_OK): return "socket" if stat.S_ISSOCK(st.st_mode) else "write"
    return "none"


def looks_runnable(a):
    """For listing only: does A start with "#!" or an ELF header? If not, the system will likely say it is not a
    program (iface-check finds out by running it)."""
    try:
        with open(a, "rb") as fh: head = fh.read(4)
    except OSError: return False
    return head[:2] == b"#!" or head == b"\x7fELF"


def has_shebang(a):
    try:
        with open(a, "rb") as fh: return fh.read(2) == b"#!"
    except OSError: return False
