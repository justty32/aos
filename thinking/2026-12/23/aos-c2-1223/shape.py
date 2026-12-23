# shape.py: the shape of a tree (node path -> target, cwd, env names, ext changes), from a blueprint or from `aos-blueprint read`.
import re
import sys

sys.dont_write_bytecode = True

FIELDS = ("target", "cwd", "env", "ext_add", "ext_rm")
_PROC = re.compile(r"^( *)'([^']+)': proc\(")
_ADDED = re.compile(r"^( *)# (\S+): added with kernel add \((.*)\); a blueprint does not write it$")
_LLM = re.compile(r"^( *)# (\S+): its llm line was changed after start;")
_STOPPED = re.compile(r"^( *)# (\S+) is (\S+): what is under it is not read$")
_NOT_READ = re.compile(r"^( *)# not read: (.*)$")


def of_blueprint(*, bp, home):
    """-> {path: {target, cwd, env, ext_add, ext_rm}} of a loaded Blueprint, $AOS_HOME expanded."""
    out = {}

    def level(procs, prefix):
        for proc_id, p in procs.items():
            out[prefix + proc_id] = {"target": _expand(str(p.target), home), "cwd": p.cwd,
                                     "env": sorted(list(p.env) + list(p.env_set)),
                                     "ext_add": _ext(p.ext_add), "ext_rm": _ext(p.ext_rm)}
            level(p.procs, prefix + proc_id + "/")

    level(bp.procs, "")
    return out


def _expand(path, home):
    return home + path[len("$AOS_HOME"):] if path == "$AOS_HOME" or path.startswith("$AOS_HOME/") else path


def _ext(table):
    return {level: sorted(names) for level, names in sorted(table.items()) if names}


def read_comments(*, text):
    """What the comments of a `read` text say -> {"added": {path: target}, "llm_changed": [path], "stopped": {path: status},
    "not_read": [why]}."""
    out = {"added": {}, "llm_changed": [], "stopped": {}, "not_read": []}
    stack = []      # (indent, id) of the procs that hold the line being read
    for line in text.splitlines():
        indent = len(line) - len(line.lstrip(" "))
        stack_here = [x for x in stack if x[0] < indent]
        path = "".join(x[1] + "/" for x in stack_here)
        if m := _PROC.match(line):
            stack = stack_here + [(indent, m.group(2))]
        elif m := _ADDED.match(line):
            out["added"][path + m.group(2)] = _expand(m.group(3), "$AOS_HOME")
        elif m := _LLM.match(line):
            out["llm_changed"].append(path + m.group(2))
        elif m := _STOPPED.match(line):
            out["stopped"][path + m.group(2)] = m.group(3)
        elif m := _NOT_READ.match(line):
            out["not_read"].append(m.group(2))
    return out


def compare(a, b):
    """-> one line per difference of two shapes: `+ path` (only in b), `- path` (only in a), `~ path field: A -> B`."""
    out = [f"+ {p}" for p in b if p not in a] + [f"- {p}" for p in a if p not in b]
    for path in a:
        if path in b:
            out += [f"~ {path} {f}: {a[path].get(f)} -> {b[path].get(f)}" for f in FIELDS if a[path].get(f) != b[path].get(f)]
    return out
