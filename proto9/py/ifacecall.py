# ifacecall: the calls iface-check makes to a target when it checks by kind -- through the aos command (aos req: a request to a running target; aos exec: run it), inside the check's deadline.
"""Not a program: imported by ifacekind.py (same folder). call(root, words, judge) sends the request WORDS to ROOT with
`aos req`; run(root, words, judge) runs ROOT with WORDS as its argv with `aos exec`. Both give (exit code, stdout text);
they raise Broken when the call cannot be made or cannot be told (iface-check rule 10: no aos, no trailer, past the
deadline), and return None when nothing there answers it (aos itself exits 126 or 127 with a line `aos: ...` on stderr).
Stdin empty, stderr not part of the answer, env without AOS_PROC_SELF and AOS_AGENT_SELF (iface-check rules 6, 11)."""
import os, shutil
from ifacelayout import Broken


def _aos():
    """$AOS_HOME/bin/aos when it is executable, else aos on PATH, else None."""
    home = os.environ.get("AOS_HOME", "")
    if home:
        p = os.path.join(home, "bin", "aos")
        if os.path.isfile(p) and os.access(p, os.X_OK): return p
    return shutil.which("aos")


def _aos_line(err):
    return any(l.startswith("aos: ") for l in err.splitlines())


def _go(sub, root, words, judge, ended):
    aos = _aos()
    if aos is None: raise Broken("no aos: neither $AOS_HOME/bin/aos nor aos on PATH (iface-check calls the target through it)")
    rc, out, err = judge.run([aos, sub, root] + list(words), root, want_err=True)
    if isinstance(rc, OSError): raise Broken("%s: cannot run: %s" % (aos, rc.strerror))
    if rc in (126, 127) and _aos_line(err): return None
    if ended and rc == 125 and "ended without" in err:
        raise Broken("%s: the reply ended without its trailer (\\0exit N); see its log" % root)
    return rc, out


def call(root, words, judge):
    """Send the request WORDS to ROOT (aos req)."""
    return _go("req", root, words, judge, True)


def run(root, words, judge):
    """Run ROOT with WORDS (aos exec)."""
    return _go("exec", root, words, judge, False)
