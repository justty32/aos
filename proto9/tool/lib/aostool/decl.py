"""decl: aos_decl and the reading half of aos_call -- run `aos decl X [words...]` and read its lines (aos-spec/base/cmd/decl).

The tools do not import lib/base/aosdecl: in the repo the tool pack's lib is proto9/tool/lib, not proto9/lib, so they run
the aos command as mail.py does ($AOS_HOME/bin/aos, else aos on PATH). `aos decl` only reads files and calls nothing;
its stdout is one entry a line, "key TAB one-line JSON"; exit 1 = nothing declared for these words, 2 = no such X.
Errors are one line "<tool>: error: <code> <reason>" on stdout, exit 1 (toolio.die)."""
import json
import os
import shutil
import subprocess
import sys

from aostool import toolio

LIMIT = 15          # seconds: reading a declaration is reading files; a hung mount must not hold the tool longer
OBJ_DESC = "the object: an absolute path, or relative to the cwd; may start with $AOS_HOME, $AOS_AGENT_SELF or $AOS_KERNEL"


def aos():
    """The aos command: $AOS_HOME/bin/aos when it is executable, else aos on PATH; none -> the AosMissing line."""
    home = os.environ.get("AOS_HOME", "")
    if home:
        p = os.path.join(home, "bin", "aos")
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    p = shutil.which("aos")
    if p is None:
        toolio.die("AosMissing", "no aos: neither $AOS_HOME/bin/aos nor aos on PATH")
    return p


def object_path(value, key="object"):
    """The object argument: a leading $AOS_HOME / $AOS_AGENT_SELF / $AOS_KERNEL replaced, then made absolute from the cwd."""
    if not value:
        toolio.die("ArgumentsBad", "%s is empty: give the path of the object" % key)
    return os.path.abspath(toolio.expand_vars(value, key))


def run_decl(x, words):
    """`aos decl -- X words...` -> (exit code, stdout text, [stderr lines]). Exit 2 (no such X) is the NotFound line."""
    if any("\0" in w for w in [x] + list(words)):
        toolio.die("ArgumentsBad", "a NUL character in the object or the words; no word can hold one")
    try:
        p = subprocess.run([aos(), "decl", "--", x] + list(words), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=LIMIT)
    except subprocess.TimeoutExpired:
        toolio.die("TimedOut", "gave up after %d s reading the declaration of %s (a hung mount?)" % (LIMIT, x))
    except OSError as e:
        toolio.die("CallFailed", "running aos decl: %s" % (getattr(e, "strerror", None) or e))
    err = [l[5:] if l.startswith("aos: ") else l for l in p.stderr.decode("utf-8", "replace").splitlines() if l.strip()]
    if p.returncode == 2:
        toolio.die("NotFound", "; ".join(err) or "aos decl refused %s" % x)
    if p.returncode not in (0, 1):
        toolio.die("CallFailed", "aos decl exited %d: %s" % (p.returncode, "; ".join(err)))
    return p.returncode, p.stdout.decode("utf-8", "replace"), err


def entries(text):
    """The lines of `aos decl` -> [(key, fields)]; a line that is not "key TAB JSON object" is left out."""
    out = []
    for line in text.splitlines():
        key, tab, js = line.partition("\t")
        if not tab:
            continue
        try:
            v = json.loads(js)
        except ValueError:
            continue
        if isinstance(v, dict):
            out.append((key, v))
    return out


def warnings(err):
    """aos decl's "warning: ..." lines (what is written wrong in the declaration), for the model to see."""
    return [l[len("warning: "):] for l in err if l.startswith("warning: ")]


def nothing_line(x, err):
    """The answer when nothing is declared: a note, not an error -- not declared does not mean not accepted."""
    said = [l for l in err if not l.startswith("warning: ")]
    why = said[0] if said else ""
    why = why.split(": nothing declared ", 1)[-1].strip() if ": nothing declared " in why else why
    return ("[nothing declared] %s declares nothing for these words%s. Not declared does not mean not accepted: "
            "its help can still be asked (aos req %s help, or aos exec %s help)."
            % (x, " %s" % why if why else "", x, x)) + "".join("\n" + l for l in said[1:])


def main_decl(here):
    """aos_decl's .exec: {"object", "words"?} -> what `aos decl` prints; warnings after it; nothing declared -> one note line."""
    toolio.start("aos_decl")
    a = toolio.arguments(here)
    x = object_path(a["object"])
    words = a.get("words") or []
    if not all(isinstance(w, str) and w and not w.isspace() for w in words):
        toolio.die("ArgumentsBad", "words must be non-empty strings, e.g. [\"req\", \"agent\", \"mail\"]")
    rc, out, err = run_decl(x, words)
    lines = out if rc == 0 else nothing_line(x, err) + "\n"
    lines += "".join("[warning] %s\n" % w for w in warnings(err))
    sys.stdout.write(lines)
    sys.stdout.flush()
    sys.exit(0)
