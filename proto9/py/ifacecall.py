# ifacecall: the calls iface-check makes to a target when it checks by kind -- base call rules 2-6 from the caller's side (find where along the argv the call goes, run it or talk to its .sock, take the trailer off), inside the check's deadline.
"""Not a program: imported by ifacekind.py (same folder). call(root, words, judge) gives (exit code, stdout text);
it raises Broken when the call cannot be made or cannot be told (iface-check rule 10: no connection, no trailer,
past the deadline), and returns None when nothing there answers it: nothing callable on the way, and no plain file
reached, or one reached with words left over (it would print itself whatever is asked).
Self-executed: stdin empty, stderr dropped, env without AOS_PROC_SELF and AOS_AGENT_SELF (iface-check rules 6, 11).
.in/.out (base call rule 3b) is not used by this checker: a call that would go there cannot be told."""
import json, os, socket, stat, subprocess, time
from ifacelayout import Broken


def _mode(p):
    try: return os.stat(p).st_mode
    except OSError: return None


def _is(p, test):
    m = _mode(p)
    return m is not None and test(m)


def method(p):
    """(how, where) for calling node P (base call rules 2-4), or None: 'exec' an executable file or P/.exec; 'sock' a
    socket P, P/.sock or P.sock; 'inout' P/.in and P/.out, or P.in and P.out."""
    if _is(p, stat.S_ISREG) and os.access(p, os.X_OK): return "exec", p
    if _is(p, stat.S_ISSOCK): return "sock", p
    if _is(p, stat.S_ISDIR):
        e = os.path.join(p, ".exec")
        if _is(e, stat.S_ISREG) and os.access(e, os.X_OK): return "exec", e
        if _is(os.path.join(p, ".sock"), stat.S_ISSOCK): return "sock", os.path.join(p, ".sock")
        if os.path.lexists(os.path.join(p, ".in")) and os.path.lexists(os.path.join(p, ".out")): return "inout", p
    if _is(p + ".sock", stat.S_ISSOCK): return "sock", p + ".sock"
    if os.path.lexists(p + ".in") and os.path.lexists(p + ".out"): return "inout", p
    return None


def _there(p): return os.path.lexists(p) or os.path.lexists(p + ".sock") or (os.path.lexists(p + ".in") and os.path.lexists(p + ".out"))


def _plain(p): return _is(p, stat.S_ISREG) and not os.access(p, os.X_OK)


def _name_ok(a): return bool(a) and "/" not in a and not a.startswith("-") and a not in (".", "..")


def shallow(root):
    try:
        with open(os.path.join(root, ".aosm"), encoding="utf-8") as fh: return json.load(fh).get("lookup") == "shallow"
    except (OSError, ValueError, AttributeError): return False


def resolve(root, argv):
    """Base call rule 4: (how, where, the rest of argv), or None. Deep first unless root/.aosm says "lookup": "shallow";
    a plain file counts last, and calling it is printing it ('file')."""
    if not shallow(root):
        chain, p = [(root, 0)], root
        for k, a in enumerate(argv):
            if not os.path.isdir(p) or not _name_ok(a) or not _there(os.path.join(p, a)): break
            p = os.path.join(p, a)
            chain.append((p, k + 1))
        for p, k in reversed(chain):
            m = method(p)
            if m: return m[0], m[1], list(argv[k:])
        p, k = chain[-1]
        return ("file", p, list(argv[k:])) if _plain(p) else None
    p = root
    for k in range(len(argv) + 1):
        if k:
            if not os.path.isdir(p) or not _name_ok(argv[k - 1]): return None
            p = os.path.join(p, argv[k - 1])
        m = method(p)
        if m: return m[0], m[1], list(argv[k:])
        if _plain(p): return "file", p, list(argv[k:])
    return None


def argv_line(words):
    """Base call rule 3a: one line, words split by a blank; a word with a blank, a newline, empty, or starting with
    a double quote goes as a JSON string."""
    q = [json.dumps(w) if (not w or w.startswith('"') or any(c.isspace() for c in w)) else w for w in words]
    return (" ".join(q) + "\n").encode()


def connect(path, c):
    if len(path.encode()) < 100: return c.connect(path)
    fd = os.open(os.path.dirname(path) or ".", os.O_RDONLY | os.O_DIRECTORY)   # a long path: through the folder's fd
    try: return c.connect("/proc/self/fd/%d/%s" % (fd, os.path.basename(path)))
    finally: os.close(fd)


def untrail(raw, where):
    """Base call rule 6: the reply less its trailer \\0exit N\\n, and N; Broken without a good trailer."""
    i = raw.rfind(b"\0exit ")
    n = raw[i + 6:-1] if i >= 0 and raw.endswith(b"\n") else b""
    if not n.isdigit() or (len(n) > 1 and n.startswith(b"0")) or int(n) > 255:
        raise Broken("%s: the reply ended without its trailer (\\0exit N); see its log" % where)
    return int(n), raw[:i]


def call(root, words, judge):
    r = resolve(root, words)
    if r is None: return None
    how, where, rest = r
    text = lambda b: b.decode("utf-8", "replace")
    if how == "file" and rest: return None      # a plain file prints itself whatever is asked: no answer to this call
    if how == "file":
        try:
            with open(where, "rb") as fh: return 0, text(fh.read())
        except OSError as e: return 1, e.strerror
    if how == "inout": raise Broken("%s: reached through .in/.out, which this checker does not use" % where)
    if how == "exec":
        rc, so = judge.run([where] + rest, root)
        if isinstance(rc, OSError): raise Broken("%s: cannot run: %s" % (where, rc.strerror))
        return rc, so
    left = judge.deadline - time.monotonic()
    if left <= 0: judge.late(where, root)
    c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        c.settimeout(left)
        try:
            connect(where, c)
            c.sendall(argv_line(rest))
            c.shutdown(socket.SHUT_WR)
            got = []
            while True:
                c.settimeout(max(0.001, judge.deadline - time.monotonic()))
                b = c.recv(65536)
                if not b: break
                got.append(b)
        except socket.timeout: judge.late(where, root)
        except OSError as e: raise Broken("%s: cannot call: %s" % (where, e.strerror or e))
    finally: c.close()
    rc, out = untrail(b"".join(got), where)
    return rc, text(out)
