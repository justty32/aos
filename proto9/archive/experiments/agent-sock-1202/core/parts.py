"""Load the parts: every parts/*.py (not starting with _) in file name order; each one's attach(agent) is called
once per agent. A part that cannot be loaded or attached stops the agent from starting, naming the file."""
import importlib
import importlib.util
import os
import traceback

from core.errors import SetupError

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
OWN = os.path.join(HERE, "parts")       # imported as the package parts.NAME
PARTS_DIR = OWN                           # where load() looks by default


def _module(directory, fname):
    stem = fname[:-3]
    if os.path.realpath(directory) == os.path.realpath(OWN):
        return importlib.import_module("parts." + stem)
    name = "agentd_part_%x_%s" % (abs(hash(os.path.realpath(directory))), stem)
    spec = importlib.util.spec_from_file_location(name, os.path.join(directory, fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _where(e, path):
    """'line N' of the deepest frame in the part's own file, or ''."""
    tb = [f for f in traceback.extract_tb(e.__traceback__) if os.path.realpath(f.filename) == os.path.realpath(path)]
    return " (line %d)" % tb[-1].lineno if tb else ""


def load(agent, directory=None, extra=()):
    """-> {name: what attach returned (else the module)}. extra: modules attached after the folder's parts."""
    directory = directory or PARTS_DIR
    try:
        names = sorted(n for n in os.listdir(directory) if n.endswith(".py") and not n.startswith("_"))
    except OSError as e:
        raise SetupError("cannot list the parts in %s: %s" % (directory, e.strerror or e))
    found = []
    for fname in names:
        path = os.path.join(directory, fname)
        try:
            mod = _module(directory, fname)
        except Exception as e:
            raise SetupError("part %s cannot be loaded: %s: %s%s" % (path, type(e).__name__, e, _where(e, path)))
        found.append((fname[:-3], path, mod))
    for mod in extra:
        found.append((mod.__name__.rsplit(".", 1)[-1], getattr(mod, "__file__", mod.__name__), mod))
    out = {}
    for name, path, mod in found:
        attach = getattr(mod, "attach", None)
        if not callable(attach):
            raise SetupError("part %s has no attach(agent)" % path)
        try:
            got = attach(agent)
        except Exception as e:
            raise SetupError("part %s: attach failed: %s: %s%s" % (path, type(e).__name__, e, _where(e, path)))
        out[name] = mod if got is None else got
    return out
