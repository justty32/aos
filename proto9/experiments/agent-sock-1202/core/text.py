"""Small helpers used everywhere: time stamps, the log line, text cleaning, JSON lines."""
import datetime
import json
import os

quiet = False                 # tests set core.text.quiet = True to silence log()
sink = None                   # tests may set a function: it gets every log message instead of stderr


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")


def log(msg):
    """One line on stderr. Never raises: a closed terminal or a dead pipe reader must not break the agent."""
    if sink is not None:
        return sink(msg)
    if quiet:
        return
    try:
        os.write(2, ("agentd[%d]: %s\n" % (os.getpid(), msg)).encode("utf-8", "backslashreplace"))
    except Exception:
        pass


def clean_str(s):
    """Lone surrogates (e.g. from a JSON "\\ud800" escape) cannot be encoded as UTF-8; replace them."""
    try:
        s.encode("utf-8")
        return s
    except UnicodeEncodeError:
        return s.encode("utf-8", "surrogatepass").decode("utf-8", "replace")


def text_of(arg):
    """A command-line string (non-UTF-8 bytes arrive as surrogate escapes) as clean text: one U+FFFD per bad byte."""
    try:
        return os.fsencode(arg).decode("utf-8", "replace")
    except UnicodeError:
        return clean_str(arg)


def clean(obj):
    """clean_str on every string inside obj (keys too)."""
    if isinstance(obj, str):
        return clean_str(obj)
    if isinstance(obj, dict):
        return {clean_str(k) if isinstance(k, str) else k: clean(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [clean(v) for v in obj]
    return obj


def jline(obj):
    """One JSON line as bytes. Never raises."""
    try:
        return (json.dumps(obj, ensure_ascii=False, default=str) + "\n").encode("utf-8")
    except (UnicodeEncodeError, ValueError, TypeError, RecursionError):
        try:
            return (json.dumps(obj, ensure_ascii=True, default=str) + "\n").encode("ascii")
        except Exception:
            return b'{"ok": false, "status": "error", "error": "EncodeError", "msg": "could not encode a reply"}\n'


def short(text, n=200):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[:n] + "..."


def os_error(e):
    """An OSError as 'file: reason'."""
    return "%s: %s" % (e.filename, e.strerror) if e.filename and e.strerror else str(e)
