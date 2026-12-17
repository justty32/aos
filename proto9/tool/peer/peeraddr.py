# peeraddr.py: the three ways one agent's address is written (real path, in the hub repo, on another machine) and the moves between them.
""""Addresses" in aos-spec/other/peer. An agent on machine M, at the path a/b counted from M's root:

  real, on M itself        <root>/kernel/procs/a/kernel/procs/b     (the root itself: <root>)
  in the hub repo (wire)   M/root/a/b                               (the root itself: M/root)
  on another machine       <peers>/M/root/a/b                       (the stub the port for M keeps)

The path from the root is worked out by rule (kernel/procs between the parts), not read from a mount.
Every function returns None for what it cannot convert; none raises."""
import os
import re

NAME_RE = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}')      # a machine or a proc: the names `kernel exec --name` takes
ROOT_WORD = 'root'
BETWEEN = ('kernel', 'procs')      # the two folders between a kernel and a proc under it
OWN = 'agent'                      # a stub keeps its mail door in <stub>/agent, so no stub is made for a proc named so
DEPTH_MAX = 16                     # parts in a path from the root; deeper is refused


def name_ok(s):
    return isinstance(s, str) and NAME_RE.fullmatch(s) is not None and s not in ('.', '..')


def rel_ok(rel):
    """A path from a root as this program accepts it: '' (the root), or names joined by "/", none of them "agent"."""
    if rel == '':
        return True
    parts = rel.split('/') if isinstance(rel, str) else []
    return 0 < len(parts) <= DEPTH_MAX and all(name_ok(p) and p != OWN for p in parts)


def real_of(root, rel):
    """The real path on this machine of the agent at rel under root."""
    return root + ''.join('/%s/%s/%s' % (BETWEEN + (p,)) for p in rel.split('/') if p)


def rel_of(root, real):
    """The path from root of the real path real, or None when real is not root or a chain of kernel/procs/<name> below
    it."""
    if not isinstance(real, str):
        return None
    if real == root:
        return ''
    if not real.startswith(root + '/'):
        return None
    parts = real[len(root) + 1:].split('/')
    if len(parts) % 3 or any(tuple(parts[i:i + 2]) != BETWEEN for i in range(0, len(parts), 3)):
        return None
    rel = '/'.join(parts[2::3])
    return rel if rel_ok(rel) else None


def wire(machine, rel):
    return f'{machine}/{ROOT_WORD}/{rel}' if rel else f'{machine}/{ROOT_WORD}'


def wire_split(w):
    """'M/root/a/b' -> ('M', 'a/b'); None when it is not written so."""
    parts = w.split('/') if isinstance(w, str) else []
    if len(parts) < 2 or not name_ok(parts[0]) or parts[1] != ROOT_WORD:
        return None
    rel = '/'.join(parts[2:])
    return (parts[0], rel) if rel_ok(rel) else None


def stub_path(peers, machine, rel):
    """Where the port for machine keeps the stub of the agent at rel: the address this machine writes for it."""
    return os.path.join(peers, machine, ROOT_WORD, rel) if rel else os.path.join(peers, machine, ROOT_WORD)


def local_to_wire(conf, path):
    """An address as this machine writes it -> as the hub repo writes it: an agent under this machine's root, or a stub
    of any port in conf.peers. None: neither."""
    rel = rel_of(conf.root, path)
    if rel is not None:
        return wire(conf.me, rel)
    if not isinstance(path, str) or not path.startswith(conf.peers + '/'):
        return None
    got = wire_split(path[len(conf.peers) + 1:])
    return wire(*got) if got and got[0] != conf.me else None


def wire_to_local(conf, w):
    """An address as the hub repo writes it -> as this machine writes it: the real path for this machine's own, the
    stub path for another machine's. None: not an address."""
    got = wire_split(w)
    if not got:
        return None
    machine, rel = got
    return real_of(conf.root, rel) if machine == conf.me else stub_path(conf.peers, machine, rel)
