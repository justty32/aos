"""Shared by parts/history.py and parts/compact.py: option parsing, line ranges, tool-call groups, message
checks, one-line previews and the --keep file. Lines are 1-based positions in agent.conv.records."""
import json
import os

from core.call import Exit, Help
from parts.files import open_regular

ROLES = ("system", "user", "assistant", "tool")
MSG_KEYS = {"system": {"role", "content", "name"}, "user": {"role", "content", "name"},
            "assistant": {"role", "content", "name", "tool_calls", "refusal"},
            "tool": {"role", "content", "tool_call_id", "name"}}


def parse(call, flags=(), valued=()):
    """Leading options of call.args -> (dict option -> True or its value, other args, saw --).
    -h/--help print the usage; an unknown option or one without its value is a usage error (exit 2)."""
    args, got, dash = list(call.args), {}, False
    c = call.cmd
    usage = ("usage: %s %s\n%s" % (c.top, c.usage, (c.about or "").strip("\n")) if c.sub else c.usage) if c else ""
    while args and args[0].startswith("-") and args[0] != "-" and not _number(args[0]):
        a = args.pop(0)
        if a == "--":
            dash = True
            break
        if a in ("-h", "--help"):
            raise Help(usage)
        if a in valued:
            if not args:
                raise Exit(2, "%s needs a value\n%s" % (a, usage))
            got[a] = args.pop(0)
        elif a in flags:
            got[a] = True
        else:
            raise Exit(2, "unknown option %s (put -- before text that starts with -)\n%s" % (a, usage))
    return got, args, dash


def _number(word):
    return word[1:].isdigit()


def refuse(call, msg, status="refused"):
    return call.result({"ok": False, "status": status, "error": status.capitalize(), "msg": msg})


def count(word, what, low=0):
    """An integer option value >= low, or a usage error."""
    try:
        n = int(word)
    except (TypeError, ValueError):
        n = None
    if n is None or n < low:
        raise Exit(2, "%s must be a whole number >= %d, not %r" % (what, low, word))
    return n


def turn_span(records, tid):
    idx = [i for i, r in enumerate(records) if r["turn"] == tid]
    if not idx:
        raise Exit(1, "there is no turn %d (history ls shows the turn of each line)" % tid)
    return idx[0], idx[-1] + 1


def parse_range(word, records):
    """RANGE -> (start, end), 0-based, end exclusive. N, N-M, N- (to the end); tK, tK-tM (whole turns)."""
    n = len(records)
    a, sep, b = word.partition("-")
    try:
        if a.startswith("t"):
            first = turn_span(records, int(a[1:]))
            if not sep:
                return first
            end = turn_span(records, int(b.lstrip("t")))[1] if b else n
            if end <= first[0]:
                raise Exit(1, "range %s is empty" % word)
            return first[0], end
        start = int(a) - 1
        end = (int(b) if b else n) if sep else start + 1
    except ValueError:
        raise Exit(2, "bad range %r: use N, N-M, N- (lines; see history ls) or tK, tK-tM (turns)" % word)
    if not (0 <= start < end <= n):
        raise Exit(1, "range %s is outside lines 1-%d" % (word, n) if n else "the conversation is empty")
    return start, end


def last(k, records):
    k = min(k, len(records))
    return len(records) - k, len(records)


def groups(records):
    """[(start, end)]: an assistant message with tool_calls and the tool results right after it are one group;
    every other message is a group of its own."""
    out, i = [], 0
    while i < len(records):
        j = i + 1
        if records[i]["msg"].get("role") == "assistant" and records[i]["msg"].get("tool_calls"):
            while j < len(records) and records[j]["msg"].get("role") == "tool":
                j += 1
        out.append((i, j))
        i = j
    return out


def check_span(records, start, end):
    """None, or why [start, end) cuts a tool-call group in two (with the range that would not)."""
    s2, e2 = start, end
    for g0, g1 in groups(records):
        if g0 < start < g1:
            s2 = g0
        if g0 < end < g1:
            e2 = g1
    if (s2, e2) == (start, end):
        return None
    return ("%s cut%s a tool call from its results (a message with tool_calls and the tool results after it go "
            "together; the endpoint refuses one without the other); use %d-%d"
            % (lines(start, end), "s" if end - start == 1 else "", s2 + 1, e2))


def lines(start, end):
    return "line %d" % end if end - start == 1 else "lines %d-%d" % (start + 1, end)


def check_msg(m):
    """None, or what is wrong with m as a chat message."""
    if not isinstance(m, dict):
        return "a message must be a JSON object"
    role = m.get("role")
    if role not in ROLES:
        return "role must be one of %s, not %r" % (", ".join(ROLES), role)
    extra = sorted(set(m) - MSG_KEYS[role])
    if extra:
        return "a %s message cannot have %s (allowed: %s)" % (role, ", ".join(extra), ", ".join(sorted(MSG_KEYS[role])))
    c = m.get("content")
    if not (c is None or isinstance(c, str) or isinstance(c, list) and all(isinstance(p, dict) for p in c)):
        return "content must be a string, null or a list of content parts (objects)"
    if role == "tool":
        if not isinstance(m.get("tool_call_id"), str) or not m["tool_call_id"]:
            return "a tool message needs tool_call_id (a non-empty string)"
        if not isinstance(c, str):
            return "a tool message needs content (a string)"
        return None
    calls = m.get("tool_calls")
    if calls is not None:
        if not isinstance(calls, list) or not calls:
            return "tool_calls must be a non-empty list"
        for i, t in enumerate(calls):
            fn = t.get("function") if isinstance(t, dict) else None
            if not (isinstance(t.get("id") if isinstance(t, dict) else None, str) and t["id"] and isinstance(fn, dict)
                    and isinstance(fn.get("name"), str) and fn["name"] and isinstance(fn.get("arguments"), str)):
                return ("tool_calls[%d] must be {\"id\": str, \"type\": \"function\", \"function\": {\"name\": str, "
                        "\"arguments\": str}}" % i)
    if not c and not calls:
        return "a %s message needs content" % role + (" or tool_calls" if role == "assistant" else "")
    return None


def call_ids(m):
    return [t["id"] for t in m.get("tool_calls") or []]


def text_of(m):
    c = m.get("content")
    if isinstance(c, list):
        c = "".join(p.get("text", "") for p in c if isinstance(p, dict))
    return c if isinstance(c, str) else ""


def preview(m, width):
    """One line about a message: its text, the calls it makes, or which call a tool result answers."""
    t = " ".join(text_of(m).split())
    if m.get("role") == "tool":
        t = "result of %s: %s" % (m.get("tool_call_id"), t)
    calls = ["%s(%s)" % (c.get("function", {}).get("name"), " ".join(str(c.get("function", {}).get("arguments",
                                                                                                    "")).split()))
             for c in m.get("tool_calls") or []]
    if calls:
        t = (t + " " if t else "") + "calls " + ", ".join(calls)
    return t if len(t) <= width else t[:width - 3] + "..."


def keep(call, path, records):
    """Append records (JSON lines, as ctl dump prints them) to the caller's file. Raises Exit(1) if it cannot."""
    if path is None or not records:
        return
    full = call.path(path)
    data = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records).encode("utf-8")
    try:
        fd = open_regular(full, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)   # appends; no FIFO, no device
        try:
            while data:
                data = data[os.write(fd, data):]
        finally:
            os.close(fd)
    except OSError as e:
        raise Exit(1, "--keep %s: %s; nothing changed" % (full, e.strerror or e))
