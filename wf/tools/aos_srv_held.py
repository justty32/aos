# aos_srv_held.py: which roles the kernels of a tree hold ("kernel srv"), and the words about the fixed links those kernels make and remove.
import json
import os
import shlex
import sys

from aos_refs_scan import aos_srv, under

sys.dont_write_bytecode = True


def registry(root):
    """The procs the registry of the kernel at root keeps; {} when there is none, it is off, or it cannot be read."""
    def load(name):
        path = os.path.join(root, 'kernel', name)
        if not os.path.isfile(path):      # a FIFO there would hold the reader
            return {}
        try:
            with open(path, 'rb') as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            return {}
        return d if isinstance(d, dict) else {}
    return {} if load('conf.json').get('registry') == 'off' else load('registry.json')


def holders(root, found, staging=False):
    """Fill found: S -> role -> (kernel root, id, status) for the procs at the kernel root and below that serve the tree of S."""
    for i, e in registry(root).items():
        if not isinstance(e, dict):
            continue
        below = os.path.join(root, 'kernel', 'procs', i)
        if staging or not e.get('staging'):      # one being written may repeat a role (aos-mv)
            try:
                got = aos_srv.serves(root, e)
            except ValueError:      # it would serve a kernel above the top: no holder
                got = None
            if got:
                found.setdefault(got[1], {}).setdefault(got[0], (root, i, e.get('status')))
        if e.get('kind') == 'exec' and not os.path.islink(below):
            holders(below, found, staging)
    return found


def held_in(k):
    """role -> (kernel root, id, status) for the procs that serve exactly the kernel at k (the top or any below it)."""
    k = os.path.abspath(k)
    return holders(k, {}).get(k, {})


def held_below(k):
    """S -> held_in(S), for every kernel S below k that a proc serves."""
    k = os.path.abspath(k)
    return {s: held for s, held in holders(k, {}).items() if s != k and under(s, k)}


def kept_for(k, role):
    """Whether some proc in a registry, one being written too, has role for the kernel at k."""
    k = os.path.abspath(k)
    return role in holders(k, {}, True).get(k, {})


def holder_path(held, role):
    root, i, _ = held[role]
    return os.path.join(root, 'kernel', 'procs', i)


def call(root, *words):
    return shlex.join(['aos', 'req', root, 'kernel', *words])


def held_why(held, role):
    """Why the link of a held role is nobody else's to change."""
    return f'{role} is held by {holder_path(held, role)} ({held[role][2]}): its kernel makes and removes that link'


def give(root, s, i, role):
    """The call that gives proc i of the kernel at root the role for the kernel s: "--under" unless s is a top."""
    return call(root, 'srv', *(['--under', s] if aos_srv.above(s) else []), i, role)


def held_fix(held, role, proc, s):
    """The call to use instead of pointing the link of a role held for s at proc, a K/kernel/procs/<id> path."""
    root, i, status = held[role]
    if os.path.realpath(proc) == os.path.realpath(holder_path(held, role)):
        return f'to put it up: {give(root, s, i, role) if status == "running" else call(root, "start", i)}'
    new = give(os.path.dirname(os.path.dirname(os.path.dirname(proc))), s, os.path.basename(proc), role)
    return f'to give the role to {proc}: {call(root, "srv", "--rm", i)}, then {new}'
