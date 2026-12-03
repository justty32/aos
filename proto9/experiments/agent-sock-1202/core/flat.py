"""The plain-text form of a state (11-25, ruled again 12-03): one "name: value" per line; nested names joined
with "."; strings as they are (a newline shown as \\n), other values as JSON (true, null, 3, [..])."""
import json


def flatten(d, prefix=""):
    """[(name, value)] of a dict, nested dicts walked (an empty dict gives no line)."""
    out = []
    for k, v in d.items():
        name = prefix + str(k)
        if isinstance(v, dict) and v:
            out.extend(flatten(v, name + "."))
        else:
            out.append((name, v))
    return out


def show(v):
    if isinstance(v, str):
        return v.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r")
    return json.dumps(v, ensure_ascii=False)


def text(d):
    """The whole state as text lines (ends with a newline)."""
    return "".join("%s: %s\n" % (n, show(v)) for n, v in flatten(d))


def parse(s):
    """name -> value text, for tests and tools (the reverse of text() for the line split only)."""
    out = {}
    for line in s.splitlines():
        n, sep, v = line.partition(": ")
        if sep:
            out[n] = v
    return out
