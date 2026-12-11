# ifacekind: the kinds iface-check knows (iface-check rules 9-11) -- read from one JSON file a kind in the kinds/ folder next to it, and telling whether a target is of a kind: its registration first, its real answer to read-only calls only when it is not registered (user 12-10 part 342, question 2 "C").
"""Not a program: imported by iface-check (same folder). Nothing here names a kind: the kinds are the files
kinds/NAME.json (NAME: lowercase letters, digits, -; not check, rules, timeout). A kind file is a JSON object:
  "how":        one English sentence for `kind ls` (what is looked at before any call, when nothing is called);
  "via":        how each call goes: "req" (aos req: a request to the running target) or "exec" (aos exec: run it);
  "calls":      the calls it may make, each a list of words after the root (at least one word, no blanks);
  "ext":        optional: the name it is registered under in the target's top-level meta "ext" list;
  "first-line": optional: the first lines of the last call's stdout that count as this kind.
Telling: TARGET/.aosm "meta" (a string, ext-common rule 5) points to TARGET's meta; its "ext" lists "ext" -> of
this kind, nothing called. Otherwise (no .aosm, no meta, not readable, not listed) each call is made in turn (only
when it is also on readonly: rule 11; one missing is "error: ..."): each must exit 0, the last one's first line must
be one of "first-line" when that is given. Nothing there answering a call: not of this kind. Cannot connect, no trailer,
past the deadline: cannot tell (rule 10)."""
import os, re
from ifacelayout import FIT, NOFIT, Broken, read_json
import ifacecall

NAME = re.compile(r"[a-z0-9-]+\Z")
NOT_NAMES = ("check", "rules", "timeout")
KEYS = ("how", "via", "calls", "ext", "first-line")


def folder(): return os.path.join(os.path.dirname(os.path.realpath(__file__)), "kinds")


def words_ok(w):
    return isinstance(w, list) and w and all(isinstance(x, str) and x and not any(c.isspace() for c in x) for x in w)


def read_kind(p):
    d = read_json(p, "a kind file")
    bad = sorted(set(d) - set(KEYS))
    if bad: raise Broken("%s: a key it does not know: %s" % (p, ", ".join(bad)))
    how = d.get("how")
    if not isinstance(how, str) or not how.strip() or "\t" in how or "\n" in how:
        raise Broken('%s: "how" must be one line of text without tabs' % p)
    calls = d.get("calls", [])
    if not isinstance(calls, list) or not all(words_ok(c) for c in calls):
        raise Broken('%s: "calls" must be a list of calls, each a list of words without blanks' % p)
    ext = d.get("ext")
    if ext is not None and (not isinstance(ext, str) or not ext): raise Broken('%s: "ext" must be a name' % p)
    first = d.get("first-line")
    if first is not None and (not isinstance(first, list) or not all(isinstance(x, str) for x in first) or not calls):
        raise Broken('%s: "first-line" must be a list of strings, and wants "calls"' % p)
    if not calls and ext is None: raise Broken('%s: neither "ext" nor "calls": nothing to tell it by' % p)
    return {"how": how, "via": d.get("via"), "calls": [" ".join(c) for c in calls], "ext": ext, "first": first}


def kinds():
    """name -> {"how", "calls" (each a string of words), "ext", "first"}; Broken on a bad kind file."""
    d = folder()
    try: ns = sorted(os.listdir(d))
    except FileNotFoundError: return {}
    except OSError as e: raise Broken("%s: cannot read the kinds: %s" % (d, e.strerror))
    out = {}
    for n in ns:
        if n.startswith(".") or not n.endswith(".json"): continue
        name = n[:-5]
        if not NAME.match(name) or name in NOT_NAMES:
            raise Broken("%s: a kind name is lowercase letters, digits and -, not check, rules or timeout" % os.path.join(d, n))
        out[name] = read_kind(os.path.join(d, n))
    return out


def registered(target, ext):
    """Is EXT in TARGET's top-level meta "ext" list? False when anything on the way is not there or not readable."""
    try:
        m = read_json(os.path.join(target, ".aosm"), "the .aosm")
        meta = m.get("meta")
        if not isinstance(meta, str) or not meta: return False
        d = read_json(meta if meta.startswith("/") else os.path.join(target, meta), "the meta")
    except Broken: return False
    lst = d.get("ext")
    return isinstance(lst, list) and ext in lst


def tell(name, k, target, judge, readonly):
    """FIT or NOFIT (reasons in judge.lines) for TARGET as kind NAME; Broken: cannot tell."""
    if not os.path.lexists(target):
        judge.lines.append("%s: missing" % target)
        return NOFIT
    if k["ext"] is not None and os.path.isdir(target) and registered(target, k["ext"]): return FIT
    gone = [c for c in k["calls"] if c not in readonly]
    if gone:
        raise Broken("kind %s needs the call `%s`, which is not on readonly (iface-check iface readonly add %s)"
                     % (name, gone[0], gone[0]))
    if not k["calls"]:
        judge.lines.append("%s: not of kind %s (not registered: its meta's \"ext\" does not list %s)" % (target, name, k["ext"]))
        return NOFIT
    send = {"req": ifacecall.call, "exec": ifacecall.run}.get(k["via"])
    if send is None: raise Broken('kind %s: "via" must be "req" or "exec"' % name)
    for i, c in enumerate(k["calls"]):
        got = send(target, c.split(" "), judge)
        if got is None:
            judge.lines.append("%s: not of kind %s (not registered, and nothing there answers `%s`)" % (target, name, c))
            return NOFIT
        rc, out = got
        first = out.split("\n", 1)[0].strip()
        if rc != 0:
            judge.lines.append("%s: not of kind %s (`%s` answered exit %d: %s)" % (target, name, c, rc, first or "no output"))
            return NOFIT
        if i == len(k["calls"]) - 1 and k["first"] is not None and first not in k["first"]:
            judge.lines.append("%s: not of kind %s (`%s` answered %r; want one of %s)"
                               % (target, name, c, first, ", ".join(k["first"])))
            return NOFIT
    return FIT
