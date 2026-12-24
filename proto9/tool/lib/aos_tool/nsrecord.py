"""nsrecord: the namespace record ns/list.json of the agent that runs this tool, for the tools that follow its list (shell, write_file).

The record is the merged list the agent was started with ("The record is at X/ns/list.json" in aos-spec/proc/ns); inside, nobody
can change it. A record that only limits mem and cpu shuts nothing in (aos_box.record_shuts), so it counts as none."""
import json
import os
import sys


class Missing(Exception):
    """There is a record, but the modules that read it are not in this install: English."""


def me():
    """The agent's instance, real, or ''."""
    p = os.environ.get("AOS_AGENT_SELF", "")
    return os.path.realpath(p) if p.startswith("/") else ""


def lib(name):
    """A module of lib/ (next to this lib/aos_tool/), loaded only when needed."""
    base = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "base")
    if base not in sys.path:
        sys.path.insert(0, base)
    try:
        import aos_path  # noqa: F401  (puts every module folder of lib/ on sys.path)
        return __import__(name)
    except ImportError as e:
        raise Missing("a module this tool needs for folders and boxes is missing from this install (%s)" % e)


def read():
    """-> None when the agent is not shut in, else its merged list; {} (nothing listed) when the record cannot be read as one."""
    p = me()
    path = os.path.join(p, "ns", "list.json")
    if not p or not os.path.lexists(path) or not lib("aos_box").record_shuts(p):
        return None
    if os.path.islink(path) or not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError, RecursionError):
        return {}
    return d if isinstance(d, dict) else {}


def rw_paths(rec):
    """The paths of the record's "rw", as absolute ones."""
    fs = rec.get("fs")
    v = fs.get("rw") if isinstance(fs, dict) else None
    ps = [p for p in v if isinstance(p, str)] if isinstance(v, list) else []
    return [q for p in ps for q in lib("nslist").place_paths(p)] if ps else []
