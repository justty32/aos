# aos_srv_held.py: which roles the kernels of a tree hold ("kernel srv"), and the words about the fixed links those kernels make and remove.
import json
import os
import shlex
import sys

from aos_refs_scan import aos_srv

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


def holders(root, found):
    """Fill found: role -> (kernel root, id, status) for the procs that have one, at the kernel root and below."""
    for i, e in registry(root).items():
        if not isinstance(e, dict):
            continue
        below = os.path.join(root, 'kernel', 'procs', i)
        if isinstance(e.get('srv'), str) and not e.get('staging'):      # one being written may repeat a role (aos-mv)
            found.setdefault(e['srv'], (root, i, e.get('status')))
        if e.get('kind') == 'exec' and not os.path.islink(below):
            holders(below, found)
    return found


def held_in(k):
    """holders() of the tree of k when k is its top root, else {}."""
    try:      # kernels post in the top root alone: below it every link is made by hand
        top = aos_srv.top_of(k) == k
    except ValueError:
        top = False
    return holders(k, {}) if top else {}


def holder_path(held, role):
    root, i, _ = held[role]
    return os.path.join(root, 'kernel', 'procs', i)


def call(root, *words):
    return shlex.join(['aos', 'req', root, 'kernel', *words])


def held_why(held, role):
    """Why the link of a held role is nobody else's to change."""
    return f'{role} is held by {holder_path(held, role)} ({held[role][2]}): its kernel makes and removes that link'


def held_fix(held, role, proc):
    """The call to use instead of pointing the link of a held role at proc, a K/kernel/procs/<id> path."""
    root, i, status = held[role]
    if os.path.realpath(proc) == os.path.realpath(holder_path(held, role)):
        return f'to put it up: {call(root, "srv", i, role) if status == "running" else call(root, "start", i)}'
    new = call(os.path.dirname(os.path.dirname(os.path.dirname(proc))), 'srv', os.path.basename(proc), role)
    return f'to give the role to {proc}: {call(root, "srv", "--rm", i)}, then {new}'
