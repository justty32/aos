"""tool: the bodies of the three tool folders quotes_get, quotes_find, quotes_append -- arguments as one JSON object on stdin, checked against the folder's tooldef.json; results on stdout; on failure one line `<tool>: error: <Code> <reason>` and exit 1."""
import json
import os
import signal
import sys

from . import store, append

_TYPES = {"string": str, "boolean": bool, "array": list, "object": dict}


def _start(name):
    signal.signal(signal.SIGINT, lambda s, f: sys.exit(130))
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    def crashed(kind, value, tb):
        print("%s: error: Crashed %s: %s" % (name, kind.__name__, str(value).replace("\n", " ")), flush=True)
        sys.__excepthook__(kind, value, tb)
    sys.excepthook = crashed


def _die(name, code, reason):
    print("%s: error: %s %s" % (name, code, str(reason).replace("\n", " ")), flush=True)
    sys.exit(1)


def _ok(v, t):
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    return isinstance(v, _TYPES.get(t, object))


def _arguments(name, here):
    """stdin's JSON object (empty = {}), checked at the top level against here/tooldef.json: unknown keys, required, types, minimum."""
    try:
        with open(os.path.join(here, "tooldef.json"), encoding="utf-8") as f:
            schema = json.load(f)["inputSchema"]
    except (OSError, ValueError, KeyError) as e:
        _die(name, "ToolBad", "cannot read my own tooldef.json: %s" % e)
    try:
        raw = "" if sys.stdin is None or sys.stdin.isatty() else sys.stdin.read()
        args = json.loads(raw) if raw.strip() else {}
    except ValueError:
        _die(name, "ArgumentsBad", "stdin is not JSON")
    if not isinstance(args, dict):
        _die(name, "ArgumentsBad", "the arguments must be a JSON object")
    props = schema.get("properties", {})
    extra = sorted(k for k in args if k not in props)
    if extra:
        _die(name, "ArgumentsBad", "unknown key %s (known: %s)" % (", ".join(extra), ", ".join(props)))
    for k in schema.get("required", []):
        if k not in args:
            _die(name, "ArgumentsBad", "missing %s (required)" % k)
    for k, v in args.items():
        p = props[k]
        if "type" in p and not _ok(v, p["type"]):
            _die(name, "ArgumentsBad", "%s must be of type %s" % (k, p["type"]))
        if p.get("type") == "array" and "items" in p and not all(_ok(x, p["items"].get("type")) for x in v):
            _die(name, "ArgumentsBad", "every item of %s must be of type %s" % (k, p["items"].get("type")))
        if "minimum" in p and v < p["minimum"]:
            _die(name, "ArgumentsBad", "%s must be at least %s" % (k, p["minimum"]))
    return args


def main(name, here):
    _start(name)
    args = _arguments(name, here)
    try:
        root = store.find_root()
        if name == "quotes_append":
            a = {k: v for k, v in args.items() if k != "dry_run"}
            for line in append.append(root, a, bool(args.get("dry_run"))):
                print(line)
            return
        q = store.Quotes(root)
        if name == "quotes_get":
            found, missing = store.get(q, store.parse_numbers([args["n"]]))
            if args.get("json"):
                print(json.dumps([s.as_json() for s in found], ensure_ascii=False, indent=1))
            else:
                sys.stdout.write("".join(s.text() for s in found))
            if missing:
                _die(name, "NotFound", store.missing_reason(q, missing))
        elif name == "quotes_find":
            words = args["words"]
            if not words or not all(w.strip() for w in words):
                _die(name, "ArgumentsBad", "words must hold at least one non-empty word")
            k = args.get("max", 50)
            hits = store.find(q, words, bool(args.get("all")))
            for s in hits[:k]:
                print(store.find_line(s))
            if not hits:
                print("[no match]")
            elif len(hits) > k:
                print("[more]")
    except store.QuotesError as e:
        _die(name, e.code, e.reason)
