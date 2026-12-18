# aosaspect.py: is the folder X/N an aspect folder (X/meta.json is a JSON object with the key "ext-original", and its "ext" list holds N), and the one hint line aos says then.
# The list is only used to say things (hints, aos help's attached lines), never to decide what to run or where to send.
# Not extdom: importing it pulls in aoslib (the request client and server, logs, data), too much for every aos run.
import os
import shlex
import stat

import aosmt

LINES = {     # the extra line after aos's own refusal (req, exec, call), after what aos help answered, or after aos decl found no .decl
    'req': '%s is the %s aspect of %s and takes no requests itself: aos req %s',
    'exec': '%s is the %s aspect of %s and has no program attached: aos req %s',
    'call': '%s is the %s aspect of %s: aos call %s',
    'help': '%s is the %s aspect of %s; all its words: aos help %s',
    'decl': '%s is the %s aspect of %s; its calls are declared there: aos decl %s',
}


def ext_names(x):
    """The names in x/meta.json's "ext" list (the register: a fixed place, no .aosm read), strings only, no repeats.
    Only a running thing's own list counts: it has the key "ext-original" (a source folder's list does not, and a
    source folder has no aspect folders). Not there, not a regular file, bigger than aosmt.META_MAX, not a JSON
    object, no "ext-original", no list: none. Says nothing, never raises (a hint that cannot be decided is not said)."""
    p = os.path.join(x, 'meta.json')
    try:
        if not stat.S_ISREG(os.stat(p).st_mode):
            return []
        v = aosmt.json_file(p)
        v = v.get('ext') if isinstance(v, dict) and 'ext-original' in v else None
        out = []
        for n in v if isinstance(v, list) else ():
            if isinstance(n, str) and n not in out:
                out.append(n)
        return out
    except Exception:      # OSError, ValueError, RecursionError (deep JSON), ...: no answer
        return []


def typed_parent(p, n):
    """The X to type for P: P as typed with its last part dropped when that part is n (X/eca -> X, ./eca -> ., eca -> .,
    X/eca/ -> X); otherwise the absolute path of P's folder (. standing in X/eca)."""
    s = p.rstrip('/')
    head, sep, last = s.rpartition('/')
    if last != n:
        return os.path.dirname(os.path.abspath(p))
    if not sep:
        return '.'
    return head.rstrip('/') or '/'


def aspect_of(p):
    """(the X to type, N) when the folder p is the N aspect of the folder it is in: P made absolute without following
    links, N its name, X/meta.json is a running thing's list (ext_names) and its "ext" holds N. Else None; never raises."""
    try:
        if not os.path.isdir(p):
            return None
        a = os.path.abspath(p)
        n = os.path.basename(a)
        if not n or n not in ext_names(os.path.dirname(a)):
            return None
        return typed_parent(p, n), n
    except Exception:
        return None


def hint(kind, p, words):
    """The hint sentence (no 'aos: ' prefix) for kind ('req', 'exec', 'call', 'help', 'decl') when p is an aspect folder, else
    None. The command in it is shell-quoted (shlex.join), so it can be typed as it is."""
    a = aspect_of(p)
    if a is None:
        return None
    x, n = a
    return LINES[kind] % (p, n, x, shlex.join([x, n] + list(words)))
