"""--def PATH: the definition file (or a directory whose declaration names it), and the autosave value check."""
import json
import math
import os
import stat

from core.errors import SetupError
from core.text import short

DEF_DECL = ".aos/decl/aos/agent/def/path"  # in a --def directory: names the definition file (relative)
DEF_KEYS = ("system", "system_file", "model", "llm_url", "name", "autosave")
MAX_DEF = 1 << 20                         # largest definition or system prompt file read
AUTOSAVE_MIN_S = 1.0                      # shorter autosave periods are refused


def parse_autosave(word):
    """'off' -> None; a number of seconds >= AUTOSAVE_MIN_S -> float. Raises ValueError."""
    if word == "off":
        return None
    try:
        secs = float(word)
    except (TypeError, ValueError):
        secs = -1
    if not secs >= AUTOSAVE_MIN_S or secs == float("inf"):
        raise ValueError("autosave needs a number of seconds >= %g, or off" % AUTOSAVE_MIN_S)
    return secs


def autosave_ok(a):
    """A saved autosave value that can be used (else None = off)."""
    return a if isinstance(a, (int, float)) and not isinstance(a, bool) and AUTOSAVE_MIN_S <= a < math.inf else None


def read_small(path, what):
    """A regular file's bytes (at most MAX_DEF). Raises SetupError naming what it is."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK)
    except OSError as e:
        raise SetupError("cannot read %s %s: %s" % (what, path, e.strerror or e))
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise SetupError("%s %s is not a regular file" % (what, path))
        data = f.read(MAX_DEF + 1)
    if len(data) > MAX_DEF:
        raise SetupError("%s %s is larger than %d bytes" % (what, path, MAX_DEF))
    return data


def read_definition(path, cwd):
    """--def PATH -> the settings it gives ({key: value}: name, system, model, llm_url, autosave). PATH is the
    definition file (a JSON object; every key optional), or a directory D whose declaration
    D/.aos/decl/aos/agent/def/path names the definition file relative to D (its first line). A relative PATH is
    taken from cwd. Raises SetupError."""
    p = os.path.join(cwd, path)
    if os.path.isdir(p):
        decl = os.path.join(p, DEF_DECL)
        if not os.path.lexists(decl):
            raise SetupError("--def %s is a directory without the declaration %s (its first line names the "
                             "definition file, relative to the directory); nothing to go by" % (path, DEF_DECL))
        try:
            rel = read_small(decl, "the declaration").split(b"\n", 1)[0].decode("utf-8").strip()
        except UnicodeDecodeError:
            raise SetupError("the declaration %s is not UTF-8 text" % decl)
        if not rel or "\0" in rel:
            raise SetupError("the declaration %s names no file (its first line is empty)" % decl)
        f = os.path.join(p, rel)
        if os.path.isdir(f):
            raise SetupError("the declaration %s names %s, a directory; it must name the definition file" % (decl, f))
    else:
        f = p
    raw = read_small(f, "the definition file")
    try:
        obj = json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError) as e:
        raise SetupError("the definition file %s is not JSON: %s" % (f, short(e, 120)))
    if not isinstance(obj, dict):
        raise SetupError("the definition file %s must hold a JSON object" % f)
    unknown = sorted(k for k in obj if k not in DEF_KEYS)
    if unknown:
        raise SetupError("the definition file %s has unknown keys %s; known keys: %s"
                         % (f, ", ".join(unknown), ", ".join(DEF_KEYS)))
    for k in ("system", "system_file", "model", "llm_url", "name"):
        if k in obj and not (isinstance(obj[k], str) and obj[k]):
            raise SetupError("in the definition file %s, %s must be a non-empty string" % (f, k))
    if "system" in obj and "system_file" in obj:
        raise SetupError("the definition file %s gives both system and system_file; give one" % f)
    out = {k: obj[k] for k in ("system", "model", "llm_url", "name") if k in obj}
    if "system_file" in obj:
        sf = os.path.join(os.path.dirname(f), obj["system_file"])
        try:
            out["system"] = read_small(sf, "the system prompt file").decode("utf-8")
        except UnicodeDecodeError:
            raise SetupError("the system prompt file %s is not UTF-8 text" % sf)
        if not out["system"].strip():                # (review 3, L7)
            raise SetupError("the system prompt file %s (system_file in %s) is empty" % (sf, f))
    if "autosave" in obj:
        a = obj["autosave"]
        if a is None or a is False or a == "off" or (type(a) in (int, float) and a == 0):
            out["autosave"] = 0                      # explicitly off
        elif isinstance(a, (int, float)) and not isinstance(a, bool) and AUTOSAVE_MIN_S <= a < math.inf:
            out["autosave"] = float(a)
        else:
            raise SetupError("in the definition file %s, autosave must be a number of seconds >= %g, or \"off\""
                             % (f, AUTOSAVE_MIN_S))
    return out
