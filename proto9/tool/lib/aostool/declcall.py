"""declcall: aos_call -- call an object by one entry of its declaration: compose the words by "Composing a call from a
declaration" in aos-spec/base/decl-fields, then `aos exec` or `aos req` (the side is the key's first word; never aos call).

What it can reach: "object" is any path, and aos decl reads every tool folder's tooldef.json as an exec entry, a meta
"mapping" can point an entry at any program, an agent's hook can run any command. So giving an agent aos_call hands over
everything this account can run, in the whole tree and on this machine: give it only to an agent you trust, or put a
whitelist in front of it with a before_tool -b hook ("Block command-running tools in before_tool" in aos-spec/agent).

Only entries that exist: no entry for the key -> refused, nothing called. An entry is typed when it has "args" and every
item has a "name" ("args": [] is typed, with no arguments); it takes ARGS {name: value}. Any other entry (no "args": X
did not say; or an item without "name": the minimal form) takes ARGV, the words put after the key's words as they are.
A "<name>" word of the key takes the next string of NAMES. "needs": ["tty"] -> refused (a tool has no terminal). The answer
is the pack's shape (as mail.py): the call's stdout, then its stderr, on stdout; exit = the call's exit code."""
import json
import math
import os
import signal
import subprocess
import sys

from aostool import decl, toolio

ARGS, ARGV, NAMES, STDIN = "args", "argv", "names", "stdin"     # the input field names; tooldef.json is the only other place
LIMIT = 120         # seconds for the call itself, as the mail tools; the agent's own limit on a tool is 300 s
TYPES = {"string": str, "path": str, "integer": int, "number": (int, float), "bool": bool}
WARNINGS = []       # what aos decl warned about the declaration: carried in a refusal too


def no(code, why):
    """Refused: the error line, then the declaration's warnings; exit 1, nothing called."""
    print(toolio.error_line(code, why + "; nothing was called"))
    for w in WARNINGS:
        print("[warning] %s" % w)
    sys.stdout.flush()
    sys.exit(1)


def entry(x, key):
    """The entry of X's declaration whose key is exactly key -> its fields; none -> refused."""
    words = key.split()
    if not words or words[0] not in ("exec", "req"):
        no("ArgumentsBad", 'key starts with "exec" or "req", as aos_decl prints it, e.g. "req agent mail send"')
    rc, out, err = decl.run_decl(x, words)
    WARNINGS[:] = decl.warnings(err)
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
                no("ArgumentsBad", 'the key has %s: give its word in "%s"' % (w, NAMES))
            out.append(names.pop(0))
        else:
            out.append(w)
    if names:
        no("ArgumentsBad", '"%s" has %d word(s) more than the key\'s <...> places' % (NAMES, len(names)))
    return out


def decl_name(w):
    return len(w) > 2 and w[0] == "<" and w[-1] == ">"


def is_typed(e):
    """Typed: "args" is there and every item has a "name" -- "args": [] too (a call that takes no arguments)."""
    items = e.get("args")
    return isinstance(items, list) and all(isinstance(i, dict) and "name" in i for i in items)


def dumps(v, what):
    try:
        return json.dumps(v, ensure_ascii=False, allow_nan=False)
    except ValueError:
        no("ArgumentsBad", "%s holds NaN or Infinity, which JSON does not have" % what)


def one_value(item, v):
    """One value (not null) of an argument -> its word, checked against "type" and "enum"."""
    name, t = item["name"], item.get("type", "string")
    what = "%s.%s" % (ARGS, name)
    if t == "json":
        word = dumps(v, what)
    elif not isinstance(v, TYPES.get(t, object)) or (t != "bool" and isinstance(v, bool)):
        no("ArgumentsBad", '%s must be %s' % (what, {"path": "a string (a path)", "integer": "an integer",
                                                     "number": "a number", "bool": "true or false"}.get(t, "a string")))
    elif t == "number" and not math.isfinite(v):
        no("ArgumentsBad", "%s must be a finite number" % what)
    elif t == "path":
        if v == "":
            no("ArgumentsBad", "%s is an empty path: give a path" % what)
        word = os.path.abspath(toolio.expand_vars(v, what))
    elif t == "bool":
        word = "true" if v else "false"
    else:
        word = str(v)
    if "enum" in item and v not in item["enum"]:
        no("ArgumentsBad", "%s must be one of %s" % (what, ", ".join(map(str, item["enum"]))))
    return word


def flag_words(flag, word):
    """A flag and its value -> its words. A value starting with "-" is joined to the flag ("--topic=-ops", "-t-5"), so
    the program does not take it for a flag of its own: with "=" for any flag longer than one letter ("-name=-5"; "-name-5"
    would be read as another flag), right after it for one letter ("-t-5")."""
    if not word.startswith("-"):
        return [flag, word]
    return [flag + "=" + word] if len(flag) > 2 else [flag + word]


def values(item, v):
    """The values of one argument as a list: "many" takes a list (one value alone counts as a list of one)."""
    if item.get("many"):
        return v if isinstance(v, list) else [v]
    return [v]


def typed(items, args):
    """args {name: value} -> the words, by "Composing a call from a declaration": flags first (bool alone when true, left
    out when false; an optional value null -> the flag alone; many -> the pair repeated; a value starting with "-"
    joined to its flag, flag_words), then positionals in order; "--" before a "dashdash" positional, or before the
    first positional when another one's value starts with "-"; one at most. null is a value only for a flag with
    "value": "optional"; "many" given [] adds nothing (a required one is refused)."""
    known = {i["name"] for i in items}
    extra = sorted(k for k in args if k not in known)
    if extra:
        no("ArgumentsBad", "unknown argument %s (this entry takes: %s)"
           % (", ".join(extra), ", ".join(sorted(known)) or "none"))
    flags, pos = [], []
    for i in items:
        n, what = i["name"], "%s.%s" % (ARGS, i["name"])
        lone = "flag" in i and i.get("value") == "optional"         # null means the flag alone
        if n not in args:
            if i.get("required"):
                no("ArgumentsBad", "missing %s (required)" % what)
            continue
        vs = [None] if args[n] is None else values(i, args[n])
        if not vs:
            if i.get("required"):
                no("ArgumentsBad", "%s needs at least one value (required)" % what)
            continue
        if not lone and any(x is None for x in vs):
            no("ArgumentsBad", "%s has null: give a value, or leave it out" % what)
        if "flag" not in i:
            pos.append((i, [one_value(i, x) for x in vs]))
            continue
        for x in vs:
            if x is None:
                flags.append(i["flag"])
            elif i.get("type") == "bool":
                flags += [i["flag"]] if one_value(i, x) == "true" else []
            else:
                flags += flag_words(i["flag"], one_value(i, x))
        if i.get("type") == "bool" and i.get("required") and True not in vs:
            no("ArgumentsBad", "%s is required: it must be true" % what)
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
    s, given = e.get("stdin"), STDIN in a
    if s is None and "stdin" in e and given:
        no("ArgumentsBad", "this entry reads no stdin; leave %s out" % STDIN)
    if isinstance(s, dict) and s.get("required") and not given:
        no("ArgumentsBad", "missing %s (required: %s)" % (STDIN, s.get("help") or s.get("type", "text")))
    if not given:
        return b""
    v = a[STDIN]
    if isinstance(s, dict) and s.get("type") == "json":
        return dumps(v, STDIN).encode() + b"\n"
    if not isinstance(v, str):
        no("ArgumentsBad", "%s must be a string here (only a json stdin takes other values)" % STDIN)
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
    if is_typed(e):
        if ARGV in a:
            no("ArgumentsBad", 'this entry is typed: give its arguments in "%s" by name, not "%s"' % (ARGS, ARGV))
        words = typed(e["args"], a.get(ARGS) or {})
    else:
        if a.get(ARGS):
            no("ArgumentsBad", 'this entry\'s arguments have no names: give the words in "%s" (its usage: %s)'
               % (ARGV, e.get("usage") or "not said"))
        words = list(a.get(ARGV) or [])
    argv = [side, x] + key_words(key, a.get(NAMES) or []) + words
    if any("\0" in w for w in argv):
        no("ArgumentsBad", "a NUL character in a word; no word can hold one")
    return argv, stdin_bytes(e, a)


def main(here):
    """aos_call's .exec: {object, key, ARGS?, ARGV?, NAMES?, STDIN?} -> the call's output and exit code."""
    toolio.start("aos_call")
    a = toolio.arguments(here)
    x = decl.object_path(a["object"])
    key = " ".join(a["key"].split())
    if not all(isinstance(w, str) for w in (a.get(ARGV) or []) + (a.get(NAMES) or [])):
        no("ArgumentsBad", "%s and %s are lists of strings" % (ARGV, NAMES))
    if any(not n or n.isspace() for n in a.get(NAMES) or []):
        no("ArgumentsBad", "a word in %s is empty" % NAMES)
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
    if out and err and not out.endswith(b"\n"):
        out += b"\n"
    sys.stdout.buffer.write(out + err)
    sys.stdout.flush()
    sys.exit(p.returncode)
