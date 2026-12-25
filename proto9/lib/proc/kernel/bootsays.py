# bootsays.py: what aos-boot says of a tree it has just booted: the procs that did not wake, and the processes of an earlier run that are no proc's.
import json
import os
import time

import aos_req
import kernold
from aos_wire import one_line

SETTLE = 5.0      # s: the tree is looked at for at most this long
EVERY = 0.2       # s between two looks
ASK = 1.0         # s one "kernel ls -j" is waited for at most


def rows(x, timeout):
    """The procs of the kernel at x as {id: row of "kernel ls -j"}, or None (it did not answer)."""
    rc, text = aos_req.capture(x, ['kernel', 'ls', '-j'], timeout=timeout, maxout=1 << 24)
    if rc:
        return None
    out = {}
    for line in text.splitlines():
        try:
            d = json.loads(line)
            i = d['id']
            if i not in ('', '.', '..') and '/' not in i:      # the reply may be anyone's: paths only go down
                out[i] = d
        except (ValueError, KeyError, TypeError, RecursionError):
            pass
    return out


def look(root, end):
    """One look down the tree -> ({kernel: rows or None}, cut: end came before all were asked)."""
    seen, todo, cut = {}, [root], False
    while todo:
        k = todo.pop(0)
        left = end - time.time()
        if seen and left <= 0:
            seen[k], cut = None, True
            continue
        seen[k] = rows(k, max(0.2, min(ASK, left)))
        for i, d in (seen[k] or {}).items():
            below = os.path.join(k, 'kernel', 'procs', i)
            sub = os.path.join(below, 'kernel')
            if (d.get('kind') == 'exec' and d.get('status') == 'running' and os.path.isdir(sub)
                    and not os.path.islink(below) and not os.path.islink(sub)):
                todo.append(below)
    return seen, cut


def asleep(seen):
    """[(instance, row)]: the exec procs that should be awake and are sleeping."""
    return [(os.path.join(k, 'kernel', 'procs', i), d) for k, rs in seen.items() for i, d in (rs or {}).items()
            if d.get('kind') == 'exec' and d.get('status') == 'sleeping' and d.get('boot_behavior') != 'stay' and not d.get('restarting')]


def settle(root):
    """Look until no proc is left to wake and every kernel answers, SETTLE s at most -> {kernel: rows or None}."""
    end, best = time.time() + SETTLE, None
    while True:
        seen, cut = look(root, end)
        if best is None or not cut:
            best = seen
        if not asleep(best) and None not in best.values():
            return best
        if time.time() + EVERY >= end:
            return best
        time.sleep(EVERY)


def not_woken(seen):
    """The lines about what is still not awake after settle()."""
    out, rest = [], [k for k, rs in seen.items() if rs is None]
    for path, d in asleep(seen):
        if d.get('unwoken'):
            out.append(f'did not wake: {path}: {one_line(d["unwoken"])}')
        else:
            rest.append(path)
    if rest:
        out.append('not awake yet: ' + ' '.join(rest))
    return out


def instance(pid, said):
    """Whose process it is, from what kernold.procs_under said of it: a path, up to its last /kernel/procs/<id>."""
    if said.startswith('the box of '):
        return said[len('the box of '):]
    name, _, v = said.partition('=')
    if name == 'AOS_KERNEL':      # the env may name the kernel first: the proc's own root under it says more
        try:
            with open(f'/proc/{pid}/environ', 'rb') as fh:
                env = fh.read().split(b'\0')
        except OSError:
            env = []
        head = b'AOS_PROC_SELF=' + os.fsencode(v) + b'/kernel/procs/'
        v = next((os.fsdecode(kv.split(b'=', 1)[1]) for kv in env if kv.startswith(head)), v)
    parts = v.split('/')
    for n in range(len(parts) - 3, -1, -1):
        if parts[n:n + 2] == ['kernel', 'procs'] and parts[n + 2]:
            return '/'.join(parts[:n + 3])
    return None


def left_over(root, before, skip, seen):
    """before: the pids alive under root before the boot. -> those still there that are of no proc taken back (running
    under the pid it had then); those of a kernel that did not answer are not told."""
    out, real = [], {os.path.realpath(k): rs for k, rs in seen.items()}      # a box is known by its real path
    for pid, said in kernold.procs_under(root, skip):
        if pid not in before:
            continue
        inst = instance(pid, said)
        if inst is not None and inst != root:
            k, i = inst.rsplit('/kernel/procs/', 1)
            k = os.path.realpath(k)
            if k in real:
                if real[k] is None:
                    continue
                d = real[k].get(i, {})
                if d.get('status') == 'running' and d.get('pid') in before:
                    continue
        out.append(pid)
    return out
