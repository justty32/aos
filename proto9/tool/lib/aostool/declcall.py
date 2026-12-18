"""declcall: aos_call -- call an object by one entry of its declaration: compose the words by "Composing a call from a
declaration" in aos-spec/base/decl-fields, then `aos exec` or `aos req` (the side is the key's first word; never aos call).

Only entries that exist: no entry for the key -> refused, nothing called (it calls by the declaration; it is no shell).
Typed entries (every item of "args" has a "name") take "args" {name: value}; others (the minimal form: items with only
"usage" and "help", or no "args") take "argv", the words put after the key's words as they are. A "<name>" word of the key
takes the next string of "names". "needs": ["tty"] -> refused (a tool has no terminal). The answer is the pack's shape
(as mail.py): the call's stdout, then its stderr, on stdout; exit = the call's exit code."""
import json
import os
import signal
import subprocess
import sys

from aostool import decl, toolio

LIMIT = 120         # seconds for the call itself, as the mail tools; the agent's own limit on a tool is 300 s
TYPES = {"string": str, "path": str, "integer": int, "number": (int, float), "bool": bool}


def no(code, why):
    toolio.die(code, why + "; nothing was called")


def entry(x, key):
    """The entry of X's declaration whose key is exactly key -> its fields; none -> refused."""
    words = key.split()
    if not words or words[0] not in ("exec", "req"):
        no("ArgumentsBad", 'key starts with "exec" or "req", as aos_decl prints it, e.g. "req agent mail send"')
    rc, out, err = decl.run_decl(x, words)
    for k, v in decl.entries(out):
        if k == " ".join(words):
            return v
    seen = [k for k, _ in decl.entries(out)]
    no("NotDeclared", 'no entry "%s" in the declaration of %s%s (aos_decl lists them)'
       % (" ".join(words), x, "; nearest: " + ", ".join(seen[:5]) if seen else ""))


def key_words(key, names):
    """The key's words after the side, each "<...>" word replaced by the next of names."""
    out, names = [], list(names)
    for w in key.split()[1:]:
        if decl_name(w):
            if not names:
                no("ArgumentsBad", 'the key has %s: give its word in "names"' % w)
            out.append(names.pop(0))
        else:
            out.append(w)
    if names:
        no("ArgumentsBad", '"names" has %d word(s) more than the key\'s <...> places' % len(names))
    return out


def decl_name(w):
    return len(w) > 2 and w[0] == "<" and w[-1] == ">"


def one_value(item, v):
    """A value of one argument -> its word, checked against "type" and "enum"."""
    name, t = item["name"], item.get("type", "string")
    if t == "json":
        word = json.dumps(v, ensure_ascii=False)
    elif not isinstance(v, TYPES.get(t, object)) or (t != "bool" and isinstance(v, bool)):
        no("ArgumentsBad", 'args.%s must be %s' % (name, {"path": "a string (a path)", "integer": "an integer",
                                                           "number": "a number", "bool": "true or false"}.get(t, "a string")))
    elif t == "path":
        word = os.path.abspath(toolio.expand_vars(v, "args." + name))
    elif t == "bool":
        word = "true" if v else "false"
    else:
        word = str(v)
    if "enum" in item and v not in item["enum"]:
        no("ArgumentsBad", "args.%s must be one of %s" % (name, ", ".join(map(str, item["enum"]))))
    return word


def values(item, v):
    """The values of one argument as a list: "many" takes a list (one value alone counts as a list of one)."""
    if item.get("many"):
        return v if isinstance(v, list) else [v]
    return [v]


def typed(items, args):
    """args {name: value} -> the words, by "Composing a call from a declaration": flags first (bool alone when true, left
    out when false; an optional value null -> the flag alone; many -> the pair repeated), then positionals in order; "--"
    before a "dashdash" positional, or before the first positional when another one's value starts with "-"; one at most."""
    known = {i["name"] for i in items}
    extra = sorted(k for k in args if k not in known)
    if extra:
        no("ArgumentsBad", "unknown argument %s (this entry takes: %s)" % (", ".join(extra), ", ".join(sorted(known))))
    for i in items:
        if i.get("required") and args.get(i["name"]) is None:
            no("ArgumentsBad", "missing args.%s (required)" % i["name"])
    flags, pos = [], []
    for i in items:
        if i["name"] not in args:
            continue
        v = args[i["name"]]
        if "flag" in i:
            for x in values(i, v):
                if i.get("type") == "bool":
                    flags += [i["flag"]] if one_value(i, x) == "true" else []
                elif x is None and i.get("value") == "optional":
                    flags.append(i["flag"])
                elif x is not None:
                    flags += [i["flag"], one_value(i, x)]
        elif v is not None:
            pos.append((i, [one_value(i, x) for x in values(i, v)]))
    words, dd = flags, False
    if any(not i.get("dashdash") and any(w.startswith("-") for w in ws) for i, ws in pos):
        words, dd = words + ["--"], True
    for i, ws in pos:
        if i.get("dashdash") and not dd:
            words, dd = words + ["--"], True
        words = words + ws
    return words


def stdin_bytes(e, a):
    """What goes on stdin: "stdin" of the entry an object -> the given value (json as one line); null -> none may be given."""
    s, given = e.get("stdin"), "stdin" in a
    if s is None and "stdin" in e and given:
        no("ArgumentsBad", "this entry reads no stdin; leave stdin out")
    if isinstance(s, dict) and s.get("required") and not given:
        no("ArgumentsBad", "missing stdin (required: %s)" % (s.get("help") or s.get("type", "text")))
    if not given:
        return b""
    v = a["stdin"]
    if isinstance(s, dict) and s.get("type") == "json":
        return json.dumps(v, ensure_ascii=False).encode() + b"\n"
    if not isinstance(v, str):
        no("ArgumentsBad", "stdin must be a string here (only a json stdin takes other values)")
    return v.encode()


def compose(x, key, e, a):
    """-> (argv for the aos command, stdin bytes), or refused."""
    needs = e.get("needs") or []
    if "tty" in needs:
        no("NeedsTty", 'the entry "%s" needs a terminal, and a tool has none: someone with a shell types it' % key)
    side = key.split()[0]
    for n in needs:
        if side == "exec" and n.startswith("env:") and not os.environ.get(n[4:]):
            no("NeedsEnv", 'the entry "%s" needs %s in the env, and it is not set' % (key, n[4:]))
    items = e.get("args")
    is_typed = bool(items) and all("name" in i for i in items)
    if is_typed and "argv" in a:
        no("ArgumentsBad", 'this entry is typed: give its arguments in "args" by name, not "argv"')
    if not is_typed and a.get("args"):
        no("ArgumentsBad", 'this entry\'s arguments have no names: give the words in "argv" (its usage: %s)'
           % (e.get("usage") or "not said"))
    words = typed(items, a.get("args") or {}) if is_typed else list(a.get("argv") or [])
    return [side, x] + key_words(key, a.get("names") or []) + words, stdin_bytes(e, a)


def main(here):
    """aos_call's .exec: {"object", "key", "args"?, "argv"?, "names"?, "stdin"?} -> the call's output and exit code."""
    toolio.start("aos_call")
    a = toolio.arguments(here)
    x = decl.object_path(a["object"])
    key = " ".join(a["key"].split())
    if not all(isinstance(w, str) for w in (a.get("argv") or []) + (a.get("names") or [])):
        no("ArgumentsBad", "argv and names are lists of strings")
    if any(not n or n.isspace() for n in a.get("names") or []):
        no("ArgumentsBad", "a word in names is empty")
    e = entry(x, key)
    argv, data = compose(x, key, e, a)
    try:      # its own process group, so a timeout ends what it started too
        p = subprocess.Popen([decl.aos()] + argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             start_new_session=True)
    except OSError as e2:
        toolio.die("CallFailed", "running aos: %s" % (getattr(e2, "strerror", None) or e2))
    try:
        out, err = p.communicate(data, timeout=LIMIT)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass
        p.wait()
        toolio.die("TimedOut", "gave up after %d s and stopped it; the call may have done part of its work" % LIMIT)
    sys.stdout.buffer.write(out + err)
    sys.stdout.flush()
    sys.exit(p.returncode)
