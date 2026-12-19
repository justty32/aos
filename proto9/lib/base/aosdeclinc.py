# aosdeclinc.py: an include's address (aos-spec/base/decl-include): how it is printed, where it reaches (a file, a folder's decl.json, keys inside a JSON file), and the declaration found there.
# "Address", "What an address reaches", "Not found" in decl-include.md. aos-spec/<path> is a plain path joined under
# each folder of AOS_IFACE_DEFS, then $AOS_HOME/iface (aosiface.places); the first where the path reaches a file wins,
# and what is wrong there is not passed over for the next (no silent fallback). Reads files only.
import os

import aosiface
import aosmt
from aosdeclread import json_why, why_not

SPEC = 'aos-spec/'
FOLDER_FILE = 'decl.json'      # what an address naming a folder means


def printed(addr, f):
    """The address as aos decl --claims prints it: as written when it starts with /, $AOS_HOME/ or aos-spec/; a
    relative one as the absolute path it counts to, from the folder of the file f that writes it."""
    if addr.startswith(('/', aosmt.HOME, SPEC)):
        return addr
    return os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(f)), addr))


def reach(p):
    """The absolute path p -> ((file, (key, ..)), '') or (None, why): a folder is its decl.json; a regular file is
    itself; a path passing through a regular file is that file, the words after it keys inside its JSON."""
    if os.path.isdir(p):
        f = os.path.join(p, FOLDER_FILE)
        return ((f, ()), '') if os.path.isfile(f) else (None, 'the folder %s has no %s' % (p, FOLDER_FILE))
    if os.path.isfile(p):
        return (p, ()), ''
    parts = p.split('/')
    for i in range(2, len(parts)):
        pre = '/'.join(parts[:i])
        if os.path.isfile(pre):
            return (pre, tuple(w for w in parts[i:] if w)), ''
        if not os.path.isdir(pre):
            break
    return None, 'no such file or folder: %s' % p


def _spec(rest, env):
    """aos-spec/<rest>: the first folder to look in where rest reaches a file -> as reach(), or (None, why)."""
    try:
        where = aosiface.places(env)
    except ValueError as e:
        return None, str(e)
    if not where:
        return None, 'nowhere to look: neither AOS_IFACE_DEFS nor AOS_HOME is set'
    for d in where:
        got = reach(os.path.join(d, rest.lstrip('/')))
        if got[0]:
            return got
    return None, 'no %s%s in %s' % (SPEC, rest, ', '.join(where))


def resolve(addr, f, env):
    """The address addr, written in the file f -> ((file, keys), '') or (None, why it is not reached)."""
    if addr.startswith('/'):
        return reach(addr)
    if addr.startswith(aosmt.HOME):
        p = aosmt.home_path(addr, env)
        return (None, 'AOS_HOME is not set') if p is None else reach(os.path.abspath(p))
    if addr.startswith(SPEC):
        return _spec(addr[len(SPEC):], env)
    return reach(printed(addr, f))


def name_of(f, keys):
    """How lines name a declaration: its file, and the keys inside it after a / each."""
    return f + ''.join('/' + k for k in keys)


def declaration(f, keys):
    """The declaration in the file f at keys -> (it, '') or (None, why): the file read as JSON, one object deeper for
    each key, then read as any declaration (why_not)."""
    try:
        v = aosmt.json_file(f)
    except (OSError, ValueError) as e:
        return None, '%s %s' % (f, json_why(e))
    for i, k in enumerate(keys):
        if not isinstance(v, dict) or k not in v:
            return None, '%s has no key %s' % (name_of(f, keys[:i]), k)
        v = v[k]
    why = why_not(v)
    return (v, '') if why is None else (None, '%s: %s' % (name_of(f, keys), why))
